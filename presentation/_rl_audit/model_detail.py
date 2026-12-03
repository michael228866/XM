from pathlib import Path
import json,zipfile,hashlib,io,pickletools,collections
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent
files=json.loads((OUT/'inventory.json').read_text(encoding='utf-8'))['files']; rows=[]
for m in files:
 if m['vendor'] or m['generated'] or not m['path'].endswith('.zip'):continue
 p=ROOT/m['path']
 try:
  with zipfile.ZipFile(p) as z:
   if 'data' not in z.namelist() or 'policy.pth' not in z.namelist():continue
   d=json.loads(z.read('data'));e={**m,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'policy_sha256':hashlib.sha256(z.read('policy.pth')).hexdigest(),'data':d,'system':z.read('system_info.txt').decode(),'ziptime':z.getinfo('data').date_time}
   strings=[]
   try:
    with zipfile.ZipFile(io.BytesIO(z.read('policy.pth'))) as inner:
     name=next(n for n in inner.namelist() if n.endswith('data.pkl'))
     strings=[a for op,a,pos in pickletools.genops(inner.read(name)) if op.name in ('BINUNICODE','SHORT_BINUNICODE')]
   except Exception as exc:strings=[str(exc)]
   e['policy_pickle_strings']=strings;rows.append(e)
 except Exception as exc:print('ERROR',m['path'],str(exc))
(OUT/'model_detail.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
for i,e in enumerate(rows):
 d=e['data']; print(json.dumps({'id':i+1,'path':e['path'],'sha':e['sha256'][:12],'policy':e['policy_sha256'][:12],'ziptime':e['ziptime'],**{k:d.get(k) for k in ['num_timesteps','_total_timesteps','_num_timesteps_at_start','_n_updates','_episode_num','learning_rate','ent_coef','n_steps','batch_size','n_epochs','gamma','gae_lambda','seed','policy_kwargs','start_time','device','_current_progress_remaining']},'obs':{k:v for k,v in d['observation_space'].items() if k!=':serialized:'},'action':{k:v for k,v in d['action_space'].items() if k!=':serialized:'}},ensure_ascii=False))
print('unique',len({e['sha256'] for e in rows}),'policies',len({e['policy_sha256'] for e in rows}))
