from pathlib import Path
import json,hashlib,zipfile,io,sys,struct,datetime
ROOT=Path(r'D:\XM'); OUT=Path(__file__).parent
inv=json.loads((OUT/'inventory.json').read_text(encoding='utf-8'))['files']
sys.path.insert(0,str(ROOT/'presentation'/'_lib'))
from PIL import Image,ImageOps,ImageDraw
curves=[];seen={}
for m in inv:
 if m['vendor'] or m['generated']:continue
 p=ROOT/m['path']
 if p.suffix=='.png' and ('drl' in p.name.lower() or 'ppo' in p.name.lower()):
  h=hashlib.sha256(p.read_bytes()).hexdigest()
  e={**m,'sha256':h}
  if h not in seen:seen[h]=len(seen)+1
  e['curve_id']=seen[h];curves.append(e)
unique={c['curve_id']:c for c in curves}
canvas=Image.new('RGB',(1500,420*((len(unique)+2)//3)),'white');draw=ImageDraw.Draw(canvas)
for j,(i,c) in enumerate(unique.items()):
 im=Image.open(ROOT/c['path']).convert('RGB');im.thumbnail((495,380))
 x=(j%3)*500;y=(j//3)*420;canvas.paste(im,(x,y+30));draw.text((x+5,y+5),f"Curve {i} {Path(c['path']).parent.name[:42]}",fill='black')
canvas.save(OUT/'curves_contact.png')
(OUT/'curves.json').write_text(json.dumps(curves,ensure_ascii=False,indent=2),encoding='utf-8')
print('curves',json.dumps(curves,ensure_ascii=False))
market=json.loads((OUT/'market_inventory.json').read_text(encoding='utf-8'))
print('ROOT INPUT',json.dumps([m for m in market if m['RL_root_input']],ensure_ascii=False))
print('OTHER CSV',json.dumps([{'path':m['path'],'rows':m['data_rows'],'first':m['first'],'last':m['last']} for m in market if not m['RL_root_input']],ensure_ascii=False))
pycs=[]
for m in inv:
 if m['vendor'] or m['generated']:continue
 p=ROOT/m['path']
 if p.suffix=='.pyc' and any(s in p.name for s in ['drl','return_regressor']):
  b=p.read_bytes();flag=struct.unpack('<I',b[4:8])[0];e={**m,'magic':b[:4].hex(),'flags':flag,'sha256':hashlib.sha256(b).hexdigest()}
  if flag==0:e.update(source_unix_timestamp=struct.unpack('<I',b[8:12])[0],source_bytes=struct.unpack('<I',b[12:16])[0])
  pycs.append(e)
(OUT/'pyc_headers.json').write_text(json.dumps(pycs,ensure_ascii=False,indent=2),encoding='utf-8')
print('PYCS',json.dumps(pycs,ensure_ascii=False))
