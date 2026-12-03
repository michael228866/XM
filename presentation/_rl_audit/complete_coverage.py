from pathlib import Path
import json,subprocess,re,hashlib,zipfile,ast,pickletools,collections
ROOT=Path(r'D:\XM');REPO=ROOT/'數據';OUT=Path(__file__).parent
inv=json.loads((OUT/'inventory.json').read_text(encoding='utf-8'))['files']
pat=re.compile(rb'\b(?:PPO|A2C|A3C|DQN|DoubleDQN|DDPG|TD3|SAC|TRPO|REINFORCE|RecurrentPPO|MaskablePPO|QRDQN|TQC|ARS|RLlib|FinRL|ElegantRL)\b|Q[-_ ]learning|stable_baselines|gymnasium|reinforcement',re.I)
large=[];experts=[];othermodels=[];npzs=[]
for m in inv:
 if m['vendor'] or m['generated']:continue
 p=ROOT/m['path']
 if p.suffix=='.json' and m['size']>12_000_000:
  h=hashlib.sha256();hits=set();carry=b''
  with p.open('rb') as f:
   for b in iter(lambda:f.read(4*1024*1024),b''):
    h.update(b);hits.update(x.group().decode(errors='replace') for x in pat.finditer(carry+b));carry=b[-100:]
  large.append({**m,'sha256':h.hexdigest(),'RL_tokens':sorted(hits)})
 if ('gold_mtf' in p.name and p.suffix in ['.json','.txt']):
  raw=p.read_bytes();e={**m,'sha256':hashlib.sha256(raw).hexdigest()}
  if p.suffix=='.json':
   d=json.loads(raw);l=d.get('learner',{});e['learner_model_param']=l.get('learner_model_param');e['features']=l.get('feature_names');e['objective']=l.get('objective');e['tree_param']=l.get('gradient_booster',{}).get('gbtree_model_param');e['version']=d.get('version')
  else:
   t=raw.decode();e['header']=t.split('Tree=0')[0];e['training_parameters']=t[t.find('parameters:'):t.find('end of parameters')+17]
  experts.append(e)
 if p.suffix=='.pkl' and p.parent==ROOT:
  raw=p.read_bytes();strings=[]
  for op,arg,pos in pickletools.genops(raw):
   if op.name in ['SHORT_BINUNICODE','BINUNICODE','GLOBAL'] and isinstance(arg,str) and re.search(r'forest|classifier|regressor|sklearn|xgboost|lightgbm',arg,re.I):strings.append(arg)
  othermodels.append({**m,'sha256':hashlib.sha256(raw).hexdigest(),'class_strings':sorted(set(strings))})
 if p.suffix=='.npz':
  e={'path':m['path'],'size':m['size'],'arrays':[]}
  try:
   with zipfile.ZipFile(p) as z:
    for n in z.namelist():
     with z.open(n) as f:
      head=f.read(12);major=head[6]
      width=2 if major==1 else 4;hlen=int.from_bytes(head[8:8+width],'little');already=head[8+width:];rawheader=already+f.read(hlen-len(already))
      info=ast.literal_eval(rawheader.decode('latin1').strip());e['arrays'].append({'name':n,**info})
  except Exception as exc:e['error']=str(exc)
  npzs.append(e)
g=json.loads((OUT/'git_inventory.json').read_text(encoding='utf-8'));blobs={}
for l in g['objects']:
 x=l.split(' ',1)
 if len(x)==2 and Path(x[1]).suffix.lower() in ['.py','.ipynb','.md','.txt','.log','.yml','.yaml','.toml','.bat','.ps1']:blobs.setdefault(x[0],[]).append(x[1])
hits=[];checked=0
proc=subprocess.Popen(['git','-C',str(REPO),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
for oid,paths in blobs.items():
 proc.stdin.write((oid+'\n').encode());proc.stdin.flush();header=proc.stdout.readline().split();size=int(header[2]);raw=proc.stdout.read(size);proc.stdout.read(1);checked+=1
 if pat.search(raw):
  found=[(i,l[:400]) for i,l in enumerate(raw.decode('utf-8',errors='replace').splitlines(),1) if pat.search(l.encode())]
  hits.append({'oid':oid,'paths':paths,'hits':found})
proc.stdin.close();proc.wait()
out={'large_json':large,'experts':experts,'root_pickles':othermodels,'npz':npzs,'git_extended_text_blobs_scanned':checked,'git_extended_hits':hits}
(OUT/'extended_coverage.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print('large JSON',len(large),'RL hits',[(x['path'],x['RL_tokens']) for x in large if x['RL_tokens']]);print('experts',len(experts),'unique',len({e['sha256'] for e in experts}));print('NPZ',len(npzs),'errors',[e for e in npzs if 'error' in e]);print('Git extended',checked,'hits',len(hits));print('ROOT PKL',json.dumps(othermodels,ensure_ascii=False));print('GIT OTHER RL',json.dumps([h for h in hits if not any(x in str(h['paths']) for x in ['drl','AGENTS','gold_future','audit_gold_s4'])],ensure_ascii=False)[:4000])
