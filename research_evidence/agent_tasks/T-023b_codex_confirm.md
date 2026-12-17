1. **真實呼叫路徑：PASS。** 測試呼叫正式 `fetch_bars`，再經正式 `load_frames` 到假 MT5 的 `copy_rates_from`，記錄實際收到的終點並與 `fetch_end_utc` 比對。[測試:165–181](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:165)、[fetch_bars:467](/D:/XM/數據_trainfix/gold_long_train_v2.py:467)、[實際請求:86](/D:/XM/數據_trainfix/shadow_replay_v1.py:86)。

2. **非恆真：PASS。** 本次獨立執行新增測試通過；在記憶體中分別將紀錄改回 `str(end)`、請求緩衝改成 1 天，均觸發斷言失敗；恢復後通過。[斷言:179–181](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:179)。

3. **commit 範圍：PASS。** f7f2b1b 僅新增上述 22 行測試及更新提案一段說明，未修改正式程式；未發現本次變更新增的問題。[提案:76](/D:/XM/數據_trainfix/RETRAIN_PROPOSAL_GOLD_LONG_V2.md:76)。

已確認分支與 HEAD 正確、工作目錄乾淨。全程唯讀，未讀取禁止資料；14 項完整測試為 Claude 回報，本次僅重跑指定測試與兩種突變驗證。

確認結論：PASS（可供人工審核與合併）
