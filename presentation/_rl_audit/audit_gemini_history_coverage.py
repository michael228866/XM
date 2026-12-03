from pathlib import Path
from collections import defaultdict
from decimal import Decimal
import json,csv,io,hashlib,zipfile,xml.etree.ElementTree as ET
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent
inv=json.loads((OUT/'inventory.json').read_text(encoding='utf-8'))['files']; sources=[];union={};conflicts=[]
current=list(csv.DictReader((ROOT/'數據'/'gemini_trade_history.csv').open(encoding='utf-8-sig',newline='')));ids={r['deal_id'] for r in current}
fields=['order_id','position_id','deal_time','symbol','magic','type','entry','volume','price','profit','commission','swap','fee']
def fingerprint(r):
 return tuple(str(Decimal(r[k]).normalize()) if k in ['type','entry','volume','price','profit','commission','swap','fee'] else r[k] for k in fields)
for m in inv:
 if m['vendor'] or m['generated'] or not m['path'].endswith('.csv') or m['size']>5000000:continue
 p=ROOT/m['path']
 with p.open('rb') as f:head=f.read(1000)
 if b'deal_id' not in head or b'profit' not in head:continue
 b=p.read_bytes();rows=list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))));selected=[r for r in rows if r.get('symbol')=='GOLD#' and str(r.get('magic'))=='20260514']
 if not selected:continue
 source={'path':m['path'],'sha256':hashlib.sha256(b).hexdigest(),'rows':len(rows),'gemini_rows':len(selected),'ids_not_in_current_csv':sum(r['deal_id'] not in ids for r in selected)};sources.append(source)
 for r in selected:
  if r['deal_id'] in union and fingerprint(union[r['deal_id']])!=fingerprint(r):conflicts.append({'deal_id':r['deal_id'],'source':m['path']})
  else:union[r['deal_id']]=r
extras=[r for i,r in union.items() if i not in ids]
excel=[];ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
for filename in ['Trading_Records.xlsx','V8_Trading_Records.xlsx']:
 with zipfile.ZipFile(ROOT/filename) as z:
  doc=ET.fromstring(z.read('xl/worksheets/sheet1.xml'));rows=[]
  for row in doc.findall('.//s:sheetData/s:row',ns):
   values=[]
   for c in row.findall('s:c',ns):
    value=c.find('s:is/s:t',ns) if c.get('t')=='inlineStr' else c.find('s:v',ns)
    values.append(value.text if value is not None else None)
   rows.append(values)
  head=rows[0];pi=head.index('Profit ($)');ai=head.index('Action');ts=rows[1:];money=[]
  for row in ts:
   try:v=Decimal(row[pi])
   except Exception:continue
   money.append({'time':row[0],'action':row[ai],'pnl':str(v)})
  excel.append({'path':filename,'headers':head,'numeric_profit_rows':len(money),'profit_sum':str(sum((Decimal(x['pnl']) for x in money),Decimal(0))),'values':money,'attribution':'Earlier trading workbook; not proven Gemini magic/model; never add to Gemini automatically.'})
result={'csv_sources':sources,'csv_union_unique_gemini_deals':len(union),'current_csv_deals':len(ids),'missing_current_csv_deals':len(extras),'additional_deal_net':str(sum((sum((Decimal(r[k]) for k in ['profit','commission','swap','fee']),Decimal(0)) for r in extras),Decimal(0))),'conflicts':conflicts,'earlier_workbooks':excel}
(OUT/'gemini_history_coverage_20261203.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
