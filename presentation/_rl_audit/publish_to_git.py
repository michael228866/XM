"""Package the completed read-only report for Git; never runs research code."""
from pathlib import Path
import shutil,json,hashlib,re,subprocess
from urllib.parse import unquote,quote
ROOT=Path(r'D:\XM');REPO=ROOT/'數據';SRC=ROOT/'presentation';DST=REPO/'presentation';AUDIT='_rl_audit'
name='XM_強化學習完整研究歷程與證據.md'
if (DST/name).exists() or (DST/AUDIT).exists():
 raise SystemExit('Destination exists; refusing to overwrite existing files.')
tracked=set(subprocess.check_output(['git','-C',str(REPO),'ls-files','-z']).decode('utf-8').split('\0'))
shutil.copytree(SRC/AUDIT,DST/AUDIT)
reference=DST/AUDIT/'reference';reference.mkdir()
manifest=[];mapping={};omitted=[]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rewrite(match):
 bang,label,url=match.groups()
 if '://' in url or url.startswith('#') or not url.startswith('../'):return match.group(0)
 p=(SRC/unquote(url)).resolve()
 try:relative=p.relative_to(REPO).as_posix()
 except ValueError:relative=None
 if relative in tracked:return f'{bang}[{label}]({quote("../"+relative,safe="/:._-")})'
 if p.suffix.lower() in {'.py','.md','.xlsx','.png'} and p.stat().st_size<=5_000_000:
  if str(p) not in mapping:
   h=digest(p);target=reference/(h[:12]+'_'+p.name)
   if not target.exists():shutil.copy2(p,target)
   mapping[str(p)]=target.relative_to(DST).as_posix()
   manifest.append({'original_path':str(p),'repository_path':target.relative_to(REPO).as_posix(),'sha256':h,'bytes':p.stat().st_size})
  return f'{bang}[{label}]({quote(mapping[str(p)],safe="/:._-")})'
 omitted.append(str(p));return '`'+label+'`'
original=(SRC/name).read_text(encoding='utf-8')
body=re.sub(r'(!?)\[([^\]]+)\]\(([^)]+)\)',rewrite,original)
note='\n\n> Git 保存版：本文件由 `D:\\XM\\presentation` 的完整報告複製而來，只調整來源連結。Git 已追蹤的來源連至儲存庫；小型未追蹤程式、Excel 與曲線另附於 `_rl_audit/reference/`。依專案政策留在本機的行情、模型與 runtime 資料保留原始路徑文字，其 SHA／統計／metadata 見內文及考古 JSON；本次沒有將它們匯入 Git，也不將本機路徑稱為遠端備份。\n'
body=body.replace('\n',note+'\n',1)
(DST/name).write_text(body,encoding='utf-8')
manifest_doc={'original_report':str(SRC/name),'original_sha256':digest(SRC/name),'published_report':name,'published_sha256':digest(DST/name),'copied_references':manifest,'local_only_source_paths':sorted(set(omitted))}
(DST/AUDIT/'publication_manifest.json').write_text(json.dumps(manifest_doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
bad=[];count=0
for _,url in re.findall(r'!?\[([^\]]+)\]\(([^)]+)\)',body):
 if '://' in url or url.startswith('#'):continue
 count+=1
 if not (DST/unquote(url)).resolve().exists():bad.append(url)
if bad:raise SystemExit('Missing links: '+repr(bad))
result={'checked_local_links':count,'missing_links':bad,'copied_reference_files':len(manifest),'local_only_sources':len(set(omitted)),'package_files':sum(1 for p in (DST/AUDIT).rglob('*') if p.is_file()),'report_sha256':digest(DST/name)}
(DST/AUDIT/'publication_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
