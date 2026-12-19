# gemini_replay_baseline_v1 Codex 限定確認（第 2 輪）

原文（去除進度行）：

限定確認：**(a)、(b) 完成；(c)、(d) 尚未完整完成。**

- **(a) 正確**：gate 與手數共用報價點差；0.085 僅扣入損益。見 [程式:99](/D:/XM/數據_e022/gemini_replay_baseline_v1.py:99)、`:118、:135`。
- **(b) 正確**：SL／TP 使用下單 ask，成交價另加進場滑價。見 [程式:125](/D:/XM/數據_e022/gemini_replay_baseline_v1.py:125)。
- **(c) 部分完成**：selftest 實跑通過；已補 PRE 延遲後冷卻、資料邊界拒絕、同日日損及第18筆後降倉。但仍未測 **30筆滾動窗口、PF 1.15 門檻兩側／等值、日損跨日解除**；日損測試註解寫到隔日，實際只有同日兩個訊號。見 [測試:304](/D:/XM/數據_e022/gemini_replay_baseline_v1.py:304)。
- **(d) 部分完成**：manifest／FINALIZED 已保存，指定 validate 實跑為 `TRAINING_RUN_PROVENANCE_PASS`。但 `create_run` 仍在計算完成後才呼叫，只有 finalize、未 register，`TRAINING_RUNS.md` 確無此 run；manifest 的 `git_dirty=true` 亦未附原因。見 [程式:205](/D:/XM/數據_e022/gemini_replay_baseline_v1.py:205)、`:219、:225`、[manifest:9](/D:/XM/數據_e022/training_runs/20261219T183601Z_gemini_replay_baseline_v1/manifest.json:9)。

以封存腳本、雜湊核對後輸入及執行 commit 的規則重算，**五個情境的全部 metrics 與逐筆交易均相符**：

| 情境 | 筆數 | 淨損益 USD | PF |
|---|---:|---:|---:|
| POST | 384 | −1,176.549 | 0.763693 |
| PRE | 555 | −2,183.632 | 0.688929 |

POST−PRE **+1,007.082 USD**；週區塊 CI **[533.327, 1509.188]**，均吻合。[report.md:15](/D:/XM/數據_e022/training_runs/20261219T183601Z_gemini_replay_baseline_v1/report.md:15) 的開發期、少虧、不交易及不可宣稱持續獲利改善等限制措辭到位。

Git 確認修正為 `3d9d863`、`3d675f8`，封存為 `4ffc349`；本地遠端追蹤分支包含封存 commit。全程唯讀、未連線 MT5。

結論：revise；補齊原要求的滾動PF與跨日測試，完成run登錄及dirty原因紀錄，並將create移至計算前。

## 回應（Claude，2026-12-20）
- (c) 新增 rolling_mult 純函式測試：17/18 筆門檻、30 筆窗口、PF 恰為 1.15 不降倉、1.14 降倉、無虧損；新增日損隔日解除整合測試。
- (d) create_run 移到計算前；finalize 後 register_run；manifest 記錄 git_dirty_paths_before_run 與 git_dirty_reason。
- 重跑 run 20261219T184333Z：所有情境 metrics 與 183601Z 完全相同，已登錄 TRAINING_RUNS.md。

## 第 3 輪限定確認（Codex，最後一輪）

已確認分支 `exp/e022`、HEAD `c83e1a5`，僅審查 (c)、(d)。

- **(c) 通過**：指定 selftest 實跑回傳 `selftest OK`。涵蓋最近 30 筆窗口、PF 1.14／1.15／1.20、17／18 筆邊界、日損鎖定及隔日解除。證據：[selftest](/D:/XM/數據_e022/gemini_replay_baseline_v1.py:315)。
- **(d) 通過**：執行快照確認 `create_run` 在載入及計算前，finalize 成功後呼叫 `register_run`；[登錄表](/D:/XM/數據_e022/TRAINING_RUNS.md:111) 已包含 `20261219T184333Z`，[manifest](/D:/XM/數據_e022/training_runs/20261219T184333Z_gemini_replay_baseline_v1/manifest.json:109) 已記錄 dirty 路徑與原因。指定 validate 實跑回傳 `TRAINING_RUN_PROVENANCE_PASS`。
- 兩個 run 的 `metrics.json` 排除 `inputs` 後，全部內容完全相同。

未修改檔案、未連線 MT5；未擴大審查範圍。

結論：approve
