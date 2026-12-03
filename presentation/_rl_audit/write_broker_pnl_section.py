"""Publish complete redacted accounting from a saved snapshot, without connecting MT5."""
from pathlib import Path
from decimal import Decimal
from collections import defaultdict
from datetime import datetime,timezone,timedelta
import json,csv,io,re,hashlib,importlib.util
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent;p=OUT/'gemini_broker_pnl_20261203.json';r=json.loads(p.read_text(encoding='utf-8'));private=json.loads((ROOT/r['private_snapshot_path']).read_text(encoding='utf-8'));q=Decimal(10)**-r['currency_digits']
def money(v):return Decimal(str(v)).quantize(q)
def stamp(t):return datetime.fromtimestamp(t,timezone.utc).isoformat()
def redact(s):return re.sub(r'\d{6,}','[redacted]',str(s))
def table(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(str(v).replace('|','/').replace('\n',' ') for v in row)+' |' for row in rows])+'\n'
dealrows=[]
for d in sorted(private['deals'],key=lambda d:(d.get('time_msc',d['time']*1000),d['ticket'])):
 dealrows.append({'deal_id':str(d['ticket']),'order_id':str(d['order']),'position_id':str(d['position_id']),'time_utc':stamp(d['time']),'symbol':d['symbol'],'magic':str(d['magic']),'deal_type':d['type'],'entry':d['entry'],'volume':str(d['volume']),'price':str(d['price']),**{k:str(money(d.get(k,0))) for k in ['profit','commission','swap','fee']},'net_pnl':str(sum((money(d.get(k,0)) for k in ['profit','commission','swap','fee']),Decimal(0))),'comment':redact(d.get('comment',''))})
 dealrows[-1].update(time_epoch=d['time'],time_msc=d.get('time_msc'),reason=d.get('reason'),external_id=d.get('external_id',''))
spec=importlib.util.spec_from_file_location('readonly_ledger',ROOT/'數據'/'forward_trading_ledger_v1.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
running=Decimal(0)
for d in dealrows:
 running+=Decimal(d['net_pnl']);d['recorded_balance_after_event']=str(running)
ledgerrows=[{**d,'type':str(d['deal_type']),'entry':str(d['entry']),'deal_time':d['time_utc'],'account_login':'DemoAccount_A','account_server':'redacted','currency':r['currency']} for d in dealrows if d['deal_type'] in [0,1]]
ledger=mod.build_ledger(ledgerrows);bypos=defaultdict(list)
for d in ledgerrows:bypos[d['position_id']].append(d)
positions=[]
for t in ledger['trades']:
 ds=bypos[t['position_id']];ins=[d for d in ds if d['entry']=='0'];outs=[d for d in ds if d['entry'] in ['1','3']];magics={d['magic'] for d in ins};magic=next(iter(magics)) if len(magics)==1 else 'mixed'
 positions.append({'position_id':t['position_id'],'symbol':t['symbol'],'opening_magic':magic,'direction':'BUY' if ins and ins[0]['type']=='0' else 'SELL','entry_time_utc':t['accounting_entry_time'],'exit_time_utc':t['accounting_exit_time'],'entry_volume':str(t['entry_volume']),'exit_volume':str(t['exit_volume']),'entry_prices':';'.join(d['price'] for d in ins),'exit_prices':';'.join(d['price'] for d in outs),'deal_count':t['deal_count'],'deal_ids':';'.join(t['deal_ids']),'opening_comments':';'.join(sorted({d['comment'] for d in ins})),**{k:str(money(t[k])) for k in ['profit','commission','swap','fee']},'net_pnl':str(money(t['accounting_net_pnl'])),'accounting_state':t['accounting_state']})
positions.sort(key=lambda t:(t['entry_time_utc'],t['position_id']))
cashrows=[d for d in dealrows if d['deal_type'] not in [0,1]]
def writecsv(name,rows):
 stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);b=stream.getvalue().encode('utf-8-sig');(OUT/name).write_bytes(b);return {'file':name,'rows':len(rows),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
files=[writecsv('broker_all_deals_20261203.csv',dealrows),writecsv('broker_closed_positions_20261203.csv',positions),writecsv('broker_balance_adjustments_20261203.csv',cashrows)]
assert len(positions)==639 and len(dealrows)==1294 and len(cashrows)==16
assert sum((Decimal(t['net_pnl']) for t in positions),Decimal(0))==Decimal('-3489.33')
assert sum((Decimal(t['net_pnl']) for t in cashrows),Decimal(0))==Decimal('5256.66')
assert sum((Decimal(t['net_pnl']) for t in dealrows),Decimal(0))==Decimal('1767.33')
named=Decimal(r['trading_by_opening_position_magic']['20260510']['net_pnl'])+Decimal(r['gemini']['net_pnl']);assert named==Decimal('-444.53')
r['named_gemini_lineage']={'basis':'Opening comments explicitly Gemini AI V3.6/V4.1 (magic 20260510) plus current Gemini BarrierLive (20260514).','closed_positions':244,'net_pnl':str(named),'not_included':'Other magic/version names are separately disclosed; source/program identity is not inferred.'}
r['published_detail_files']=files
p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
at=datetime.fromisoformat(r['queried_at_utc']).astimezone(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
section=f'''## 16. 實際跑到現在賺／虧多少：全帳戶與 Gemini 分開（2026-12-03 核對）

**全帳戶實際交易累計淨虧損：USD 3,489.33。** 這是使用者另行授權後，唯讀查詢已在執行的 Demo MT5 所得；不是回測、不是只看 CSV，也不是用目前餘額猜盈虧。查詢時刻為台灣時間 **{at}**，沒有啟動新終端、下單、轉帳、修改策略或重啟 runner。

### 16.1 三種範圍：不能把較小範圍冒充全部，也不能相加

| 範圍 | 完整平倉 | 實際淨損益 USD | 歸屬依據 |
|---|---:|---:|---|
| **目前 Demo 帳戶全部已返回交易歷史** | **639** | **−3,489.33** | 全部 1,278 筆買賣 deal，依 position 完整核對 |
| 明確標記 Gemini AI 舊版＋現存 BarrierLive | 244 | **−444.53** | 進場註解 Gemini AI V3.6／V4.1 的 29 筆，加 magic=20260514 的 215 筆 |
| 只算現存 Gemini 程式的 magic=20260514 | 215 | **−172.91** | 現存 gemini.py L104 與實際進場 magic；包括該 position 的全部出場 |

這三者是包含關係。其他 Sniper／V8／V26／V31／早期規則與手動交易，全部如實列在下表；沒有完整舊程式 hash 的項目，不武斷說全屬於某一版 Gemini，更不能把全帳戶虧損寫成 PPO 的實盤結果。

**對前次初步回答的更正**：最初的 −172.91 只由本機 CSV 計算，範圍太窄，不能當作你整個研究帳戶的累計虧損。最初還只能核對其中 98 筆的 USD 身分；本次直接查到同帳戶的全部歷史後，430 筆 CSV deal 均與 broker 返回成交一致，沒有額外漏掉該 magic 的交易，也沒有金額差異，因此這 215 筆現在可標 USD。較大的虧損來自其他較早的版本／magic。

### 16.2 全帳戶損益與餘額核對

| 項目 | USD／筆數 |
|---|---:|
| 獲利交易淨額合計 | +9,012.85 |
| 虧損交易淨額合計 | −12,502.18 |
| **抵銷後交易淨損益** | **−3,489.33** |
| 完整平倉 | 639 筆 |
| 賺／賠／打平 | 288／350／1 筆 |
| 勝率 | 45.07% |
| Profit Factor | 0.721 |
| 首筆 Deposit | +1,000.00 |
| 15 筆 SetCustomBalance 淨調整 | +4,256.66 |
| 全部非交易餘額異動合計 | +5,256.66 |
| **查詢當下 balance／equity** | **1,767.33／1,767.33** |
| 當下未平倉／浮動損益 | 0 筆／0.00 |

帳務等式：**1,000.00 + 4,256.66 − 3,489.33 = 1,767.33**，按帳戶 USD 兩位小數核對差為 **0.00**。所以不能只拿目前 1,767.33 與第一次 1,000 相減，說策略賺了 767.33；中間有 15 次模擬餘額調整。SetCustomBalance 是 Demo 的帳務事件，不假稱為真實資金入金或策略收入。

虧損交易總額 12,502.18 是所有賠錢交易的累加；扣回獲利交易 9,012.85 之後，**淨虧損才是 3,489.33**。這兩種「虧損」也不能混用。

### 16.3 依原始進場 magic 歸屬完整 position

同一部位被人工平倉時，出場 magic 可能為 0。下表先用進場辨識部位，再計入該 position 的全部成交，避免只按每筆 deal 的 magic 過濾而漏算人工出場。所有 639 筆均已完整平倉。

'''
groups=r['trading_by_opening_position_magic']
section+=table(['進場 magic','進場註解（broker 原文）','完整平倉','淨損益 USD','首次進場 UTC','末次進場 UTC'],[[k,'／'.join(v['opening_comments']) or '空白',v['closed_positions'],f"{Decimal(v['net_pnl']):+.2f}",v['entry_first_utc'],v['entry_last_utc']] for k,v in groups.items()])
section+='''
上述註解是 broker 實際保存的標籤，不代替程式版本認證。例如 magic=20260512 的實際進場在 2026-05-07，**magic 看起來像日期，也不能拿來當執行日**。

注意不同表的數字定義：只按 deal magic=999888 分組是 −2,487.15；按原始進場 position 歸屬並納入其他 magic 出場，是 **218 筆、−2,496.75**。正式版本損益採後者。其餘版本亦同，不能把兩套分組再相加。

### 16.4 依 UTC 平倉月份

本次直接採 broker epoch 轉 UTC，可將原本未記時區的舊 CSV 交易以相同 deal ID 補做時間核對，不將本機現在時區倒填。月表左欄是全帳戶，右欄僅是現存 Gemini magic=20260514；右欄已包含在左欄。

'''
months=r['all_trading_monthly_utc'];gm=r['gemini_monthly_utc']
section+=table(['UTC 月份','全帳戶平倉','全帳戶淨損益 USD','現存 Gemini 平倉','現存 Gemini 淨損益 USD'],[[k,v['closed_positions'],f"{Decimal(v['net_pnl']):+.2f}",gm.get(k,{}).get('closed_positions',0),f"{Decimal(gm.get(k,{}).get('net_pnl','0')):+.2f}"] for k,v in months.items()])
section+='''
12 月只到本次查詢已返回的最後成交，不是整月結算；最新平倉為 **2026-12-03 04:14:29 UTC＝台灣時間 12:14:29**。

### 16.5 全部紀錄、來源、驗證與私人欄位

'''
for item in files:section+=f"- [{item['file']}](_rl_audit/{item['file']})：{item['rows']:,} 筆；SHA-256 `{item['sha256']}`。\n"
section+=f'''
- [broker 查詢與對帳彙總](_rl_audit/gemini_broker_pnl_20261203.json)：包含各月、各 magic、餘額等式、CSV 差異、查詢時間與原始快照 SHA。
- 文末**附錄 E**直接列出全部 639 筆完整 position，逐筆成交與帳務則在上述 1,294 筆 CSV。CSV 以 UTF-8 BOM 保存，方便 Excel 開啟。
- 全部買賣 deal 1,278 筆、非交易事件 16 筆，合計 1,294 筆；不存在未配對／未平倉 position。按 position、按唯一 deal、按月份、按進場 magic 的淨額互相核對一致。
- 查詢視窗為 2000-01-01 UTC 至本次查詢；broker 最早返回事件為 2025-12-29 17:37:04 UTC，最後成交為 2026-12-03 04:14:29 UTC。此結論只涵蓋目前這個 Demo 帳戶的返回歷史，其他帳戶與 broker 若已刪除的歷史不在認證範圍。
- 私人原始快照：`{r['private_snapshot_path']}`，SHA-256 `{r['private_snapshot_sha256']}`，保留本機，不上傳原始帳號／server／完整 account_info。
- 公開附件只保留交易識別、時間、商品、magic、註解、手數、價格、成本與損益；Deposit 註解內的帳號已遮蔽。交易 ID 用來對帳，不當作登入資訊。
- 程式 `gemini.py` 只補抓最近 14 天、CSV 僅按本身 magic 寫入，確實有一般性的歷史覆蓋風險；**本次 broker 對帳沒有發現這 215 筆範圍額外漏單**，不能把風險當作已發生的漏單事實。
- 既有 MT5 終端 process 集合查詢前後相同。只呼叫帳戶／歷史／持倉讀取；沒有下單、取消單、轉帳、變更參數、啟動新終端或重啟 runner。

### 16.6 第一人稱講稿：把實際代價寫出來

> 我不只展示回測，也把 Demo 帳戶從開始留下的完整成交重新對帳。到 2026 年 12 月 3 日，這個帳戶有 639 筆完整交易，獲利交易共賺 9,012.85 美元，虧損交易共賠 12,502.18 美元，最後淨虧 3,489.33 美元。若縮到有明確 Gemini AI 舊版標籤及後來 BarrierLive 的部分，是 244 筆、淨虧 444.53 美元；只看現存 magic，則是 215 筆、淨虧 172.91 美元。這些範圍必須分開，不能用較小範圍掩蓋整個研究帳戶的虧損。我也曾調整 Demo 餘額，因此目前帳戶餘額不能當成交易收益。這些實際成本，是研究歷程的一部分；漂亮的回測還沒有變成穩定獲利。
'''
cash_table='### 16.2a 全部 16 筆非交易餘額異動\n\n調整後記錄餘額依完整成交／帳務事件順序重建，包含前一筆調整後已發生的交易損益；不是把每次調整都當作實際入金。\n\n'+table(['事件 ID','UTC 時間','原始註解（遮蔽帳號）','異動 USD','事件後記錄餘額 USD'],[[d['deal_id'],d['time_utc'],d['comment'],d['net_pnl'],d['recorded_balance_after_event']] for d in cashrows])+'\n'
section=section.replace('### 16.3 ',cash_table+'### 16.3 ',1)
section=section.replace('- 全部買賣 deal 1,278 筆、非交易事件 16 筆','- CSV 欄位 `deal_type`：0=BUY、1=SELL、2=BALANCE；交易的 `entry`：0=進場、1=出場、3=對沖平倉。非交易事件的 entry 不作進出場解讀。`recorded_balance_after_event` 按完整事件現金流重建，最後為 1,767.33，沒有浮動損益。\n- 全部買賣 deal 1,278 筆、非交易事件 16 筆',1)
(OUT/'gemini_pnl_section_20261203.md').write_text(section,encoding='utf-8')
appendix='''## 附錄 E. 全部 639 筆實際完整交易（UTC）

以下直接來自本次已保存 broker 快照，依進場時間排序；BUY／SELL 是進場方向。每筆淨損益包含該 position 的 profit＋commission＋swap＋fee；人工出場仍歸回原始進場 magic。交易 ID、完整價格、每個 deal 的費用與時間可在前述 CSV 追查。這是 Demo 實際成交紀錄，不是回測。

'''
appendix+=table(['序號','Position ID','商品','進場 magic','方向','進場 UTC','平倉 UTC','手數','淨損益 USD','原始進場註解'],[[i,t['position_id'],t['symbol'],t['opening_magic'],t['direction'],t['entry_time_utc'],t['exit_time_utc'],t['entry_volume'],t['net_pnl'],t['opening_comments']] for i,t in enumerate(positions,1)])
appendix+='\n**全部 639 筆淨損益合計：−3,489.33 USD。**\n'
(OUT/'broker_all_positions_appendix_20261203.md').write_text(appendix,encoding='utf-8')
print('Published',len(dealrows),'events,',len(positions),'positions,',len(cashrows),'adjustments; totals reconciled.')
