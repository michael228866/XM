限定確認 `660ced9`：原兩項問題已修正，但發現一項直接相關的回歸錯誤。

1. **舊 Gemini 時間換算：修正成立。**  
   [辨識與 offset 推定](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:52) 已在[解析階段](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:182)扣除偏移，下游時間窗、日／週、session、data-quality 使用換算後時間；[deal_time_bounds](/D:/XM/數據_dailyloss/forward_test_report_v2.py:374)也共用此邏輯。
   
   記憶體反例驗證：舊、新兩筆交易皆落在 `12/06 22:27Z`，窗口計入 **2 筆**，共同歸入 `12/06`、`W49`、`UTC_16_24`。舊新重複觀測的 **24 種排列全部通過**，未重複扣除 offset。實際 runtime **744 列均有 capture_run_id**，重建為 **99 筆 complete**。

2. **異常重複 offset 整批崩潰：修正成立。**  
   [去重例外處理](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:127)已攔截錯誤。以 `"bad"`、`"NaN"` 各測 **6 種排列**，均標為 Unknown 並留下問題紀錄，沒有中止整批處理。

3. **回歸錯誤：舊 Gemini 手動平倉會被部分換算。**  
   [capture 路徑](/D:/XM/數據_dailyloss/gemini.py:484)會保留同 position 的手動平倉，即使其 `magic=0`；[既有測試](/D:/XM/數據_dailyloss/test_demo_trading_foundation_v1.py:231)也明確涵蓋此行為。但新增辨識僅接受 `magic=20260514`。
   
   記憶體重現：同一舊 capture，進場 magic 為 `20260514`、出場為 `0`，兩列皆無 offset。父版本為 complete；`660ced9` 僅換算進場，觸發 [mixed_server_clock_conversion](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:192)，使帳務變成 Unknown、退出完整交易統計；bounds 同時混入兩種時鐘。這是可重現的來源路徑；目前檢查的 744 列全部為 Gemini magic，未包含此案例。

測試：本 worktree 無 `.venv`，改用主倉庫虛擬環境執行指定三套測試，**89 項中 66 通過、23 errors**；全部 errors 均為唯讀沙箱無法建立暫存目錄。全程未修改檔案、連線 MT5 或部署。

結論：FAIL（原兩項已修正，但舊 capture 的手動平倉會因部分換算而退化為 Unknown）。
