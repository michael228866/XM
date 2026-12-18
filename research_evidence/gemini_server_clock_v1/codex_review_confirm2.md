限定確認 `b8d239c`，指定範圍未發現阻擋問題。

- **a. 舊 magic 0 平倉修正成立。** [forward_trading_ledger_v1.py:52](D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:52) 依帳戶、伺服器及 position 辨識舊 Gemini 部位；同部位且有 capture 的手動平倉一起轉換。[解析階段:194](D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:194)與 [deal_time_bounds:370](D:/XM/數據_dailyloss/forward_test_report_v2.py:370)均傳入該集合。記憶體驗證舊新重複觀測 **24 種排列全部通過**，帳務及 bounds 正確、offset 未重複扣除；不同 position／帳戶／伺服器及無 capture 的 magic 0 均未轉換，明示 offset `0`／`7200` 正確優先使用。
- **b. 查詢窗正確。** [codex.py:476](D:/XM/數據_dailyloss/codex.py:476)採 Europe/Athens 伺服器當日 `00:00` 至伺服器 now＋5 分鐘；冬夏跨日及四個 DST 切換案例通過。[compare_runners_v1.py:63](D:/XM/數據_dailyloss/compare_runners_v1.py:63)分別按起點與現在的 offset 轉換，deal／order 共用相同時間窗；假 MT5 驗證通過。

本 worktree 無 `.venv`，改用主倉庫虛擬環境執行指定三套測試：**90 項，67 通過、23 errors**，全部 errors 均為唯讀沙箱無法建立暫存目錄。Claude 回報的 **117 tests OK** 未由本次完整重現。全程未修改檔案、未連線 MT5。

結論：PASS（指定修正成立，時間窗未發現明顯錯誤；完整測試仍受暫存目錄限制）。
