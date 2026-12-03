# Executed only with CPython 3.10. Reads code objects; never exec/eval/imports project code.
import marshal,dis,types,json,io,hashlib
from pathlib import Path
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent;R=ROOT/'數據'
def summarize(c):
 return {'name':c.co_name,'firstlineno':c.co_firstlineno,'names':c.co_names,'consts':[repr(x)[:1200] for x in c.co_consts if not isinstance(x,types.CodeType)],'code_sha256':hashlib.sha256(c.co_code).hexdigest(),'children':[summarize(x) for x in c.co_consts if isinstance(x,types.CodeType)]}
def functions(c,prefix=''):
 d={prefix+c.co_name:summarize(c)}
 for x in c.co_consts:
  if isinstance(x,types.CodeType):d.update(functions(x,prefix+c.co_name+'.'))
 return d
results=[]
for name in ['drl_trading_v2','drl_train_candidate','drl_backtest']:
 p=R/'_archive_20260514'/'cache'/'__pycache__'/(name+'.cpython-310.pyc')
 with p.open('rb') as f:header=f.read(16);old=marshal.load(f)
 current=compile((R/(name+'.py')).read_bytes(),old.co_filename,'exec',dont_inherit=True)
 a=functions(old);b=functions(current);changes=[]
 for k in a.keys()|b.keys():
  if k not in a or k not in b:changes.append({'function':k,'kind':'added/deleted'});continue
  fields=[x for x in ['consts','names','code_sha256'] if a[k][x]!=b[k][x]]
  if fields:changes.append({'function':k,'fields':fields})
 stream=io.StringIO();dis.dis(old,file=stream)
 (OUT/(name+'_20260513_disassembly.txt')).write_text(stream.getvalue(),encoding='utf-8')
 results.append({'path':str(p.relative_to(ROOT)),'summary':summarize(old),'current_differences':changes})
(OUT/'pyc310_analysis.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps([{'path':r['path'],'current_differences':r['current_differences'],'top_consts':r['summary']['consts']} for r in results],ensure_ascii=False))
