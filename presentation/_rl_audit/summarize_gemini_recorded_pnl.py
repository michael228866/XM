"""Read saved broker deals only. Does not import Gemini, MT5 or any model."""
from pathlib import Path
from collections import Counter,defaultdict
from decimal import Decimal
from datetime import datetime,timezone
import csv,io,json,hashlib,importlib.util

ROOT=Path(r'D:\XM');REPO=ROOT/'數據';OUT=Path(__file__).parent
spec=importlib.util.spec_from_file_location('readonly_ledger',REPO/'forward_trading_ledger_v1.py')
ledger_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(ledger_module)
source=REPO/'gemini_trade_history.csv';before=source.stat();raw=source.read_bytes();after=source.stat()
allrows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
rows=[r for r in allrows if r['symbol']=='GOLD#' and str(r['magic'])=='20260514']
ledger=ledger_module.build_ledger(rows)
trades=ledger['trades'];closed=[t for t in trades if t['accounting_state']=='complete'];other=[t for t in trades if t['accounting_state']!='complete']
def metrics(ts):
 vals=[Decimal(str(t['accounting_net_pnl'])) for t in ts];gain=sum((v for v in vals if v>0),Decimal(0));loss=-sum((v for v in vals if v<0),Decimal(0))
 return {'closed_positions':len(vals),'net_pnl':str(sum(vals,Decimal(0))),'gross_winning_pnl':str(gain),'gross_losing_pnl':str(loss),'wins':sum(v>0 for v in vals),'losses':sum(v<0 for v in vals),'breakeven':sum(v==0 for v in vals),'profit_factor':str(gain/loss) if loss else None,'win_rate':sum(v>0 for v in vals)/len(vals) if vals else None}
months=defaultdict(list)
for t in closed:months[t['accounting_exit_time'][:7]].append(t)
partitions=defaultdict(list)
for t in closed:partitions[t['time_basis']].append(t)
seen={};conflicts=[]
for r in rows:
 k=r['deal_id'];v=tuple(r.get(f) for f in ['order_id','position_id','deal_time','symbol','magic','type','entry','volume','price','profit','commission','swap','fee'])
 if k in seen and seen[k]!=v:conflicts.append(k)
 seen[k]=v
rawsum=sum((sum((Decimal(r[k]) for k in ['profit','commission','swap','fee']),Decimal(0)) for r in {r['deal_id']:r for r in rows}.values()),Decimal(0))
# Runtime captures provide identity only for deals actually present there; never backfill legacy rows.
captures=[];runtime_deals=defaultdict(list);runtime_identity=set();parse_errors=[]
for p in sorted((REPO/'runtime_logs'/'demo_foundation_v1').glob('*/deals.jsonl')):
 b=p.read_bytes();count=0
 for lineno,line in enumerate(b.splitlines(),1):
  try:r=json.loads(line)
  except Exception:parse_errors.append({'path':str(p.relative_to(ROOT)),'line':lineno});continue
  if str(r.get('symbol'))=='GOLD#':runtime_deals[str(r.get('deal_id'))].append(r);count+=1
 captures.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(b).hexdigest(),'rows_gold':count})
matched=0;mismatch_ids=[];covered_positions=set()
for r in rows:
 rs=runtime_deals.get(r['deal_id'],[])
 valid=[]
 for x in rs:
  same=all(Decimal(str(x[k]))==Decimal(r[k]) for k in ['volume','price','profit','commission','swap','fee']) and str(x.get('position_id'))==r['position_id']
  if same:valid.append(x)
 if rs and not valid:mismatch_ids.append(r['deal_id'])
 if valid:
  matched+=1
  for x in valid:runtime_identity.add((str(x.get('account_login')),str(x.get('account_server')),str(x.get('currency'))))
for t in closed:
 if all(runtime_deals.get(i) for i in t['deal_ids']):covered_positions.add(t['position_id'])
covered=[t for t in closed if t['position_id'] in covered_positions]
uncovered=[t for t in closed if t['position_id'] not in covered_positions]
# Extra captured exits with another magic may belong to a Gemini position; report separately.
position_ids={r['position_id'] for r in rows if r['entry']=='0'}
extra_runtime=[];extra_seen=set()
for dealid,rs in runtime_deals.items():
 if dealid in seen:continue
 for x in rs:
  if str(x.get('position_id')) in position_ids and str(x.get('entry')) in ['1','3'] and dealid not in extra_seen:
   extra_runtime.append(x);extra_seen.add(dealid)
result={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'source':str(source.relative_to(ROOT)),'source_sha256':hashlib.sha256(raw).hexdigest(),'source_bytes':len(raw),'source_stat_unchanged_during_read':before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns,'all_deal_rows':len(allrows),'selected_deal_rows':len(rows),'symbol':'GOLD#','magic':'20260514','deal_time_first_legacy':min((r['deal_time'] for r in rows if '+' not in r['deal_time']),default=None),'deal_time_last_utc':max((r['deal_time'] for r in rows if '+' in r['deal_time']),default=None),'duplicate_deals':ledger['duplicate_deals'],'conflicting_duplicate_ids':conflicts,'accounting_states':dict(Counter(t['accounting_state'] for t in trades)),'strict_states':dict(Counter(t['state'] for t in trades)),'summary':metrics(closed),'monthly_by_recorded_exit_month':{k:metrics(v) for k,v in sorted(months.items())},'time_partitions':{k:metrics(v) for k,v in partitions.items()},'unique_raw_deal_net':str(rawsum),'closed_net_plus_other_observed_net':str(sum((Decimal(str(t['observed_net_pnl'])) for t in trades if t['observed_net_pnl'] is not None),Decimal(0))),'other_positions':[{'state':t['accounting_state'],'issues':t['accounting_issues'],'observed_net_pnl':t['observed_net_pnl'],'remaining_volume':t['remaining_volume']} for t in other],'costs_by_field':{k:str(sum((Decimal(r[k]) for r in {r['deal_id']:r for r in rows}.values()),Decimal(0))) for k in ['profit','commission','swap','fee']},'runtime_crosscheck':{'capture_files':captures,'matching_csv_deal_rows':matched,'runtime_known_identity_scopes':len(runtime_identity),'currencies':sorted({x[2] for x in runtime_identity}),'fully_covered_closed_positions':len(covered_positions),'mismatch_count':len(mismatch_ids),'extra_captured_exits_for_csv_positions':len(extra_runtime),'extra_captured_exit_net':str(sum((sum((Decimal(str(r[k])) for k in ['profit','commission','swap','fee']),Decimal(0)) for r in extra_runtime),Decimal(0))),'parse_errors':parse_errors},'limitations':['CSV has no account/server/currency; runtime identity applies only to matching captured deal IDs.','No MT5 connection; latest saved closed deal is cutoff, not a live account query.','No floating PnL or unrecorded trades; exclude deposits and other magic numbers.','Historical strategy versions under one magic are aggregated; not PPO results.']}
assert not conflicts and not mismatch_ids
assert Decimal(result['unique_raw_deal_net'])==Decimal(result['closed_net_plus_other_observed_net'])
result['runtime_crosscheck']['covered_closed_metrics']=metrics(covered)
result['runtime_crosscheck']['uncovered_closed_metrics']=metrics(uncovered)
result['runtime_crosscheck']['covered_first_entry']=min(t['accounting_entry_time'] for t in covered) if covered else None
result['runtime_crosscheck']['covered_last_exit']=max(t['accounting_exit_time'] for t in covered) if covered else None
(OUT/'gemini_recorded_pnl_20261203.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['runtime_crosscheck']},ensure_ascii=False,indent=2))
print('runtime_crosscheck',json.dumps({k:v for k,v in result['runtime_crosscheck'].items() if k!='capture_files'},ensure_ascii=False))
