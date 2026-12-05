from pathlib import Path
import re,json,hashlib,collections,subprocess,urllib.parse,datetime
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent;P=OUT.parent/'XM_強化學習完整研究歷程與證據.md'
text=P.read_text(encoding='utf-8');issues=[]
links=[]
for label,url in re.findall(r'!?\[([^\]]+)\]\(([^)]+)\)',text):
 if '://' in url:continue
 p=(P.parent/urllib.parse.unquote(url)).resolve();links.append(str(p))
 if not p.exists():issues.append({'missing_link':url})
refs=[]
for path,a,b in re.findall(r'\[([^\]]+)\]\([^)]*\)，L(\d+)(?:–L(\d+))?',text):
 p=ROOT/path
 if not p.exists():issues.append({'missing_ref':path});continue
 count=len(p.read_text(encoding='utf-8-sig').splitlines());a=int(a);b=int(b) if b else a;refs.append((path,a,b,count))
 if a<1 or b<a or b>count:issues.append({'invalid_lines':path,'start':a,'end':b,'actual':count})
scan=json.loads((OUT/'text_scan.json').read_text(encoding='utf-8'))
sourcecheck=[]
paths=['數據/drl_trading_v2.py','數據/drl_train_candidate.py','數據/drl_backtest.py','數據/_archive_20260514/legacy_scripts/drl_trading_v1.py']
for path in paths:
 old=next(s['sha256'] for s in scan['rl_python'] if s['path']==path);new=hashlib.sha256((ROOT/path).read_bytes()).hexdigest();sourcecheck.append({'path':path,'unchanged':old==new,'sha256':new})
 if old!=new:issues.append({'source_changed':path})
models=json.loads((OUT/'model_detail.json').read_text(encoding='utf-8'));modelchecks=[]
for m in models:
 same=hashlib.sha256((ROOT/m['path']).read_bytes()).hexdigest()==m['sha256'];modelchecks.append({'path':m['path'],'unchanged':same})
 if not same:issues.append({'model_changed':m['path']})
market=json.loads((OUT/'market_inventory.json').read_text(encoding='utf-8'));csvcheck=[]
for m in market:
 s=(ROOT/m['path']).stat();same=s.st_size==m['size'] and datetime.datetime.fromtimestamp(s.st_mtime).astimezone().isoformat()==m['mtime']
 if not same:csvcheck.append(m['path']);issues.append({'csv_metadata_changed':m['path']})
distinct={m['sha256']:m for m in models};groups=collections.defaultdict(list)
for m in distinct.values():groups[m['data']['start_time']].append(m)
steps=sum(max(m['data']['num_timesteps']-m['data']['_num_timesteps_at_start'] for m in v) for v in groups.values())
facts={'ppo_files':len(models),'unique_ppo_weights':len(distinct),'learn_start_times':len(groups),'incremental_steps':steps,'market_format_files':len(market),'PPO_root_input_files':sum(m['RL_root_input'] for m in market),'market_synthetic_files':sum('synthetic_chain' in m['path'] for m in market),'market_non_synthetic_unique':len({m['sha256'] for m in market if 'synthetic_chain' not in m['path']}),'csv_size_mtime_unchanged':len(csvcheck)==0}
assert facts['ppo_files']==13 and facts['unique_ppo_weights']==9 and facts['learn_start_times']==8 and steps==7528448
assert facts['PPO_root_input_files']==21
if text.count('```')%2:issues.append({'markdown':'unbalanced fences'})
status=subprocess.check_output(['git','-C',str(ROOT/'數據'),'status','--porcelain','-uall']).decode('utf-8',errors='replace')
out={'report':str(P),'bytes':P.stat().st_size,'lines':len(text.splitlines()),'local_links_checked':len(links),'line_references_checked':len(refs),'issues':issues,'facts':facts,'research_source_hashes':sourcecheck,'ppo_hash_checks':modelchecks,'git_status_at_end':status,'research_execution':'User explicitly authorized read-only history/account queries on an existing Demo MT5 terminal for the PnL supplement; no new terminal launch, orders, transfers, strategy/model imports, predictions, runner starts, training or backtests.'}
(OUT/'report_validation.json').write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({k:v for k,v in out.items() if k not in ['git_status_at_end','research_source_hashes','ppo_hash_checks']},ensure_ascii=False,indent=2))
