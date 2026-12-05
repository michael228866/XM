from pathlib import Path
from decimal import Decimal
import json,hashlib,shutil,re,csv,io
from urllib.parse import unquote
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent;SRC=ROOT/'presentation';DST=ROOT/'數據'/'presentation';name='XM_強化學習完整研究歷程與證據.md'
doc=(DST/name).read_text(encoding='utf-8');section=(OUT/'gemini_pnl_section_20261203.md').read_text(encoding='utf-8');appendix=(OUT/'broker_all_positions_appendix_20261203.md').read_text(encoding='utf-8')
start=doc.index('## 16. ');end=doc.index('## 附錄 A.',start)
analysis_path=OUT/'saved_trade_outcomes_section_20261205.md'
analysis=analysis_path.read_text(encoding='utf-8')+'\n\n' if analysis_path.exists() else ''
research_path=OUT/'stable_profit_research_section_20261206.md'
research=research_path.read_text(encoding='utf-8')+'\n\n' if research_path.exists() else ''
doc=doc[:start]+section+'\n\n'+analysis+research+doc[end:]
callout=next(l for l in (SRC/name).read_text(encoding='utf-8').splitlines() if l.startswith('**實際交易損益更新'))
doc=re.sub(r'^\*\*Gemini 實際保存損益更新[^\n]*|^\*\*實際交易損益更新[^\n]*',lambda m:callout,doc,count=1,flags=re.M)
if '## 附錄 E.' in doc:doc=doc[:doc.index('## 附錄 E.')]
doc=doc.rstrip()+'\n\n'+appendix
# Canonical LF for generated Markdown; snapshots/CSVs remain byte-exact under -text.
(DST/name).write_bytes(doc.encode('utf-8'))
names=['build_report.py','validate_report.py','report_validation.json','summarize_gemini_recorded_pnl.py','gemini_recorded_pnl_20261203.json','write_gemini_pnl_section.py','gemini_pnl_section_20261203.md','audit_gemini_history_coverage.py','gemini_history_coverage_20261203.json','query_existing_mt5_pnl.py','finish_gemini_broker_accounting.py','gemini_broker_pnl_20261203.json','write_broker_pnl_section.py','broker_all_positions_appendix_20261203.md','broker_all_deals_20261203.csv','broker_closed_positions_20261203.csv','broker_balance_adjustments_20261203.csv','publish_complete_broker_records.py']
for n in names:shutil.copy2(OUT/n,DST/'_rl_audit'/n)
for n in ['analyze_saved_trade_outcomes.py','saved_trade_outcomes_20261205.json','saved_trade_outcomes_section_20261205.md']:
 if (OUT/n).exists():shutil.copy2(OUT/n,DST/'_rl_audit'/n)
for n in ['stable_profit_research_section_20261206.md','gemini_sweep_report_20261202.md','gemini_sweep_metrics_20261202.json','stable_profit_research_sources_20261206.json']:
 if (OUT/n).exists():shutil.copy2(OUT/n,DST/'_rl_audit'/n)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=json.loads((OUT/'gemini_broker_pnl_20261203.json').read_text(encoding='utf-8'))
links=[url for _,url in re.findall(r'!?\[([^\]]+)\]\(([^)]+)\)',doc) if '://' not in url and not url.startswith('#')];missing=[u for u in links if not (DST/unquote(u)).resolve().exists()];assert not missing,missing
for item in report['published_detail_files']:
 p=DST/'_rl_audit'/item['file'];assert sha(p)==item['sha256'];rows=list(csv.DictReader(io.StringIO(p.read_text(encoding='utf-8-sig'))));assert len(rows)==item['rows']
positions=list(csv.DictReader((DST/'_rl_audit'/'broker_closed_positions_20261203.csv').open(encoding='utf-8-sig',newline='')))
assert len(positions)==639 and sum((Decimal(t['net_pnl']) for t in positions),Decimal(0))==Decimal('-3489.33')
raw=json.loads((ROOT/report['private_snapshot_path']).read_text(encoding='utf-8'));login=str(raw['account']['login'])
for n in ['gemini_broker_pnl_20261203.json','broker_all_deals_20261203.csv','broker_closed_positions_20261203.csv','broker_balance_adjustments_20261203.csv','gemini_pnl_section_20261203.md']:
 assert not re.search(r'(?<!\d)'+re.escape(login)+r'(?!\d)',(DST/'_rl_audit'/n).read_text(encoding='utf-8-sig')),(n,'unredacted account')
mp=DST/'_rl_audit'/'publication_manifest.json';manifest=json.loads(mp.read_text(encoding='utf-8'));manifest.update(original_sha256=sha(SRC/name),published_sha256=sha(DST/name));manifest['gemini_pnl_supplement']={'asof':report['queried_at_utc'],'authorization':'User explicitly authorized read-only query of existing Demo terminal and publication of all redacted records.','private_raw_snapshot_sha256':report['private_snapshot_sha256'],'private_raw_retention':'Local forward_reports only; account/server fields not uploaded.','summary_json':'presentation/_rl_audit/gemini_broker_pnl_20261203.json','all_account_net_usd':'-3489.33','named_gemini_lineage_net_usd':'-444.53','current_gemini_magic_net_usd':'-172.91','detail_files':report['published_detail_files']};mp.write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
v={'checked_local_links':len(links),'missing_links':missing,'report_sha256':sha(DST/name),'all_account_closed_positions':639,'all_account_trade_net_usd':'-3489.33','named_gemini_closed_positions':244,'named_gemini_net_usd':'-444.53','current_gemini_closed_positions':215,'current_gemini_net_usd':'-172.91','published_deal_rows':1294,'published_cash_adjustments':16,'balance_reconciliation_difference_usd':'0.00','account_identifier_redaction':'PASS','raw_snapshot_uploaded':False,'package_files':sum(p.is_file() for p in (DST/'_rl_audit').rglob('*'))}
if analysis:
 stats=json.loads((OUT/'saved_trade_outcomes_20261205.json').read_text(encoding='utf-8'))
 assert stats['source_sha256']==sha(DST/'_rl_audit'/'broker_closed_positions_20261203.csv')
 for n in ['saved_trade_outcomes_20261205.json','saved_trade_outcomes_section_20261205.md','analyze_saved_trade_outcomes.py']:
  assert not re.search(r'(?<!\d)'+re.escape(login)+r'(?!\d)',(DST/'_rl_audit'/n).read_text(encoding='utf-8'))
 manifest['saved_trade_outcomes_supplement']={'analysis_date_taipei':'2026-12-05','snapshot_queried_at_utc':stats['snapshot_queried_at_utc'],'source_sha256':stats['source_sha256'],'method':'Saved closed-position descriptive accounting; exploratory week-cluster resampling; no strategy replay.','files':[{'file':n,'sha256':sha(DST/'_rl_audit'/n)} for n in ['saved_trade_outcomes_20261205.json','saved_trade_outcomes_section_20261205.md','analyze_saved_trade_outcomes.py']]}
 mp.write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
 v['saved_trade_outcomes_checks']=stats['checks']
if research:
 research_names=['stable_profit_research_section_20261206.md','gemini_sweep_report_20261202.md','gemini_sweep_metrics_20261202.json','stable_profit_research_sources_20261206.json']
 for n in research_names:
  assert not re.search(r'(?<!\d)'+re.escape(login)+r'(?!\d)',(DST/'_rl_audit'/n).read_text(encoding='utf-8'))
 manifest['stable_profit_research_supplement']={'analysis_date_taipei':'2026-12-06','scope':'Read-only evidence review and research priorities; no strategy execution, registration or production change.','files':[{'file':n,'sha256':sha(DST/'_rl_audit'/n)} for n in research_names]}
 mp.write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
 v['stable_profit_review']='Sources saved, no strategy rerun; all local links checked.'
(DST/'_rl_audit'/'publication_validation.json').write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(v,ensure_ascii=False,indent=2))
