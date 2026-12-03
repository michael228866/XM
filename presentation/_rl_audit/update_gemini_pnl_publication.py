from pathlib import Path
import json,shutil,hashlib,re
from urllib.parse import unquote
ROOT=Path(r'D:\XM');SRC=ROOT/'presentation';DST=ROOT/'數據'/'presentation';OUT=Path(__file__).parent
name='XM_強化學習完整研究歷程與證據.md';p=DST/name
body=p.read_text(encoding='utf-8');section=(OUT/'gemini_pnl_section_20261203.md').read_text(encoding='utf-8')
if '## 16. Gemini' in body:raise SystemExit('Supplement exists; refusing duplicate insertion.')
body=body.replace('## 附錄 A.',section+'\n\n## 附錄 A.',1)
source=(SRC/name).read_text(encoding='utf-8')
callout=next(l for l in source.splitlines() if l.startswith('**Gemini 實際保存損益更新'))
body=body.replace('## 1. 證據規則、調查範圍與限制',callout+'\n\n## 1. 證據規則、調查範圍與限制',1)
p.write_text(body,encoding='utf-8')
files=['build_report.py','validate_report.py','report_validation.json','summarize_gemini_recorded_pnl.py','gemini_recorded_pnl_20261203.json','write_gemini_pnl_section.py','gemini_pnl_section_20261203.md','update_gemini_pnl_publication.py']
for n in files:shutil.copy2(OUT/n,DST/'_rl_audit'/n)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
mp=DST/'_rl_audit'/'publication_manifest.json';m=json.loads(mp.read_text(encoding='utf-8'));m.update(original_sha256=sha(SRC/name),published_sha256=sha(p),gemini_pnl_supplement={'asof':'2026-12-03','csv_sha256':json.loads((OUT/'gemini_recorded_pnl_20261203.json').read_text(encoding='utf-8'))['source_sha256'],'raw_csv_and_runtime_retention':'Local only; not copied into Git','summary_json':'presentation/_rl_audit/gemini_recorded_pnl_20261203.json'})
mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
links=[u for _,u in re.findall(r'!?\[([^\]]+)\]\(([^)]+)\)',body) if '://' not in u and not u.startswith('#')]
missing=[u for u in links if not (DST/unquote(u)).resolve().exists()]
assert not missing,missing
vp=DST/'_rl_audit'/'publication_validation.json';v=json.loads(vp.read_text(encoding='utf-8'));v.update(checked_local_links=len(links),missing_links=missing,report_sha256=sha(p),gemini_supplement_net_pnl='-172.91',gemini_usd_verified_subset_net_pnl='-237.11')
v['package_files']=sum(p.is_file() for p in (DST/'_rl_audit').rglob('*'))
vp.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(v,ensure_ascii=False,indent=2))
