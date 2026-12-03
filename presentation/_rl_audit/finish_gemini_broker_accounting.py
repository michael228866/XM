"""Finish currency-rounded accounting from the already saved broker snapshot. No MT5 import."""
from pathlib import Path
from collections import defaultdict,Counter
from decimal import Decimal
from datetime import datetime,timezone
import json,importlib.util,re
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent;p=OUT/'gemini_broker_pnl_20261203.json';pub=json.loads(p.read_text(encoding='utf-8'));raw=json.loads((ROOT/pub['private_snapshot_path']).read_text(encoding='utf-8'));digits=int(raw['account'].get('currency_digits',2));quantum=Decimal(10)**-digits
def cash(v):return Decimal(str(v)).quantize(quantum)
spec=importlib.util.spec_from_file_location('readonly_ledger',ROOT/'數據'/'forward_trading_ledger_v1.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
def stats(ts):
 vs=[cash(t['accounting_net_pnl']) for t in ts if t['accounting_state']=='complete'];gain=sum((v for v in vs if v>0),Decimal(0));loss=-sum((v for v in vs if v<0),Decimal(0))
 return {'closed_positions':len(vs),'net_pnl':str(sum(vs,Decimal(0))),'gross_winning_pnl':str(gain),'gross_losing_pnl':str(loss),'wins':sum(v>0 for v in vs),'losses':sum(v<0 for v in vs),'breakeven':sum(v==0 for v in vs),'win_rate':sum(v>0 for v in vs)/len(vs) if vs else None,'profit_factor':str(gain/loss) if loss else None}
rows=[];by_position=defaultdict(list)
for d in raw['deals']:
 if d['type'] not in [0,1]:continue
 r={**d,'deal_id':str(d['ticket']),'order_id':str(d['order']),'position_id':str(d['position_id']),'deal_time':datetime.fromtimestamp(d['time'],timezone.utc).isoformat(),'type':str(d['type']),'entry':str(d['entry']),'account_login':str(raw['account']['login']),'account_server':raw['account']['server'],'currency':raw['account']['currency']}
 rows.append(r);by_position[r['position_id']].append(r)
ledger=mod.build_ledger(rows);groups=defaultdict(list);comments=defaultdict(Counter);dates=defaultdict(list);months=defaultdict(list)
for t in ledger['trades']:
 opens=[r for r in by_position[t['position_id']] if r['entry']=='0'];magics={str(r['magic']) for r in opens};key=next(iter(magics)) if len(magics)==1 else 'mixed_or_missing_opening_magic'
 groups[key].append(t)
 for r in opens:comments[key][r.get('comment','')]+=1;dates[key].append(r['deal_time'])
 if t['accounting_state']=='complete':months[t['accounting_exit_time'][:7]].append(t)
pub['all_trading']=stats(ledger['trades']);pub['all_trading_deal_net']=str(sum((sum((cash(r[k]) for k in ['profit','commission','swap','fee']),Decimal(0)) for r in rows),Decimal(0)))
pub['trading_by_opening_position_magic']={k:{**stats(v),'entry_first_utc':min(dates[k]) if dates[k] else None,'entry_last_utc':max(dates[k]) if dates[k] else None,'opening_comments':dict(comments[k])} for k,v in sorted(groups.items())};pub['all_trading_monthly_utc']={k:stats(v) for k,v in sorted(months.items())}
pub['currency_digits']=digits
pub['all_deal_cash_sum']=str(sum((sum((cash(d.get(k,0)) for k in ['profit','commission','swap','fee']),Decimal(0)) for d in raw['deals']),Decimal(0)))
pub['balance_minus_all_deal_cash_sum']=str(cash(raw['account']['balance'])-Decimal(pub['all_deal_cash_sum']))
pub['cash_adjustments_by_comment']={}
for d in raw['deals']:
 if d['type'] in [0,1]:continue
 key=re.sub(r'\d{6,}','[redacted]',d.get('comment',''));bucket=pub['cash_adjustments_by_comment'].setdefault(key,{'rows':0,'net':'0.00'});bucket['rows']+=1;bucket['net']=str(Decimal(bucket['net'])+sum((cash(d.get(k,0)) for k in ['profit','commission','swap','fee']),Decimal(0)))
pub['nontrading_comments']={re.sub(r'\d{6,}','[redacted]',k):v for k,v in pub['nontrading_comments'].items()}
for d in pub['trading_by_deal_magic'].values():d['deal_net']=str(cash(d['deal_net']))
for d in pub['nontrading_by_deal_type'].values():d['net']=str(cash(d['net']))
assert Decimal(pub['all_trading']['net_pnl'])==Decimal(pub['all_trading_deal_net'])
assert sum((Decimal(v['net_pnl']) for v in pub['trading_by_opening_position_magic'].values()),Decimal(0))==Decimal(pub['all_trading']['net_pnl'])
assert sum((Decimal(v['net_pnl']) for v in pub['all_trading_monthly_utc'].values()),Decimal(0))==Decimal(pub['all_trading']['net_pnl'])
assert Decimal(pub['balance_minus_all_deal_cash_sum'])==0
p.write_text(json.dumps(pub,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:pub[k] for k in ['all_trading','trading_by_opening_position_magic','cash_adjustments_by_comment','balance_minus_all_deal_cash_sum']},ensure_ascii=False,indent=2))
