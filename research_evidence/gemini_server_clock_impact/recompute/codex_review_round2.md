# Codex 審查 T-042 第 2 輪（commit ba39b80）

以 `ba39b80` 完成第 2 輪限定確認。六項修正均成立，新數字可重現。

- **決策時間**：313 列全部與日誌 `event_time` 一致；281 列為 UTC、32 列減去台北時差。換算後與 bar 相差 1 分鐘者 273 列、2 分鐘者 40 列。三個反例均已修正：
  
  | position | 修正後 UTC | CSV 行 |
  |---|---|---|
  | 1058369121 | 2026-10-16 01:21 | 114 |
  | 1063108912 | 2026-10-21 15:42 | 122 |
  | 952841133 | 2026-07-24 00:37 | 91 |

  見 [decision_utc()](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/recompute_live_controls_v1.py:53)、[逐筆輸出](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/live_controls_decisions.csv:91)。

- **S4 門檻**：已使用 `balance_after`。E_ALIGN 修正日界的 **2020-11-10 確實觸發**：累積損益 −38.126007，平倉後門檻 −37.999886；舊的平倉前門檻 −38.553239 則不觸發。91 個帳本輸出全部重現，中位占比 **0.57%**、最大 **7.97%**。見 [判定程式](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/recompute_s4_day_boundary_v1.py:27)。

- **措辭修正**：第 10 項已限定為固定舊路徑的日期差異診斷，並列出未涵蓋的路徑影響；T-009 已區分兩個重播版本；8 次冷卻已正確拆為 **1 次虧損後 74.1 分鐘、7 次獲利後**；07-14 已改為首次觀察到 guard 記錄。見 [RESULTS.md](/D:/XM/數據/research_evidence/gemini_server_clock_impact/recompute/RESULTS.md:18)。

- **數字驗證**：唯讀查詢 MT5、在記憶體攔截輸出寫入後重算，313 列 CSV 與 JSON 全部一致：冷卻 **38 筆、−205.79、17 勝 21 負、中位 0.875 分鐘（四捨五入 0.9）**；RG **22 筆、−85.32，倍率方向 17／5**；日損鎖定 **20／21**，應擋進場 **19 筆、+22.42**。

僅一處不影響判定的註解殘留：`guard_days()` 第 23 行仍寫「balance before」，實作與報告均已正確使用平倉後餘額。全程未寫檔。

結論：PASS
