審查基準：最新 commit `e3a3c001625dde761c1ee38c98439e892ffc1341`。未納入未提交修改；全程唯讀、未連 MT5、未讀禁區、未委派。

**A（T-037）逐項判定**

| 項目 | 判定 | 核對結果 |
|---|---|---|
| 末筆結算 | PASS | `gemini_account` 結尾補入最後已平倉交易的 `bal_after`；selftest 通過，截止時仍未平倉的交易保持未結算。 |
| 凍結清單 | PASS | 實際取得 15 個檔案，全部存在且可雜湊；虛擬檔名已排除，重複呼叫清單一致。 |
| 保存生命週期 | **FAIL** | BAT 順序與來源複製已補，但 manifest 補錄及耐久保存仍未完成，詳下。 |
| 核准狀態與時間 | **FAIL** | 否決、核准晚於起點、缺少範圍均拒絕；但 `approved_utc=null` 或 `"NaT"` 仍通過。 |
| 出場比對 | PASS | 已比對出場時間、原因、價格及其他指定欄位；保存的 `validate_v3.json` 為 106／106、`gemini_same_trades=true`。本輪未重跑該歷史驗證。 |
| `live_daily_window` 與待人工 13 | PASS，附措辭限制 | naive 與 aware 的查詢差異，與「主機 UTC+8 換算」推論一致；最近 2～3 小時漏算也符合程式公式。「前一天 16:00」應以主機日期為準，不能一律解讀成伺服器日期的前一天。 |

A 尚有兩項阻擋「凍結並交使用者核准」：

1. **保存流程仍不能依目前提示完成合法封存。**  
   [BAT 第 35 行](/D:/XM/數據/run_parallel_shadow.bat:35) 提示直接 finalize，但 `run()` 只寫 `summary.json`，`evaluate()` 的來源雜湊也只寫入 `evaluation.json`，沒有補入 manifest 的資料來源、保留狀態等欄位；期間 run 的 report／metrics 仍是 create 的占位內容。依 [保存驗證器](/D:/XM/數據/training_run_history.py:480) 會被拒絕。登記 §11 亦仍承認原始 snapshot 沒有耐久保存。這是第 2 輪第 3 項尚未完成。

2. **無效核准時間可以放行。**  
   [check_gates 第 150 行](/D:/XM/數據/parallel_shadow_v1.py:150) 將 `null`／`"NaT"` 轉成 `NaT`；`start <= NaT` 為 False，因此通過。已用純記憶體核准檔重現。須明確拒絕缺失時間，再進行先後比較。

**B（T-038）逐項判定**

| 項目 | 判定 | 核對結果 |
|---|---|---|
| 結論措辭 | PASS | 已改為對定義與期間敏感、無法識別獨立訊號，並撤回確定成因的說法。 |
| 執行版本追溯 | **FAIL（部分完成）** | v0／v1 快照缺失已明確揭露；v2 主腳本 SHA-256 與 JSON 相符，也補了 seed、bootstrap 次數及資料雜湊，但仍缺實際依賴版本、完整參數及模型身分。 |

B 的追溯缺口仍屬原第 2 項，**阻擋以「追溯已完成」結案**：[provenance](/D:/XM/數據/liq_gross_edge_v1.py:95) 沒有記錄實際使用的 Barrier 模型雜湊、`FINAL_PARAMS`／有效設定，以及相關依賴程式的版本或雜湊；這些會透過 [sizing_risk_ablation_v1.load](/D:/XM/數據/sizing_risk_ablation_v1.py:377) 影響結果。補齊可確認的身分，無法確認者明列缺失即可，無須重跑研究。

本輪已執行兩支修改腳本的語法檢查、A 合成 selftest、凍結清單雜湊及核准邊界測試；未執行 BAT、正式 run 或歷史策略評估。

A 結論：FAIL（2 項）
結論：B FAIL（1 項）
