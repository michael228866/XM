"""Static/read-only RL archaeology. Does not import any project trading module."""
from pathlib import Path
from datetime import datetime,timezone
import os,re,json,hashlib,zipfile,subprocess,collections,ast,csv,time

ROOT=Path(r'D:\XM');REPO=ROOT/'數據';OUT=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git','-C',str(REPO),*args])
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def stamp(t):return datetime.fromtimestamp(t).astimezone().isoformat()
def dump(name,v):(OUT/name).write_text(json.dumps(v,ensure_ascii=False,indent=2,default=list)+'\n',encoding='utf-8')

def main():
 start=time.time();files=[];dirs=[];errors=[]
 for base,ds,fs in os.walk(ROOT,followlinks=False,onerror=lambda e:errors.append(str(e))):
  dirs.append(str(Path(base).relative_to(ROOT)))
  for n in fs:
   p=Path(base)/n
   try:
    st=p.stat();rel=p.relative_to(ROOT).as_posix()
    generated=rel.startswith('presentation/') or '/presentation/' in rel
    vendor=any(x in p.parts for x in ['.venv','venv','node_modules','_lib','.git','.research_tools'])
    files.append({'path':rel,'size':st.st_size,'ctime':stamp(st.st_ctime),'mtime':stamp(st.st_mtime),'vendor':vendor,'generated':generated})
   except OSError as e:errors.append(str(e))
 dump('inventory.json',{'root':str(ROOT),'files':files,'directories':dirs,'errors':errors})
 print('inventory',len(files),'directories',len(dirs),flush=True)
 patterns={'RL_import':r'\b(?:PPO|A2C|DQN|DDPG|TD3|SAC|TRPO|RecurrentPPO|MaskablePPO)\b|stable_baselines|reinforcement|強化學習',
  'symptoms':r'不交易|不下單|過度交易|不收斂|reward hacking|explained_variance|approx_kl|total_timesteps|entropy_loss|eval/[a-z_]+|fps\s*\|',
  'hardware':r'NVIDIA|GeForce|RTX\s*\d|CUDA out of memory|CUDA error|LightGBMError|No OpenCL|GPU Tree Learner|CUDA is visible|GPU sanity|Training DRL'}
 scans=[];sources=[];readcount=0
 for meta in files:
  if meta['vendor'] or meta['generated']:continue
  p=ROOT/meta['path'];suf=p.suffix.lower()
  if suf not in {'.py','.md','.log','.txt','.json','.yaml','.yml','.ipynb','.toml','.csv','.jsonl','.bat','.ps1'}:continue
  if meta['size']>12_000_000:continue
  try:
   b=p.read_bytes()
   if b'\x00' in b[:100]:continue
   txt=b.decode('utf-8-sig',errors='replace');readcount+=1
  except OSError:continue
  hits={}
  for label,pat in patterns.items():
   found=[(i,line[:700]) for i,line in enumerate(txt.splitlines(),1) if re.search(pat,line,re.I)]
   if found:hits[label]=found
  if hits:
   scans.append({'path':meta['path'],'hits':hits,'sha256':hashlib.sha256(b).hexdigest()})
   if suf=='.py' and 'RL_import' in hits:
    constants={}
    try:
     tree=ast.parse(txt)
     for node in tree.body:
      if isinstance(node,ast.Assign):
       try:v=ast.literal_eval(node.value)
       except Exception:continue
       for target in node.targets:
        if isinstance(target,ast.Name):constants[target.id]=v
    except SyntaxError:pass
    sources.append({'path':meta['path'],'sha256':hashlib.sha256(b).hexdigest(),'constants':constants,'lines':len(txt.splitlines())})
 dump('text_scan.json',{'files_read':readcount,'matches':scans,'rl_python':sources})
 print('text files',readcount,'matches',len(scans),'rl_python copies',len(sources),flush=True)
 models=[];archives=[]
 for m in files:
  if m['vendor'] or m['generated']:continue
  p=ROOT/m['path']
  if p.suffix.lower() not in {'.zip','.7z','.rar','.tar','.gz','.pth','.pt','.pkl','.onnx','.npz','.tfevents'} and 'tfevents' not in p.name:continue
  if p.suffix.lower()=='.zip':
   try:
    with zipfile.ZipFile(p) as z:
     names=z.namelist();ent={'path':m['path'],'entries':names,'size':m['size']}
     archives.append(ent)
     if 'data' in names and 'policy.pth' in names:
      d=json.loads(z.read('data'));e={**m,'sha256':sha(p),'zip_entries':[{'name':i.filename,'date_time':i.date_time,'size':i.file_size} for i in z.infolist()],
       'metadata':{k:v for k,v in d.items() if not isinstance(v,dict) and k not in ['_last_obs','_last_original_obs','_last_episode_starts']},
       'spaces':{k:d[k] for k in ['observation_space','action_space','policy_class','policy_kwargs','lr_schedule','rollout_buffer_class'] if k in d},
       'policy_sha256':hashlib.sha256(z.read('policy.pth')).hexdigest(),
       'system_info':z.read('system_info.txt').decode() if 'system_info.txt' in names else None,
       'sb3_version':z.read('_stable_baselines3_version').decode() if '_stable_baselines3_version' in names else None}
      models.append(e)
   except Exception as exc:archives.append({'path':m['path'],'error':str(exc)})
  elif 'tfevents' in p.name or p.suffix.lower()=='.npz':archives.append({'path':m['path'],'size':m['size']})
 dump('models.json',{'ppo_models':models,'archives':archives})
 print('SB3 model copies',len(models),'unique archive',len({m['sha256'] for m in models}),'unique policy',len({m['policy_sha256'] for m in models}),flush=True)
 # Git commits, deleted paths, reflogs and reachable/unreachable object inventory.
 hist={}
 for key,args in {
  'commits':['log','--all','--format=%H %aI %cI %s'],
  'rl_history':['log','--all','--full-history','--format=%H %aI %cI %s','--','*drl*','*ppo*','*PPO*'],
  'deletions':['log','--all','--diff-filter=D','--name-status','--format=%H %aI %s'],
  'reflog':['reflog','show','--all','--date=iso','--format=%H %gd %gs'],
  'fsck':['fsck','--full','--no-reflogs','--unreachable']}.items():
  try:hist[key]=git(*args).decode('utf-8',errors='replace')
  except subprocess.CalledProcessError as exc:hist[key]=exc.output.decode('utf-8',errors='replace')
 objects=git('-c','core.quotepath=false','rev-list','--objects','--all').decode('utf-8',errors='replace').splitlines()
 hist['objects']=objects
 dump('git_inventory.json',hist)
 # Distinct historical project Python blobs, including source snapshots and differently named files.
 byoid={}
 for line in objects:
  a=line.split(' ',1)
  if len(a)==2 and a[1].lower().endswith(('.py','.ipynb')):byoid.setdefault(a[0],[]).append(a[1])
 hits=[]
 proc=subprocess.Popen(['git','-C',str(REPO),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 for oid,paths in byoid.items():
  proc.stdin.write((oid+'\n').encode());proc.stdin.flush()
  header=proc.stdout.readline().decode().split();size=int(header[2]);raw=proc.stdout.read(size);proc.stdout.read(1)
  txt=raw.decode('utf-8',errors='replace')
  if re.search(patterns['RL_import'],txt,re.I):
   file=OUT/'git_blobs'/f'{oid}.py';file.parent.mkdir(exist_ok=True);file.write_bytes(raw)
   hits.append({'oid':oid,'paths':paths,'size':size,'lines':len(txt.splitlines()),'RL_lines':[(i,l[:500]) for i,l in enumerate(txt.splitlines(),1) if re.search(patterns['RL_import'],l,re.I)]})
 proc.stdin.close();proc.wait()
 dump('git_python_rl.json',{'python_blobs_scanned':len(byoid),'rl_blobs':hits})
 print('git Python blobs',len(byoid),'RL hits',len(hits),'elapsed',round(time.time()-start,2),flush=True)

if __name__=='__main__':main()
