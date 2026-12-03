from pathlib import Path
import json,re,subprocess
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent;inv=json.loads((OUT/'inventory.json').read_text(encoding='utf-8'))['files']
pat=re.compile(r'\b(PPO|A2C|DQN|SAC|TD3|DDPG|TRPO|REINFORCE)\b|stable_baselines|強化學習|NVIDIA|GeForce|RTX\s*\d|CUDA out of memory|CUDA error|GPU Enabled|Using GPU|Training DRL|explained_variance|entropy_loss|approx_kl',re.I)
disk=[];logcount=0;utf16count=0
for m in inv:
 if m['vendor'] or m['generated'] or m['size']>12_000_000:continue
 p=ROOT/m['path']
 if p.suffix.lower() not in ['.py','.md','.log','.txt','.json','.jsonl','.ps1','.bat','.csv','.ipynb']:continue
 raw=p.read_bytes();is16=raw.startswith((b'\xff\xfe',b'\xfe\xff'))
 if p.suffix=='.log':logcount+=1
 if is16:utf16count+=1
 if not is16 and p.suffix!='.log':continue
 s=raw.decode('utf-16' if is16 else 'utf-8-sig',errors='replace')
 hits=[(i,l[:700]) for i,l in enumerate(s.splitlines(),1) if pat.search(l)]
 if hits:disk.append({'path':m['path'],'encoding':'utf-16' if is16 else 'utf-8-sig','hits':hits})
g=json.loads((OUT/'git_inventory.json').read_text(encoding='utf-8'));objs={}
for l in g['objects']:
 x=l.split(' ',1)
 if len(x)==2 and Path(x[1]).suffix.lower() in ['.py','.ipynb','.md','.txt','.log','.yml','.yaml','.toml','.bat','.ps1']:objs.setdefault(x[0],[]).append(x[1])
p=subprocess.Popen(['git','-C',str(ROOT/'數據'),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE);gh=[];ng=0
for oid,paths in objs.items():
 p.stdin.write((oid+'\n').encode());p.stdin.flush();h=p.stdout.readline().split();raw=p.stdout.read(int(h[2]));p.stdout.read(1)
 if not raw.startswith((b'\xff\xfe',b'\xfe\xff')):continue
 ng+=1;s=raw.decode('utf-16',errors='replace');hits=[(i,l[:700]) for i,l in enumerate(s.splitlines(),1) if pat.search(l)]
 if hits:gh.append({'oid':oid,'paths':paths,'hits':hits})
p.stdin.close();p.wait()
out={'project_logs_checked_including_empty':logcount,'UTF16_text_files_checked':utf16count,'disk_hits':disk,'Git_UTF16_blobs_checked':ng,'git_hits':gh}
(OUT/'encoding_followup.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False,indent=2)[:10000])
