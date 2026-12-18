修正方向成立，但尚不建議部署。本輪確認 **4 項需修正問題**；正式檔、程序與交易均未變動。

1. **時間語義：本機證據支持，position.time 尚缺直接驗證。**

   唯讀連線 D:\XM2，測得 tick 比真實 UTC 快約 **7199 秒**。針對 12-04 成交：

   | 查詢終點 | 查得成交 |
   |---|---:|
   | aware UTC 03:30 | 2 筆 |
   | aware UTC 01:30 | 0 筆 |
   | naive 03:30 | 0 筆 |
   | naive 11:30 | 2 筆 |
   | aware UTC+8 11:30 | 2 筆 |

   [正式訊號紀錄](/D:/XM/數據/gemini_signal_log.csv:116888) 的下單事件是 `01:17Z`；[成交紀錄](/D:/XM/數據/gemini_trade_history.csv:432) 是 `03:17+00:00`，記錄時間為 `03:17:14Z`，支持成交同步延遲兩小時的主張。當下沒有持倉，因此未直接驗證 `position.time`。

   此結論應限定於本次 XM 環境；[MT5 官方文件](https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesrange_py) 將 tick/bar 描述為 UTC，不能把本機觀察概括成所有 MT5 的保證。

2. **每日窗口正常；問題①：跨夏令切換的經過時間仍算錯。**

   [server_day_window](/D:/XM/數據_dailyloss/gemini.py:313) 正確建立伺服器日午夜至現在加五分鐘；冬夏午夜與最近成交測試通過。三組唯讀重測也重現 JSON 數字：每日 PnL 分別為舊／新 **0／13.68、0／0、12.48／11.61**。

   但 [持倉計時](/D:/XM/數據_dailyloss/gemini.py:1023) 與[冷卻計時](/D:/XM/數據_dailyloss/gemini.py:609) 直接相減伺服器牆鐘，跨切換會差一小時。合成反例：

   - 春季 `2027-03-28 00:50Z → 01:30Z`：實際 **40 分鐘**，算成 **100 分鐘**，誤觸發 90 分鐘平倉。
   - 秋季 `2026-10-25 00:20Z → 02:00Z`：實際 **100 分鐘**，算成 **40 分鐘**，未觸發平倉。

   應保留伺服器時間供查詢，但以還原的真實 UTC 計算期間，補上跨切換測試。這是合成反例，未證明實盤曾受影響。

   秋季紀錄支持切換日期附近由 +3 改為 +2：[10-23 最後紀錄](/D:/XM/數據/gemini_signal_log.csv:80938) 與[10-25 開市紀錄](/D:/XM/數據/gemini_signal_log.csv:80939) 一致；無法由週末缺口確認精確切換時刻。訊號紀錄沒有三月資料，春季規則仍缺券商實證。

3. **同步與一般冷卻正確；問題②：帳本仍混用時間語義。**

   [sync_trade_history](/D:/XM/數據_dailyloss/gemini.py:460) 的新查詢終點能包含近期成交；live 呼叫冷卻函式也已改用同一時間域。

   但 [runtime 設定](/D:/XM/數據_dailyloss/gemini.py:48) 仍記錄 `daily_boundary="host_local_midnight_legacy"`；新增的 `ZoneInfo`、`timedelta` 又被設定型別篩選排除，未保存時區與緩衝設定。

   此外，[deals 輸出](/D:/XM/數據_dailyloss/gemini.py:480) 保留伺服器時間卻標 `+00:00`，[帳本統計](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:271) 將它當真實 UTC。合成完整交易真實於 `01:27Z` 出場，卻在 UTC `[01:00,02:00)` 統計為 **0 筆**、`[03:00,04:00)` 統計為 **1 筆**。

   應更正 manifest，明確保存時間域，讓 UTC 統計能正確轉換；不能只靠維持舊 CSV 寫法解決。

4. **fail-closed：會持續重試，但目前不會直接阻擋平倉。**

   [live 迴圈](/D:/XM/數據_dailyloss/gemini.py:1073) 先執行 `manage_open_positions()`，才同步歷史。檢查失敗後，[例外處理](/D:/XM/數據_dailyloss/gemini.py:1374) 等五秒重試；同步時間不更新，因此約每分鐘重試 **12 次**，並持續寫入錯誤事件。

   這會阻止後續進場，但每輪仍先嘗試管理持倉。其保障僅限「tick 超前超過五分鐘」；tick 缺失、過舊或券商時鐘落後不會拒絕，與程式註解一致。

5. **測試有攔截舊行為，但本輪不能確認完整通過。**

   已執行指定指令：

   ```text
   D:\XM\數據\.venv\Scripts\python.exe -B -m unittest test_gemini_server_clock_v1 test_demo_trading_foundation_v1
   ```

   結果：**66 項，22 errors**，均因唯讀沙箱無法建立暫存目錄；其餘 44 項未報失敗。另單獨執行新套件不需暫存的 **7 項，全部通過**。

   將基準 `392ab7a` 原始碼載入記憶體並固定時鐘後，近期損益、進場計數、91 分鐘逾時三項均能使舊版失敗。現有測試未涵蓋上述跨切換期間、UTC 帳本窗口與 live 重試流程。5% 測試驗證了比較式，未完整走過 live 的浮動損益加總路徑。

6. **patch 最小且可套用；問題③：部署步驟目前無法照做。**

   patch 與提交中 `gemini.py` 差異的 stable patch-id 相同；對正式目錄執行 `git apply --check` 成功，正式檔唯一未提交差異仍是 `RISK_PER_TRADE=0.005`。

   但 [DEPLOY.md](/D:/XM/數據_dailyloss/research_evidence/gemini_server_clock_v1/DEPLOY.md:50) 使用正式目錄內的相對 patch 路徑，該檔目前不存在；新測試也不存在於正式目錄。patch 本身只包含 `gemini.py`，所以套用後仍無法執行文件指定的新測試。

   應補上檔案交付／絕對路徑、停止前的套用檢查與測試、正式工作檔備份，以及回復後的驗證與重啟步驟。

7. **其他程式：問題④，codex 紙上交易影響描述錯誤。**

   [codex.py](/D:/XM/數據_dailyloss/codex.py:472) 的每日查詢確有相同時間錯誤，但 [paper 分支](/D:/XM/數據_dailyloss/codex.py:867) 直接開紙上部位；每日虧損查詢只在後面的 live 分支執行。因此 [DEPLOY.md:58](/D:/XM/數據_dailyloss/research_evidence/gemini_server_clock_v1/DEPLOY.md:58) 所稱「紙上交易每日虧損有相同問題」不成立，應改成潛在 live 風控缺陷。

   `compare_runners_v1.py` 漏近期成交的判斷正確，且 orders 查詢也使用相同錯誤終點。`h1_runner_v1.py:89` 在固定偏移期間兩個伺服器時間相減合理，但跨夏令切換同樣不能保證實際經過時間正確。

未讀取受保護資料；未修改檔案、呼叫實際下單函式或停止／重啟程序。完整測試與春季券商切換規則仍待驗證。

結論：FAIL（4 項）
