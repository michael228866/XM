from pathlib import Path
import json,re,hashlib
OUT=Path(__file__).parent;ROOT=Path(r'D:\XM')
inv=json.loads((OUT/'inventory.json').read_text(encoding='utf-8'))['files'];result=[]
for m in inv:
 if '/_archive_20260514/old_models/' not in m['path'] or not m['path'].endswith('.json'):continue
 with (ROOT/m['path']).open('rb') as f:
  head=f.read(150000);f.seek(max(0,m['size']-150000));tail=f.read()
 s=(head+tail).decode('utf-8',errors='replace')
 result.append({'path':m['path'],'objectives':sorted(set(re.findall(r'(?:binary:logistic|multi:softprob|reg:squarederror)',s))),
 'parameters':{n:re.findall('"'+n+r'"\s*:\s*"?([0-9]+)',s) for n in ['num_feature','num_class','num_trees']},'learner_marker':bool(re.search(r'"learner"\s*:',s))})
(OUT/'old_model_headers.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
