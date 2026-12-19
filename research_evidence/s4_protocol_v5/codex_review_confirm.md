限定確認 `9c2d35f`，已執行指定 `git show` 與 `git diff 6e94e53 9c2d35f`；兩項修正均通過。

- **跨保護下限的出場已阻擋**：[parallel_shadow_v1.py:400](/D:/XM/數據/parallel_shadow_v1.py:400)–409 將後續 M1 行情納入 guard，並依 `end` 截斷。記憶體重現原反例：舊版訊號 `12/20 23:59` 產生 `12/21 00:28` 的 SL、`pnl=-49.8101896552`；新版在呼叫 `simulate_exit` 前即拒絕。
- **`gated=False` 無法略過正式檢查**：[parallel_shadow_v1.py:651](/D:/XM/數據/parallel_shadow_v1.py:651)–672 強制受保護期間走完整檢查。模擬時間已過合法截止後，未完成產物、錯誤來源、雜湊不符、既有 `EVALUATED` 均遭拒絕；合法產物通過檢查並建立記憶體標記後，第二次評估遭拒絕。
- **未發現本次修正引入明顯回歸**：開發期間交易仍可計算；`end` 恰為保護下限時允許計算，截斷後未出場部位為 `open／pnl=NaN`；超過下限一分鐘即拒絕。開發期間的 `evaluate(gated=False)` 仍可進入計算。

原始 selftest 因沙箱無法建立暫存目錄而失敗；從指定 commit 載入、以記憶體替代檔案操作的完整 selftest 輸出 `selftest OK`，其中重試 Git 檢查模擬為未追蹤。未改檔、未讀取受保護資料、未連線 MT5，未擴大審查範圍。

結論：PASS；兩項原 FAIL 均已修正，限定驗證未發現新的明顯錯誤。
