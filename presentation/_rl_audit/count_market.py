from pathlib import Path
import json,csv,re,hashlib,time,collections
ROOT=Path(r'D:\XM');HERE=Path(__file__).resolve().parent
files=json.loads((HERE/'inventory.json').read_text(encoding='utf-8'))['files']
results=[];seen={};start=time.time()
for meta in files:
 if meta['vendor'] or meta['generated'] or not meta['path'].lower().endswith('.csv'):continue
 p=ROOT/meta['path']
 with p.open('rb') as f:sample=f.read(2048)
 enc='utf-16' if sample.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
 try:header=sample.decode(enc,errors='ignore').splitlines()[0]
 except (IndexError,UnicodeError):continue
 market=(bool(re.search(r'(?:GOLD|SILVER|XAUEUR|XPTUSD|XPDUSD)#_',p.name,re.I)) or p.name=='GOLD_MICRO.csv' or
         (re.search(r'(?i)(?:<OPEN>|[\t,]open[\t,])',header) and re.search(r'(?i)(?:<HIGH>|[\t,]high[\t,])',header)))
 if not market:continue
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
 digest=h.hexdigest()
 if digest in seen:
  results.append({**seen[digest],'path':meta['path'],'mtime':meta['mtime'],'size':meta['size'],
   'RL_root_input':p.parent==ROOT/'數據' and p.name.startswith('GOLD#_'),
   'duplicate_of':seen[digest]['path']});continue
 delim='\t' if '\t' in header else ','
 cols=next(csv.reader([header],delimiter=delim));normalized=[s.strip('<>" ').lower() for s in cols]
 hasheader=any(s in normalized for s in ['open','high','date','datetime'])
 idxdate=next((normalized.index(x) for x in ['date','datetime','time','timestamp'] if x in normalized),0)
 idxtime=normalized.index('time') if 'date' in normalized and 'time' in normalized else None
 n=blank=bad=disorder=0;first=last=minv=maxv=prev=None
 # Only parse time fields for qualification; no features, signals, training, or backtesting.
 with p.open(encoding=enc,errors='replace',newline='') as f:
  reader=csv.reader(f,delimiter=delim)
  if hasheader:next(reader,None)
  for row in reader:
   if not row or not any(row):blank+=1;continue
   n+=1
   if len(row)<=idxdate:bad+=1;continue
   t=row[idxdate]+(' '+row[idxtime] if idxtime is not None and len(row)>idxtime else '')
   if first is None:first=t
   last=t
   if minv is None or t<minv:minv=t
   if maxv is None or t>maxv:maxv=t
   if prev is not None and t<prev:disorder+=1
   prev=t
 r={'path':meta['path'],'size':meta['size'],'sha256':digest,'encoding':enc,'header':cols if hasheader else None,
    'data_rows':n,'blank_rows':blank,'bad_time_rows':bad,'first':first,'last':last,'lexical_min':minv,'lexical_max':maxv,
    'time_order_reversals':disorder,'mtime':meta['mtime'],'source':'MT5 export-like headers; acquisition provenance not independently confirmed',
    'RL_root_input':p.parent==ROOT/'數據' and p.name.startswith('GOLD#_')}
 seen[digest]=r;results.append(r)
 if len(seen)%20==0:print('market unique',len(seen),'rows',sum(x['data_rows'] for x in seen.values()),'seconds',round(time.time()-start,1),flush=True)
(HERE/'market_inventory.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('market files',len(results),'unique',len(seen),'elapsed',round(time.time()-start,2),flush=True)
