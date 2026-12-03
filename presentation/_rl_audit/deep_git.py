from pathlib import Path
import json,subprocess,re,collections,hashlib,zipfile,io,xml.etree.ElementTree as ET,pickletools,datetime
ROOT=Path(r'D:\XM');REPO=ROOT/'數據';OUT=Path(__file__).parent
def git(*args):return subprocess.check_output(['git','-C',str(REPO),*args])
g=json.loads((OUT/'git_inventory.json').read_text(encoding='utf-8'))
un=[l.split() for l in g['fsck'].splitlines() if l.startswith('unreachable ')]
rows=[];commits=[];paths={}
for _,typ,oid in un:
 if typ=='commit':commits.append(git('show','-s','--format=%H %aI %cI %s',oid).decode().strip())
 if typ=='tree':
  for line in git('ls-tree','-r',oid).decode('utf-8',errors='replace').splitlines():
   if '\t' not in line:continue
   header,path=line.split('\t',1);parts=header.split()
   if len(parts)==3:paths.setdefault(parts[2],set()).add(path)
for _,typ,oid in un:
 if typ!='blob':continue
 size=int(git('cat-file','-s',oid));e={'oid':oid,'size':size,'paths':sorted(paths.get(oid,[]))};rows.append(e)
 if size>12_000_000:e['skipped']='size > 12 MB; path inventory only';continue
 raw=git('cat-file','blob',oid)
 if raw.startswith(b'PK'):
  try:
   with zipfile.ZipFile(io.BytesIO(raw)) as z:e['zip_entries']=z.namelist()
  except Exception as exc:e['error']=str(exc)
 elif b'\0' not in raw[:100]:
  txt=raw.decode('utf-8',errors='replace')
  hits=[(i,l[:500]) for i,l in enumerate(txt.splitlines(),1) if re.search(r'\b(PPO|A2C|DQN|SAC|TD3|DDPG|TRPO|RecurrentPPO|MaskablePPO)\b|stable_baselines|強化學習|reward hacking',l,re.I)]
  if hits:e['RL_hits']=hits
(OUT/'unreachable_detail.json').write_text(json.dumps({'unreachable_counts':dict(collections.Counter(x[1] for x in un)),'commits':commits,'blobs':rows},ensure_ascii=False,indent=2),encoding='utf-8')
print('UNREACHABLE COMMITS',json.dumps(commits,ensure_ascii=False));print('RL UNREACHABLE',json.dumps([e for e in rows if 'RL_hits' in e or 'zip_entries' in e],ensure_ascii=False));print('large skipped',[(e['oid'],e['paths'],e['size']) for e in rows if 'skipped' in e])
inv=json.loads((OUT/'inventory.json').read_text(encoding='utf-8'))['files'];extras={}
for m in inv:
 if m['vendor'] or m['generated']:continue
 p=ROOT/m['path']
 if p.suffix.lower() in ['.xlsx','.xls']:
  e={**m,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
  try:
   with zipfile.ZipFile(p) as z:
    e['docprops']={n:z.read(n).decode() for n in ['docProps/core.xml','xl/workbook.xml'] if n in z.namelist()}
    sheets=[]
    for n in z.namelist():
     if not re.fullmatch(r'xl/worksheets/sheet\d+.xml',n):continue
     doc=ET.fromstring(z.read(n)); ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'};r=doc.findall('.//s:sheetData/s:row',ns)
     sheets.append({'name':n,'rows_including_header':len(r),'first_rows':[ET.tostring(x,encoding='unicode') for x in r[:3]],'last_row':ET.tostring(r[-1],encoding='unicode') if r else None})
    e['sheets']=sheets
  except Exception as exc:e['error']=str(exc)
  extras[m['path']]=e
extras['tensorboard_files']=[m['path'] for m in inv if not m['vendor'] and not m['generated'] and ('tfevents' in m['path'] or 'tensorboard' in m['path'].lower())]
extras['archive_formats']=[m for m in inv if not m['vendor'] and not m['generated'] and Path(m['path']).suffix.lower() in ['.7z','.rar','.tar','.gz']]
(OUT/'extra_artifacts.json').write_text(json.dumps(extras,ensure_ascii=False,indent=2),encoding='utf-8')
print('EXCEL',json.dumps(extras,ensure_ascii=False)[:7000])
# Pickle opcode inspection only: dimensions after BINPERSID, no loads or reducers executed.
models=json.loads((OUT/'model_detail.json').read_text(encoding='utf-8')); layers=[];seen=set()
for e in models:
 if e['sha256'] in seen:continue
 seen.add(e['sha256']);d=[]
 with zipfile.ZipFile(ROOT/e['path']) as z:
  with zipfile.ZipFile(io.BytesIO(z.read('policy.pth'))) as inner:
   ops=list(pickletools.genops(inner.read(next(n for n in inner.namelist() if n.endswith('data.pkl')))))
   name=None
   for j,(op,arg,pos) in enumerate(ops):
    if op.name in ['BINUNICODE','SHORT_BINUNICODE'] and (arg.endswith('.weight') or arg.endswith('.bias')):name=arg
    if op.name=='BINPERSID' and name:
     dims=[]
     for op2,a2,pos2 in ops[j+2:j+9]:
      if op2.name.startswith('BININT'):dims.append(a2)
      elif op2.name.startswith('TUPLE'):break
     d.append({'name':name,'shape':dims,'pickle_byte_offset':pos});name=None
 layers.append({'sha256':e['sha256'],'path':e['path'],'layers':d})
(OUT/'policy_shapes.json').write_text(json.dumps(layers,ensure_ascii=False,indent=2),encoding='utf-8')
print('LAYERS',json.dumps(layers[:2],ensure_ascii=False))
