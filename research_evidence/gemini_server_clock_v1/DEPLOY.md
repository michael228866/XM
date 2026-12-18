# gemini.py 伺服器時鐘修正（P0）：證據與部署方式

分支 `fix/gemini-server-clock-v1`。正式服務尚未更動，也未重新啟動。

## 已確認的時間語義（2026-12-18，唯讀）

- `tick.time`、M1 bar 時間都比 `time.time()` 快 7200 秒，也就是券商伺服器時鐘（冬令 UTC+2）。
- `deal.time` 也是伺服器時鐘：
  - 訊號紀錄顯示 12-04 那筆單的下單時間是 `event_time 01:17:00Z`，但 entry deal 的 `deal.time` 是 03:17；
  - 這筆成交 03:17:14Z 才寫入 `gemini_trade_history.csv`，延遲了 2 小時。
- `history_deals_get` 的時間參數：
  - 有時區的 datetime 直接取其 epoch；
  - naive datetime 會以主機時區（UTC+8）換算。
- 夏令切換：依訊號紀錄，`bar_time − event_time` 在 2026-10-25 由 3 小時變為 2 小時，符合歐盟規則（Europe/Athens）。

## 修正前的錯誤（全部位於 gemini.py）

| 位置 | 錯誤 | 影響 |
|---|---|---|
| `get_daily_realized_pnl`、`get_daily_entry_count` | 用 naive 本機時間查詢 | 窗口落在伺服器時間 [主機日 00:00 − 8 小時, 現在 − 2～3 小時]：最近 2～3 小時的已實現損益沒有計入，日界也不是任何一種自然的「一天」。 |
| `sync_trade_history` | 以真實 UTC 作為查詢終點 | 成交要延遲 2～3 小時才寫入紀錄，連帶讓下列三項規則延遲 2～3 小時才反映：①虧損冷卻 15 分鐘、②虧損後 120 分鐘的風險上限、③Rolling PF 與連虧計數。冷卻並不是「沒有」，而是在虧損 2～3 小時後才擋住 15 分鐘。 |
| `manage_open_positions` | `time.time() - position.time` | 持倉時間少算 2～3 小時，90 分鐘逾時平倉實際會在 210～270 分鐘才觸發。實盤 216 筆交易皆以停利或停損出場，最長持倉 76 分鐘，所以這個錯誤至今尚未實際發生。 |

## 修正內容（約 40 行）

- 新增 `server_clock_now()`：以 Europe/Athens 的 UTC 偏移換算到 `deal.time` 所在的伺服器時鐘。
- **每日虧損的日界**定義為券商伺服器日 00:00 至現在，與 D1 bar 是同一天，查詢終點另加 5 分鐘緩衝。
- 成交同步、持倉計時、冷卻計時都改用伺服器時鐘。
- `check_server_clock()`：若 tick 時間比假設的時差還快超過 5 分鐘就拒絕運作（fail closed）。
- `gemini_trade_history.csv` 的 `deal_time` 欄位維持原本的寫法（伺服器時鐘但標記為 +00:00），以免新舊列的語義混用。

## 驗證

- `test_gemini_server_clock_v1.py`：
  - 午夜跨日（冬令與夏令）；
  - 最近 3 分鐘與 2 小時 50 分鐘前的成交（並證明舊寫法漏算）；
  - 2026-10-25 與 2027-03-28 的夏令切換；
  - 5% 觸發邊界（−49.99 不觸發，−50.00 觸發）；
  - 冷卻計時；
  - 逾時平倉 89 分鐘與 91 分鐘；
  - 時鐘超前時拒絕運作。
- `test_demo_trading_foundation_v1.py`：其中 2 項原本寫死舊語義的測試已改成新語義。
- 結果：.venv 共 67 項通過；正式環境的 Python 3.10 共 66 項通過。
- 唯讀實測：`live_readonly_before_after.json`，由 `compare_live.py` 產生，對真實 MT5 只呼叫 `history_deals_get`。以「12-04 那筆出場後 3 分鐘」當作現在：
  - 舊版每日損益為 0，新版為 +13.68；
  - 舊版同步到的最後成交是前一天的，新版包含剛出場的那筆。

## 部署（由你執行；不得由 Agent 重啟）

1. 停止目前的 gemini.py（PID 22344，2026-12-15 12:14 啟動）。
2. 在 `D:\XM\數據` 執行 `git apply research_evidence\gemini_server_clock_v1\gemini_server_clock_v1.patch`。這個 patch 已確認可以套用在你目前含 RISK 0.005 的工作檔上。
3. 執行 `python -B -m unittest test_gemini_server_clock_v1`（用系統的 Python 3.10）。
4. 照平常的方式重新啟動 gemini.py。
5. 回復方式：`git apply -R` 同一個 patch。

## 同樣的錯誤也出現在其他程式（未修改）

- `codex.py`（目前以 `--paper` 執行，PID 6448）的 `current_day_range` 也用 naive 本機時間，紙上交易的每日虧損有相同問題。
- `compare_runners_v1.py` 只是報表工具，以真實 UTC 作為查詢終點，會漏掉最近 2～3 小時的成交。
- `h1_runner_v1.py:89` 用 `tick.time - p.time`，兩者都是伺服器時鐘，是正確的。
- `gemini_clean.py` 是你的未追蹤檔案，有相同錯誤，我沒有修改。
