"""Explicitly authorized read-only query of an already-running MT5 terminal."""
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal
from collections import Counter,defaultdict
import sys,json,subprocess,hashlib,csv,importlib.util,re
ROOT=Path(r'D:\XM');REPO=ROOT/'數據';OUT=Path(__file__).parent
if '--authorized-existing-terminal-readonly' not in sys.argv:raise SystemExit('Explicit authorization flag required.')
terminal=r'D:\XM2\terminal64.exe'
def running():
 command="@(Get-Process -Name terminal64 -ErrorAction SilentlyContinue | Select-Object Id,Path) | ConvertTo-Json -Compress"
 raw=subprocess.check_output(['powershell.exe','-NoProfile','-Command',command]).decode('utf-8-sig').strip()
 a=json.loads(raw) if raw else [];return a if isinstance(a,list) else [a]
before=running()
if not any(str(p.get('Path','')).lower()==terminal.lower() for p in before):raise SystemExit('Expected terminal is not running; refuse to launch MT5.')
import MetaTrader5 as mt5
spec=importlib.util.spec_from_file_location('readonly_ledger',REPO/'forward_trading_ledger_v1.py');ledger_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(ledger_module)
def dec(v):return Decimal(str(v))
def net(r):return sum((dec(r[k]) for k in ['profit','commission','swap','fee']),Decimal(0))
def metrics(ts):
 vals=[dec(t['accounting_net_pnl']) for t in ts if t['accounting_state']=='complete'];wins=sum((v for v in vals if v>0),Decimal(0));loss=-sum((v for v in vals if v<0),Decimal(0))
 return {'closed_positions':len(vals),'net_pnl':str(sum(vals,Decimal(0))),'gross_winning_pnl':str(wins),'gross_losing_pnl':str(loss),'wins':sum(v>0 for v in vals),'losses':sum(v<0 for v in vals),'breakeven':sum(v==0 for v in vals),'win_rate':sum(v>0 for v in vals)/len(vals) if vals else None,'profit_factor':str(wins/loss) if loss else None}
if not mt5.initialize(path=terminal,timeout=15000):raise SystemExit('Read-only IPC attach failed: '+repr(mt5.last_error()))
try:
 now=datetime.now(timezone.utc);account=mt5.account_info()
 if account is None or account.trade_mode!=mt5.ACCOUNT_TRADE_MODE_DEMO:raise SystemExit('Expected Demo account; stop without querying trades.')
 deals=mt5.history_deals_get(datetime(2000,1,1,tzinfo=timezone.utc),now)
 if deals is None:raise SystemExit('History query failed: '+repr(mt5.last_error()))
 positions=mt5.positions_get()
 if positions is None:raise SystemExit('Position query failed: '+repr(mt5.last_error()))
 info=mt5.terminal_info()
 private={'queried_at_utc':now.isoformat(),'account':account._asdict(),'terminal_path':info.path if info else None,'deals':[d._asdict() for d in deals],'positions':[p._asdict() for p in positions]}
finally:mt5.shutdown()
after=running()
if {p['Id'] for p in before}!={p['Id'] for p in after}:raise SystemExit('Terminal process set changed; inspect before any further action.')
raw=json.dumps(private,ensure_ascii=False,indent=2,default=str).encode('utf-8');private_dir=REPO/'forward_reports'/('gemini_live_accounting_'+now.strftime('%Y%m%dT%H%M%SZ'));private_dir.mkdir(exist_ok=False);(private_dir/'broker_snapshot.json').write_bytes(raw)
rows=[]
for d in deals:
 r={'deal_id':str(d.ticket),'order_id':str(d.order),'position_id':str(d.position_id),'deal_time':datetime.fromtimestamp(d.time,timezone.utc).isoformat(),'symbol':d.symbol,'magic':str(d.magic),'type':str(d.type),'entry':str(d.entry),'volume':str(d.volume),'price':str(d.price),'profit':str(d.profit),'commission':str(d.commission),'swap':str(d.swap),'fee':str(getattr(d,'fee',0)),'comment':d.comment,'account_login':str(account.login),'account_server':account.server,'currency':account.currency};rows.append(r)
trade_rows=[r for r in rows if r['type'] in ['0','1']];current=list(csv.DictReader((REPO/'gemini_trade_history.csv').open(encoding='utf-8-sig',newline='')));csv_ids={r['deal_id'] for r in current}
gpos={r['position_id'] for r in trade_rows if r['symbol']=='GOLD#' and r['magic']=='20260514' and r['entry']=='0'}
gemini_rows=[r for r in trade_rows if r['position_id'] in gpos];gledger=ledger_module.build_ledger(gemini_rows);gclosed=[t for t in gledger['trades'] if t['accounting_state']=='complete']
allledger=ledger_module.build_ledger(trade_rows)
by_magic=defaultdict(list)
for r in trade_rows:by_magic[r['magic']].append(r)
by_type=defaultdict(list)
for r in rows:by_type[r['type']].append(r)
missing=[r for r in gemini_rows if r['deal_id'] not in csv_ids];current_byid={r['deal_id']:r for r in current};mismatch=[]
for r in gemini_rows:
 if r['deal_id'] in current_byid and any(dec(r[k])!=dec(current_byid[r['deal_id']][k]) for k in ['volume','price','profit','commission','swap','fee']):mismatch.append(r['deal_id'])
monthly=defaultdict(list)
for t in gclosed:monthly[t['accounting_exit_time'][:7]].append(t)
missing_positions=[]
for t in gclosed:
 if any(i not in csv_ids for i in t['deal_ids']):missing_positions.append(t)
events=[r for r in rows if r['type'] not in ['0','1']]
pub={'queried_at_utc':now.isoformat(),'currency':account.currency,'account_type':'Demo','requested_history_start_utc':'2000-01-01T00:00:00+00:00','earliest_returned_deal_utc':min(r['deal_time'] for r in rows) if rows else None,'latest_returned_deal_utc':max(r['deal_time'] for r in rows) if rows else None,'deal_rows':len(rows),'trading_deal_rows':len(trade_rows),'current_balance':str(account.balance),'current_equity':str(account.equity),'current_credit':str(account.credit),'current_floating_pnl':str(account.profit),'current_positions':len(positions),'gemini_current_floating_pnl':str(sum((dec(p.profit)+dec(p.swap) for p in positions if p.symbol=='GOLD#' and (p.magic==20260514 or str(p.identifier) in gpos)),Decimal(0))),'gemini_position_basis':'GOLD# positions whose opening deal magic is 20260514; include every exit on those positions, even another magic.','gemini':metrics(gclosed),'gemini_accounting_states':dict(Counter(t['accounting_state'] for t in gledger['trades'])),'gemini_unresolved_positions':[{'state':t['accounting_state'],'issues':t['accounting_issues'],'observed_net_pnl':t['observed_net_pnl']} for t in gledger['trades'] if t['accounting_state']!='complete'],'gemini_deal_net':str(sum((net(r) for r in gemini_rows),Decimal(0))),'gemini_deal_rows':len(gemini_rows),'gemini_first_entry_utc':min((t['accounting_entry_time'] for t in gclosed),default=None),'gemini_last_exit_utc':max((t['accounting_exit_time'] for t in gclosed),default=None),'gemini_monthly_utc':{k:metrics(v) for k,v in sorted(monthly.items())},'csv_comparison':{'csv_deal_rows':len(current),'broker_gemini_deals_absent_from_csv':len(missing),'missing_deal_net':str(sum((net(r) for r in missing),Decimal(0))),'positions_with_missing_csv_deals':metrics(missing_positions),'matched_numeric_mismatches':len(mismatch),'csv_deal_ids_absent_from_broker':len(csv_ids-{r['deal_id'] for r in rows})},'all_trading':metrics(allledger['trades']),'all_trading_accounting_states':dict(Counter(t['accounting_state'] for t in allledger['trades'])),'all_trading_deal_net':str(sum((net(r) for r in trade_rows),Decimal(0))),'trading_by_deal_magic':{k:{'deal_rows':len(v),'deal_net':str(sum((net(r) for r in v),Decimal(0)))} for k,v in sorted(by_magic.items())},'nontrading_by_deal_type':{k:{'rows':len(v),'net':str(sum((net(r) for r in v),Decimal(0)))} for k,v in sorted(by_type.items()) if k not in ['0','1']},'all_deal_cash_sum':str(sum((net(r) for r in rows),Decimal(0))),'balance_minus_all_deal_cash_sum':str(dec(account.balance)-sum((net(r) for r in rows),Decimal(0))),'nontrading_comments':dict(Counter(r['comment'] for r in events)),'private_snapshot_path':str((private_dir/'broker_snapshot.json').relative_to(ROOT)),'private_snapshot_sha256':hashlib.sha256(raw).hexdigest(),'terminal_process_set_unchanged':True,'limitations':['Current Demo account only; other accounts are outside query.','Magic identifies program convention, not every historical model version.','Full returned broker history checked; cannot prove broker has never purged data.','No orders, transfers, training, replay, restart or setting changes performed.']}
pub['nontrading_comments']={re.sub(r'\d{6,}','[redacted]',key):value for key,value in pub['nontrading_comments'].items()}
assert not mismatch
assert sum(v['closed_positions'] for v in pub['gemini_monthly_utc'].values())==pub['gemini']['closed_positions']
assert sum((dec(v['net_pnl']) for v in pub['gemini_monthly_utc'].values()),Decimal(0))==dec(pub['gemini']['net_pnl'])
(OUT/'gemini_broker_pnl_20261203.json').write_text(json.dumps(pub,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(pub,ensure_ascii=False,indent=2))
