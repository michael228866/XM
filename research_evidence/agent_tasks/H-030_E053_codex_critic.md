1. **asia_gaps：通過。** 起始缺口不再減 1；內部、尾端各自計算。selftest 包含三處各缺 16 分鐘的測試，實跑 `selftest OK`。
2. **零交易 stats：未完整修正。** 兩段 `halves_full` 已保留分母、每日 0 筆及 null 品質指標；但[整體零交易回傳值](D:/XM/數據_e022/exp_london_continuation_v1.py:168)仍缺 `weekdays` 與 null 品質指標，[最終 metrics](D:/XM/數據_e022/exp_london_continuation_v1.py:270)的 `max_dd` 仍填字串 `"0"`。
3. **紀錄：通過。** E-053 的 5 個 `code_files` 經 `sha256sum` 比對全部一致；D-058 已撤回 E-052，並記錄超過 3 輪及停止條件。ledger verify 實跑 `OK`。

未修改檔案、執行 run 或讀取受禁資料。

結論：revise；零交易時整體 stats 仍缺 weekdays 與 null 品質指標，最終 max_dd 仍為字串「0」
