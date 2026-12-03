"""Render verified saved-deal totals into the presentation evidence document."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime,timedelta,timezone
import json
OUT=Path(__file__).parent
if (OUT/'gemini_broker_pnl_20261203.json').exists():raise SystemExit('Superseded by authorized broker accounting; use write_broker_pnl_section.py.')
r=json.loads((OUT/'gemini_recorded_pnl_20261203.json').read_text(encoding='utf-8'));s=r['summary'];x=r['runtime_crosscheck']
assert sum(v['closed_positions'] for v in r['monthly_by_recorded_exit_month'].values())==s['closed_positions']
assert sum((Decimal(v['net_pnl']) for v in r['monthly_by_recorded_exit_month'].values()),Decimal(0))==Decimal(s['net_pnl'])
assert x['currencies']==['USD'] and x['runtime_known_identity_scopes']==1 and x['mismatch_count']==0
assert Decimal(x['covered_closed_metrics']['net_pnl'])+Decimal(x['uncovered_closed_metrics']['net_pnl'])==Decimal(s['net_pnl'])
assert (s['closed_positions'],s['net_pnl'])==(215,'-172.91')
assert (x['covered_closed_metrics']['closed_positions'],x['covered_closed_metrics']['net_pnl'])==(98,'-237.11')
read_time=datetime.fromisoformat(r['generated_at_utc']).astimezone(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
section=f'''## 16. Gemini 跑到現在，實際留下多少盈虧？（2026-12-03 更新）

**直接結論：截至最新保存的平倉紀錄，Gemini 的檔案記錄累計淨虧損 172.91；215 筆完整平倉中，123 筆賺錢、92 筆虧錢，勝率 57.21%，Profit Factor 約 0.914。這不是回測數字。** 全期 CSV 沒有帳戶／幣別欄，因此 172.91 的嚴格單位是「檔案記錄貨幣單位」，不能直接當作全部已認證的 USD 損益。

**能與 USD 執行捕捉紀錄逐筆核對的子集合：98 筆完整平倉，淨虧損 USD 237.11。** 其餘 117 筆合計為 +64.20（舊 CSV 記錄單位，幣別／帳戶無法由該檔單獨認證）。98 筆是全期 215 筆的子集合，**不能再把 −237.11 加到 −172.91**。若後續以 broker statement 確認全期均為同一 USD 帳戶，才可把全期的 −172.91 標為美元；目前不補造這個前提。

### 16.1 截止時間與計算範圍

- 本次讀取時間：`{r['generated_at_utc']}`，即台灣時間 `{read_time}`；這是讀取保存檔案的時間。
- 最新保存平倉：`2026-12-03 04:14:29 UTC`，即 **2026-12-03 12:14:29 台灣時間**。不是聲稱 18:09 的 MT5 即時帳戶狀態。
- 最早保存進場時間：`2026-05-15 11:26:00`，該段未記時區，不強行改成 UTC／台灣時間。
- 僅選 `GOLD#`、`magic=20260514` 的 Gemini 歷史成交；430 筆 deal，依 position_id 對成 215 筆完整平倉。deal 數不是完整來回交易數。
- 用 broker 已記錄的 `profit + commission + swap + fee` 加總，不再次扣點差。不把入金、SetCustomBalance、H1 runner 或其他 magic 的交易混進策略盈虧。
- 這是同一 magic 底下**歷史多版 Gemini 策略的合計**，不是現行模型自建立以來的獨立績效，更不是 PPO 模型的實際盈虧。

### 16.2 盈虧總表

| 項目 | 全期保存檔案結果 |
|---|---:|
| 完整平倉 | 215 筆 |
| 獲利／虧損／打平 | 123／92／0 筆 |
| 獲利交易淨額合計 | +1,833.77 |
| 虧損交易淨額合計 | −2,006.68 |
| **累計淨損益** | **−172.91（淨虧損）** |
| 勝率 | 57.21% |
| Profit Factor | 0.914 |
| 檔案所記 commission／swap／fee | 均為 0；不能由此保證沒有漏記外部費用 |
| 可完整核對帳戶／幣別的 USD 子集合 | 98 筆；**−237.11 USD** |

這個結果應明確寫入技術分享：**目前有超過一半交易獲利，但累計仍虧損，不能用勝率或早期漂亮回測代替真實記錄損益。** 不用帳戶餘額變化反推策略收益，因為期間可能有入金、帳戶調整或其他交易。

### 16.3 依檔案平倉月份分組

月份取各筆紀錄自己的 exit_time。37 筆使用未記時區舊時鐘，178 筆記 UTC；以下不是全部先轉台灣時區的統一月份，也不據此計算全期連續回撤／年化報酬。

| 記錄月份 | 完整平倉筆數 | 該月淨損益（檔案單位） |
|---|---:|---:|
'''
for month,v in r['monthly_by_recorded_exit_month'].items():section+=f"| {month} | {v['closed_positions']} | {Decimal(v['net_pnl']):+.2f} |\n"
section+='''| **合計** | **215** | **−172.91** |

12 月僅計入 12/3 最新已保存平倉，並非整月結果。

### 16.4 證據與檢查

1. 原始檔案：`D:\\XM\\數據\\gemini_trade_history.csv`，標題在第 1 列，資料第 2–431 列；最後一筆平倉在第 431 列。本次保存檔大小 63,030 bytes，讀取期間大小與修改時間未變。
'''
section+=f"2. 原始 CSV SHA-256：`{r['source_sha256']}`。CSV／runtime 原檔繼續留在本機，不將 runtime 原始紀錄匯入 Git。\n"
section+='''3. 使用既有純帳務工具 `forward_trading_ledger_v1.py` L45–L269 依 ID、方向、volume 配對；沒有匯入 Gemini、MT5、模型或策略模擬。規則見 `FORWARD_TEST_LEDGER_VERIFICATION_V2.md` 的「兩層證據」。
4. 430 筆 deal 無重複 ID／衝突；215 個 position 的 accounting_state 均為 complete。嚴格 state 仍全部為 Unknown，因舊 CSV 缺帳戶／幣別／部分時區／版本資訊，不能把「檔案內可對帳」提升成 broker statement 完整認證。
5. 另唯讀核對 `runtime_logs/demo_foundation_v1/*/deals.jsonl`：196 筆 CSV deal 的 position、volume、price、profit、commission、swap、fee 與已保存捕捉資料一致，覆蓋 98 筆完整平倉，觀察到單一 USD 帳戶 scope。範圍為 2026-10-19 04:13 UTC 起、至 12/3 最新平倉；這不補認證更早 117 筆，也不替舊交易指定當時模型版本。
6. 對 CSV 的 Gemini position 搜尋其他 magic 的 runtime 出場，未發現需要額外加入的已捕捉平倉；但不能保證未被捕捉或 broker 未匯出的成交不存在。
7. 獨立以 Decimal 加總每個唯一 deal 的四個金額欄，與完整 position 淨額相同，對帳差為 0；每月合計、已核對／未核對子集合合計也均等於 −172.91。

詳細可編輯數值、各月統計、兩種時鐘分組與 runtime 來源 SHA，見 [Gemini 盈虧證據 JSON](_rl_audit/gemini_recorded_pnl_20261203.json)。計算程式見 [唯讀帳務統計程式](_rl_audit/summarize_gemini_recorded_pnl.py)。沒有保存在這些 JSON 裡的帳號與私人原始 runtime 內容不對外複製。

### 16.5 還不能說什麼

- 本次沒有連線 MT5，不能報「現在帳戶餘額／浮動損益」。檔內未見未結清 position，也不代表目前 broker 一定沒有持倉。
- 沒有用初始入金作分母，故不補算收益率、年化、或含浮盈虧的 equity drawdown。
- 2025 起始到首筆保存成交之前，以及可能漏匯出的成交，不在已確認統計內。這是保存紀錄結果，不冒稱自第一天起的 broker 全歷史。
- 98 筆的 USD 身分來自實際捕捉紀錄；不是將今天的幣別設定套到所有舊交易。

### 16.6 可放進講稿的第一人稱文字

> 我也把目前保存的 Gemini 成交重新對帳。到 2026 年 12 月 3 日最新平倉，檔案裡有 215 筆完整交易，123 筆賺、92 筆賠，累計仍虧 172.91 個記錄貨幣單位。舊 CSV 沒有保留全期幣別，所以我另外核對有 USD 執行紀錄的 98 筆，這部分是虧 237.11 美元，已包含在前面的總數裡。這提醒我，勝率過半與漂亮回測，都還不能當作穩定獲利。下一步仍要把帳務、成本、版本與真正的新樣本分清楚。
'''
(OUT/'gemini_pnl_section_20261203.md').write_text(section,encoding='utf-8')
print('section written',len(section),'characters')
