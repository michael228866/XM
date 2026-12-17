# 自主研發紀錄 2026-12-17

接續用：先讀本檔，再讀 `RESEARCH_MEMORY.md` 第 1 節（O-022、O-023 是本輪新增）。本輪沒有訓練模型、沒有下單、沒有改 `gemini.py`、沒有 push。

## 基準線（開始時）

- gemini（M1 做多，門檻 0.65）前推約 0R：9/1–12/12 實際 123 筆 −0.048R、PF 0.90；重播 237 筆 +0.039R。與 O-003 一致。
- 2026-12-15 起 `RISK_PER_TRADE = 0.005`（未 commit；runner 12-15 12:14 已用此設定啟動）。依現行手數規則，9/1 後的進場約 2/3 會因最小手數 0.01 被跳過。12-15 至 12-17 還沒有任何有效訊號，所以尚無實際影響可看。
- v1 設定重播（commit 43c85ff，`forward_reports/20261216_225554_*`）：8/25 後 +0.007R，退回 v1 沒有根據。

## 發現 1：兩個 runner 都不會在 MT5 斷線後重連（O-022）

- H1 runner：2026-11-14 08:22 UTC 起 5,982 列 `IPC send failed`，11-15 17:36 程序結束後沒有再啟動。**H1 C 實盤前推從 11-14 起沒有資料。**
- gemini：`runtime_logs/demo_foundation_v1/*/events.jsonl` 有 3 次 `account_info failed` 迴圈：11-14 08:22→11-15 17:36（33h）、12-06 05:10→12-08 01:03（44h）、12-12 18:03→12-14 16:10（46h，週一約 16 小時沒交易）。都從週末開始。
- gemini 每週 session 分鐘涵蓋率（滿值約 0.93）：9/7 週 0.22、9/28 週 0.25、10/26 週 0.44，其他 0.67–0.93。
- `codex.py` 已有重連（約第 1019 行），不受影響。

已做：`h1_runner_v1.py` 每次輪詢檢查 `mt5.terminal_info()`，斷線就 shutdown、重新 initialize、再檢查 demo 帳戶（commit eea1fbe；`test_h1_runner_v1.py` 在舊程式碼上失敗、新程式碼上通過）。**還沒重啟 runner。**

gemini 待人工的修改（`gemini.py` 的 `live_trading_loop` 最後一個 except 區塊，`time.sleep(5)` 之前）：

```python
            if mt5.terminal_info() is None:  # IPC lost: reconnect, else this loop errors until restarted by hand
                mt5.shutdown()
                mt5.initialize()
```

迴圈開頭的 `verify_demo_identity()` 會在重連後重新檢查帳戶。

## 發現 2：H1 C 未達事前的前推條件（O-023）

凍結模型只讀行情的前推檢查（`forward_reports/20261217_111532_h1_C_forward`）：cutoff 11-04 之後 43 筆，平均 −0.163R（95% CI −0.57～+0.24），PF 0.77；同期一直做多 −0.287R。STRATEGY_RESEARCH_2026_11 §6 的條件是「30–50 筆、平均 R > 0 且贏過一直做多」：贏過一直做多，但平均 R < 0，**未達成，不考慮真實帳戶**。CI 很寬，不能據此說 H1 C 沒有優勢。訊號逐根 bar 計算，48 小時持有可能重疊，和開發期的計法相同。

## 發現 3：重播與實際成交的落差來源（已排除延遲）

- 逐筆對齊 114 筆（position ticket 對到實際成交價）：目前規則每筆重播高估 0.028R，v1 期間 +0.004R（幾乎無差）。昨天「v1 高估 0.045R」的說法有誤，那是拿兩組不同的單比較。
- 進場差：滑價 0（成交價 = 程式看到的 ask）、手續費 0。
  - 系統性的部分是點差：下單時 33.9 點，bar 的 SPREAD 欄位（分鐘最小值）26 點，差約 0.085。
  - 價格漂移平均 0.08，但中位數 0.01、標準差 0.49，屬噪音。
- 延遲：`deals.jsonl` 的 `time_msc` 顯示，11 月起 bar 收盤到成交中位數 0.65 秒；10 月有 9 筆晚約 60 秒（晚一根 bar），11 月後消失。**加快程式不會縮小落差。**
- 已做：`shadow_replay_v1.py --entry-cost`（預設 0；建議 0.085），commit 96b9431、caeabc1。
- signal log 的 `event_time` 只到分鐘，量不了延遲；要量就用 runtime `deals.jsonl` 的 `time_msc`。

## 已排除、不需要再查

- 成交紀錄裡 13 筆 8 小時的時間差都在 5–6 月，屬於 V2 帳本已標 Unknown 的舊時區問題。
- `live_only` 交易主要是 10/15–16 門檻 0.55 的期間，以及重播與實際的交易路徑不同，已知。

## 待人工執行（依重要性）

1. **決定 `RISK_PER_TRADE`**：0.5% 約跳過 2/3 進場，1% 約跳過三成；或接受並記錄。
2. **套用上面的 gemini 重連修改並重啟 gemini**（正式交易環境，需你同意）。
3. **重新啟動 H1 C runner**（`start_h1_runner_hidden.vbs`）。重連修改已在程式裡。是否繼續跑 H1 C 由你決定：事前條件未達成，但樣本小。
4. **H-013 的四項決定**（`H013_PREREG_DRAFT_V2.md` §9）：成本公式、模型身分觀察、方案 1／2、H-023 = supported。沒有這些決定，排名第一的假說無法往下做。
5. 本機 commit 43c85ff、eea1fbe、96b9431、caeabc1 都還沒 push。

## 證據現況（一句話）

gemini 前推 7 個月約 0R；H1 C 前推 6 週為負；重播扣掉 0.085 點差後也接近 0。目前**沒有任何策略已證明在 XM 成本下有優勢**，不建議上真實帳戶。
