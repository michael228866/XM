# Codex 審查 T-042 第 1 輪（commit 574416a）

審查對象為 **commit `574416a`**；實盤邏輯對照 `3c064f9:gemini.py`。全程唯讀、未連線 MT5。發現 5 項必須修正。

1. **決策時間推算錯誤，會改變冷卻與 RG 的重算數字。**

   [recompute_live_controls_v1.py:73](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/recompute_live_controls_v1.py:73) 一律採 `bar_time + 1 分鐘`，但部分舊版紀錄實際相差 **2 分鐘**。封存訊號的 `event_time` 與成交時間可互相核對：

   | position_id | 模型決策 UTC | 訊號／成交 UTC | 被漏掉的狀態 |
   |---|---|---|---|
   | 1058369121 | 10-16 01:20 | 10-16 01:21 | 前單於 01:20:26 虧損平倉；冷卻應成立，PF 約 0.999，RG 應為 0.5 |
   | 1063108912 | 10-21 15:41 | 10-21 15:42 | 前單於 15:41:21 虧損平倉；冷卻應成立，PF 約 1.145，RG 應為 0.5 |

   證據：`live_controls_decisions.csv:114,122`、`v2_corrected/trades.csv:114–115,122–123`；封存 `v2/inputs/signals_000.csv:75034,78816`。該訊號輸入 SHA-256 已與封存 manifest 核對相符。

   另外，position `952841133` 在真正的 07-24 00:37 決策時，PF 約 **1.232**，RG 應為 **1.0**，目前卻算成 0.5（`live_controls_decisions.csv:91`）。因此 **36 筆／19 筆只是現有 CSV 的正確彙總，不能當作正確重算結果**。須依可驗證的 `event_time` 或分版本時序重算第 6～8 項。

2. **S4 的 5% 門檻使用錯誤餘額，確實會改變鎖定日集合。**

   [recompute_s4_day_boundary_v1.py:27](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/recompute_s4_day_boundary_v1.py:27) 使用 `balance_before`；原模擬以已更新的 `state["balance"]` 判斷（封存 `gemini_execution_semantics_v1/training_script.py:720–727,865`）。

   具體反例：`gold_s4_secondary_improvement_v2/ledgers/E_ALIGN.json:17696–17718`，2020-11-09 20:01 伺服器時間平倉後：

   - 修正台灣日累積損益：**−38.126007**
   - 平倉前餘額：771.064784，門檻 **−38.553239**，目前判為未達標。
   - 平倉後餘額：759.997710，門檻 **−37.999886**，實際已達標。

   這會漏掉修正後的 **2020-11-10 鎖定日**。我在其他帳本也找到鎖定日集合差異，須重算第 10 項輸出。

3. **第 10 項不能稱為「影響上限」，也不能據此判斷結論反轉機率低。**

   [RESULTS.md:21、28](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/RESULTS.md:21) 的 **0.53%／7.97%**，只是固定舊交易路徑上，落在「鎖定日期集合對稱差」的交易比例。

   即使兩邊在同一天都觸發鎖定，**觸發時刻仍可能不同**；原先被擋掉的交易也不存在於帳本。首次交易差異還可能改變後續餘額、RG 與持倉占用。這個比例因此沒有涵蓋全部影響的保證。

   應改稱「固定舊路徑的日期差異診斷」，刪除「有界／影響上限／推翻結論可能性低」。保留「未完整重算，重用排名前須修正並重跑」。

4. **錯稱 T-009 重播具有 15 分鐘冷卻。**

   [RESULTS.md:18](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/RESULTS.md:18) 寫「重播（T-009 等）用的是正確的 15 分鐘冷卻」。

   但 `574416a:replay_gemini_v1_config.py:42` 明寫 **no loss cooldown**，其進場流程 `:66–86` 也沒有冷卻判斷。具有冷卻的是另一條 `shadow_replay_v1.py:152–153` 流程。須區分重播版本，不能把 T-009 納入此說法。

5. **「8 次冷卻阻擋的中位數 74 分鐘」實際只計入 1 筆。**

   `live_controls_decisions.csv:207,217–223` 中，8 次阻擋只有 **1 筆** `true_msl=74.1167`，其他 **7 筆為空值**，因為當時最後一筆已平倉交易是獲利。

   [recompute_live_controls_v1.py:127](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/recompute_live_controls_v1.py:127) 的 `median()` 自動排除空值。應改寫為：「1 次最後平倉為虧損、已過 74.1 分鐘；另 7 次最後平倉為獲利；8 次皆不符合正確冷卻條件。」

其餘核對結果：

- **第 1～3 項核心數字成立**：同一批 89 筆交易；Athens 換算正確，`ambiguous=True` 選夏令偏移、對應較早 UTC。時段為 **33／20／36**；13 天日彙總改變，零成交日 **118→117**；月別有 3 筆從七月移到六月。88 筆訊號配對為 **87 筆差 0 秒、1 筆差 −1 秒**。
- **第 4～5 項查詢終點符合原 manifest**，補足十一月的 2 小時尾段；原終點輸出與封存 execution metrics 相符。E-015 新增成交全部落在 11-17，而原程式排除該不完整日，因此不會新增 `demo_deal_minutes` 樣本。新增 6 筆的成交事實本次僅核對保存輸出，未向 MT5 驗證。
- CSV 可重算出 **36 筆 −185.36、RG 差異 19 筆 −75.21、日損漏擋 19 筆 +22.42、20/21 次鎖定仍成立**；但第 1 點已證明其決策時間輸入需修正。
- **07-14 是首次觀察到 guard 記錄的日期**，尚不能據此證明就是部署／啟用日，措辭應限縮。
- 第 9 項的彙總輸出記載最長 **76.7 分鐘**；本次未取得其 MT5 原始輸入，無法獨立重建全部 216 筆持倉時間。

結論：FAIL；必須修正：決策時序與第 6～8 項重算、S4 餘額門檻、影響上限及反轉機率措辭、T-009 冷卻描述、74 分鐘中位數的樣本分母。
