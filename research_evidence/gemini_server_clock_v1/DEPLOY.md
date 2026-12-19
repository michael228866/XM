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

## 修正內容（第 2 版，依 Codex 第 1 輪審查修改）

- `server_clock_now()`：以 Europe/Athens 的 UTC 偏移，換算到 `deal.time` 所在的伺服器時鐘，作為查詢 MT5 時使用。
- `server_to_utc()`：把伺服器時鐘換回真實 UTC。計算持倉時間時使用，所以跨夏令切換也正確（例如春季 00:50Z → 01:30Z 算成 40 分鐘，而不是 100 分鐘）。
- 每日虧損的日界定義為**券商伺服器日 00:00 至現在**，與 D1 bar 是同一天，查詢終點另加 5 分鐘緩衝。
- 成交同步改用伺服器時鐘查詢，剛出場的成交在 60 秒內就會寫入紀錄。
- 冷卻計時傳入 `server_clock_now()`，因為成交紀錄的時間也是伺服器時鐘：
  - `get_runtime_risk_guard` 與 `get_closed_trade_results` 都在 `test_demo_trading_foundation_v1.py` 的鎖定名單中，所以這兩個函式不改；
  - 夏令切換發生在週日 01:00Z，這時 GOLD 休市。2014–2026 共 420 萬根 M1 bar 中，週六與週日各只有 1 根異常 bar，所以在目前的 GOLD 交易時段下，從平倉起算 15 分鐘或 120 分鐘的區間，不會跨越切換時點。這個理由只限目前的交易時段；如果日後允許週末成交，或把窗口延長，就必須改用真實 UTC 計算。此外，秋季重複的那一小時，一律採較早的偏移，無法唯一還原。
- runtime 帳本：
  - 每筆 deal 紀錄新增 `server_utc_offset_seconds`；`forward_trading_ledger_v1.build_ledger` 會依此把時間換成真實 UTC；
  - `deal_time` 與 `time_msc` 保持券商原值，所以和舊紀錄的去重指紋一致，`time_msc` 檢查也照常運作；
  - （第 3 版）去重時，若新的觀測帶有時差欄位而舊的沒有，會把時差補進保留下來的那一列，所以結果不受輸入順序影響；兩者時差互相矛盾時，標記為 `conflicting_server_clock_offset`；同一筆交易的各列若有的換算、有的沒有，標記為 `mixed_server_clock_conversion`，狀態判為 Unknown；
  - 每筆交易新增 `server_clock_converted` 欄位，`calculate_metrics` 輸出 `trades_without_server_clock_offset`；
  - `forward_test_report_v2` 的 `deal_time_bounds` 會依時差換成 UTC；沒有時差欄位的列，改標為 `UTC_tag_without_server_clock_offset`；
  - manifest 設定改為 `daily_boundary=broker_server_midnight`，並記錄 `server_timezone`、`server_clock_margin_seconds` 與 `deal_time_domain`。
  - 舊的 runtime 紀錄沒有這個欄位，時間仍是伺服器時鐘（快 2 或 3 小時）。分析舊紀錄時，要先用 Europe/Athens 換算。
- `check_server_clock()`：tick 比假設的時差快超過 5 分鐘就拋出例外。主迴圈每 5 秒重試一次，進場會被擋住，但每一輪仍會先執行 `manage_open_positions()`，所以平倉不受影響。tick 遺失、過舊或券商時鐘落後的情況偵測不到（已在程式中註明）。
- `gemini_trade_history.csv` 的 `deal_time` 欄位維持原寫法，避免新舊列語義混用。

## 驗證

- `test_gemini_server_clock_v1.py` 共 10 項（帳本測試涵蓋三種輸入順序、新舊混用、時差衝突與報表時間範圍）：
  - 午夜跨日（冬令與夏令）；
  - 最近 3 分鐘與 2 小時 50 分鐘前的成交，並證明舊寫法會漏算；
  - 2026-10-25 與 2027-03-28 的夏令切換；
  - 5% 觸發邊界；
  - 冷卻計時；
  - 逾時平倉 89 分鐘與 91 分鐘；
  - Codex 提出的兩個跨夏令持倉反例；
  - 帳本換算成 UTC；
  - 時鐘超前時拒絕運作。
- 另外跑了 `test_demo_trading_foundation_v1`、`test_forward_test_report_v2`、`test_gemini_random_baseline_v1`，合計 90 項全部通過（.venv）。
- 唯讀實測：`live_readonly_before_after.json`，由 `compare_live.py` 產生。

## 部署（由你執行；Agent 不會停止或啟動程序）

前提：在**沒有持倉**的時候進行，最好在週末休市時。

```bat
cd /d D:\XM\數據
mkdir backup_20261218
copy gemini.py backup_20261218\
copy forward_trading_ledger_v1.py backup_20261218\
copy test_demo_trading_foundation_v1.py backup_20261218\
copy forward_test_report_v2.py backup_20261218\
copy codex.py backup_20261218\
copy compare_runners_v1.py backup_20261218\
git apply --check D:\XM\數據_dailyloss\research_evidence\gemini_server_clock_v1\gemini_server_clock_v1.patch
git apply D:\XM\數據_dailyloss\research_evidence\gemini_server_clock_v1\gemini_server_clock_v1.patch
C:\Users\User\AppData\Local\Programs\Python\Python310\python.exe -B -m unittest test_gemini_server_clock_v1
```

1. 最後一行應顯示 10 項 OK。`test_demo_trading_foundation_v1` 中的 `test_strategy_constants_and_core_functions_match_prechange_commit`，因為你的 RISK 0.005 而本來就會失敗；這項失敗與本次修正無關。
2. 停止目前的 gemini.py（PID 22344）。
3. 照平常的方式重新啟動。啟動訊息應出現新的 `Demo research run`。
4. 回復方式：把 `backup_20261218` 裡的六個檔案複製回來，再刪除 `test_gemini_server_clock_v1.py`，然後重新啟動。

patch 共 5 個檔案，已用 `git -C D:/XM/數據 apply --check` 確認可以套用到正式工作目錄目前的檔案上（含 RISK 0.005）。

## 其他程式（未修改）

- `codex.py` 的 `current_day_range` 有相同錯誤。但 `--paper` 模式（目前 PID 6448）不會執行每日虧損查詢（`codex.py:867`），只有 live 模式才會用到，所以這是潛在的 live 風控缺陷。（第 1 版說「紙上交易受影響」是錯的。）
- `compare_runners_v1.py` 只是報表工具，deals 與 orders 的查詢都以真實 UTC 為終點，會漏掉最近 2～3 小時的資料。
- `h1_runner_v1.py:89` 用 `tick.time - p.time`。在同一個時差期間內是正確的；跨夏令切換時，只會發生在週末持倉的情況。
- `gemini_clean.py` 是你的未追蹤檔案，有相同錯誤，我沒有修改。
- `exp_cost_bound_v1.py`、`exp_spread_cost_v1.py` 是研究用的抓取程式，以真實 UTC 為終點，會漏掉最近 2～3 小時的成交。只影響研究抓取，不影響風控。

## 限制

- 時間語義只在本機的 XM 環境中實測過。MT5 官方文件把這些時間描述為 UTC，所以這個結論不能推廣到所有券商。
- 春季的切換規則沒有券商的實際紀錄可以佐證，目前是依歐盟規則推定；`check_server_clock` 只能偵測時鐘超前的情況。
- `position.time` 是伺服器時鐘的這一點，是由 `h1_runner_v1` 的註解及成交時間推論而來，Codex 還沒有直接驗證過（審查時沒有持倉）。

## 第 3 輪（最後一輪）審查後的修正（**未經審查**）

Codex 第 3 輪結果為 FAIL 2 項（`codex_review_r3.md`）。依 AGENTS.md，同一任務最多 3 輪，所以以下修正沒有再送審，是否追加確認由你決定。

1. **舊的 gemini 列仍被當成 UTC 統計**（影響窗口篩選、每日與每週分組、交易時段分組、資料品質檢查）：
   - 修正：帳本新增 `server_clock_offset()`。沒有時差欄位、但有 `capture_run_id` 且 magic 為 20260514 的列（即修正前 gemini runtime 寫出的紀錄），一律用 Europe/Athens 推定時差，換成真實 UTC；秋季重複的那一小時採較早的偏移。
   - 帳本與報表的 `deal_time_bounds` 都改用這個函式，所以所有下游路徑拿到的都是 UTC。
   - 測試資料沒有 `capture_run_id`，不受影響。
2. **時差欄位異常時，去重分支會中止整批處理**：改為標記 `invalid_server_clock_offset`，不再中止。

驗證：
- .venv 共 90 項 OK；Python 3.10 新套件 10 項 OK。
- 唯讀實測：以正式 runtime 的 744 筆 deal 重建帳本，得到 99 筆完整交易、0 筆 Unknown。12-04 那筆換算為 01:17:00.56Z 進場、01:27:00.79Z 出場，與訊號紀錄的下單時間 01:17:00Z 一致。

影響：部署這個修正之後，過去 gemini 紀錄在帳本與報表中的時間會往前移 2 或 3 小時，所以按日、按週、按交易時段的分組會改變。這是更正，不是新的結果。

## 限定確認（使用者 2026-12-18 授權的一次）與之後的修正

- Codex 限定確認（`codex_review_confirm.md`）：第 3 輪的 2 項**都已修正**（24 種排列、異常 offset 各 6 種排列都通過）。
- 但發現 1 項回歸：舊紀錄中，gemini 進場、手動平倉（magic 0）的部位只有進場被換算，交易變成 Unknown。正式的 744 筆都是 gemini magic，所以目前沒有實際發生。結論 FAIL。
- 修正（commit b8d239c，**未再送審**，因為這次限定確認是授權的唯一一次）：
  - 改成以部位判斷：同一帳戶、同一部位中，只要有修正前的 gemini 列，該部位所有 capture 列都一起換算；
  - 其他部位的 magic 0 列不受影響（h1_runner 也會寫 capture 列，所以不放寬到所有列）；
  - 測試直接重現 Codex 的反例（進場 20260514、出場 0），也測試帳本與報表的邊界。
- 同類錯誤一併修正：
  - `codex.py` 的 `current_day_range`：改為伺服器日 00:00 到現在加 5 分鐘（只有 live 模式使用；目前 `--paper` 執行中的程序在重啟前不受影響）；
  - `compare_runners_v1.py`：查詢改在伺服器時鐘範圍內進行，不再漏掉最近 2 到 3 小時。
  - `exp_cost_bound_v1.py`、`exp_spread_cost_v1.py` 沒有修改：它們屬於已登記並已執行的實驗，雜湊已鎖定；影響只是校準樣本少了執行前 2 到 3 小時的成交（見影響評估）。
- 驗證：
  - .venv 117 項 OK；Python 3.10 11 項 OK；
  - 正式 744 筆 deal 重建結果仍是 99 筆完整交易，全部完成換算；
  - 部署演練：把 HEAD 加上正式工作目錄的 gemini.py（含你的 RISK 0.005）放到暫存目錄，套用 patch：
    - 套用成功，RISK 保持 0.005；
    - 新測試 11 項 OK；
    - 鎖定常數的測試照預期報錯：原因是你的 RISK 修改，加上暫存目錄沒有 git 歷史，與本修正無關。
- patch 現在包含 7 個檔案。部署步驟不變，備份清單多了 `codex.py` 與 `compare_runners_v1.py`。

## 第二次限定確認（使用者 2026-12-18「下一階段執行授權」第 2 項）

- Codex 確認 b8d239c：**PASS**（`codex_review_confirm2.md`）。
  - 舊紀錄的手動平倉（magic 0）會與同部位的 gemini 進場一起換算；24 種新舊重複排列都通過；其他部位、帳戶或沒有 capture 的 magic 0 不會被換算；offset 不會重複扣除。
  - `codex.py` 的每日窗口與 `compare_runners_v1.py` 的查詢窗都正確，包含冬夏跨日與 4 個夏令切換案例。
  - Codex 沙箱無法建立暫存目錄，所以完整測試由 Claude 在可寫環境執行。

## 部署前檢查（2026-12-18 16:00Z，main 6dd7633）

| 檢查 | 結果 |
|---|---|
| `git apply --check` 對正式工作目錄目前的 7 個檔案 | OK |
| 演練：main HEAD 加上正式 gemini.py（含 RISK 0.005），套用 patch | 套用成功；RISK 仍是 0.005 |
| Python 3.10（正式 gemini 的直譯器）：`test_gemini_server_clock_v1` | OK |
| .venv：`test_gemini_server_clock_v1`、`test_forward_test_report_v2`、`test_gemini_random_baseline_v1` | OK |
| 與 S4 v5 凍結的關係 | patch 的 7 個檔案都不在 `PARALLEL_SHADOW_V1_FREEZE.json` 的清單中（模擬使用研究副本 `parallel_shadow_v1_gemini.py`），所以部署不會讓凍結失效 |

部署前 6 個既有檔案的 sha256（正式工作目錄，2026-12-18 16:00Z）。回復後要和這裡一致：

```
263e8f6b5661d724635478603a6ad30e409547eb2585f4d2c6b393f6e6a0d3d3  gemini.py
aa7d29a6d2c597ca754b57bdb7231e7c85155cc45d6e35ee8df1e66f9781acb8  forward_trading_ledger_v1.py
c54282f5a76f39eef6ee5b6189c40879b60823d1dc70eee877a694df19830fb4  forward_test_report_v2.py
e4f642d29c2f74745c1a27632d70c1f825e0d02e0b7e617b126838cf11b1501b  test_demo_trading_foundation_v1.py
1971c7692e90b2514ef44ca75fcfe6a249e3dca6f9face66f19f87926cc3f017  codex.py
ff4b06e5645c3b3c9ee2c3800810e71686f66c9bfabebe3ce40a17bec02db4a2  compare_runners_v1.py
```

如果部署當時的 sha256 和上表不同（例如你又改了 gemini.py），先停下來，重新執行 `git apply --check`。

## 部署步驟（需要你授權並執行；最好在週末休市、沒有持倉時）

```bat
cd /d D:\XM\數據
mkdir backup_p0_20261218
for %f in (gemini.py forward_trading_ledger_v1.py forward_test_report_v2.py test_demo_trading_foundation_v1.py codex.py compare_runners_v1.py) do copy %f backup_p0_20261218\ && certutil -hashfile %f SHA256
git apply --check D:\XM\數據_dailyloss\research_evidence\gemini_server_clock_v1\gemini_server_clock_v1.patch
git apply D:\XM\數據_dailyloss\research_evidence\gemini_server_clock_v1\gemini_server_clock_v1.patch
C:\Users\User\AppData\Local\Programs\Python\Python310\python.exe -B -m unittest test_gemini_server_clock_v1
```

1. 測試應顯示 OK。
2. 停止目前的 gemini.py（PID 22344），確認沒有持倉後，照平常的方式重新啟動。啟動訊息應出現新的 `Demo research run`，而且不應出現 `server clock` 例外。
3. 重啟後 10 分鐘內：
   - 查看 gemini 的日誌，確認每日損益查詢沒有報錯；
   - 執行 `.venv\Scripts\python.exe -B parallel_shadow_v1.py check`，應顯示 `gates OK`（確認凍結不受影響）。
4. `codex.py --paper`（PID 6448）在重啟前仍然執行舊程式碼。它的修正只影響 live 模式，不需要為此重啟。

## 回復方案

如果重啟後出現時鐘例外、無法進場，或日誌異常：

```bat
cd /d D:\XM\數據
rem 1. 停止 gemini.py
for %f in (gemini.py forward_trading_ledger_v1.py forward_test_report_v2.py test_demo_trading_foundation_v1.py codex.py compare_runners_v1.py) do copy /y backup_p0_20261218\%f . && certutil -hashfile %f SHA256
del test_gemini_server_clock_v1.py
rem 2. 核對 sha256 與上表一致後，照平常方式重新啟動 gemini.py
```

- 回復只會還原檔案。修正期間新寫入的 runtime 紀錄帶有 `server_utc_offset_seconds` 欄位，回復後仍會被正確讀取，不需要刪除。
- 部署成功後，Agent 會把 `fix/gemini-server-clock-v1` 合併進 main，讓 git 的內容與正式工作目錄一致。gemini.py 中你的 RISK 0.005 不會被 commit。

## 部署前重新核對（2026-12-19 18:20 台灣時間，週六休市）

- 正式工作目錄 6 個既有檔案的 sha256 **全部與上表一致**（main 今天快轉合併了研究分支 exp/e022，沒有動到這 6 個檔案）。
- `git apply --check gemini_server_clock_v1.patch` 對正式工作目錄：**OK**。
- 正式程序未變：gemini.py PID 22344、codex.py --paper PID 6448（Python310）。
- Codex 對 b8d239c 的最終審查狀態：第二次限定確認 **PASS**（`codex_review_confirm2.md`）；之後未再修改程式。
- 結論：部署條件成立；上面的「部署步驟」與「回復方案」照原樣可用。部署與重啟需要使用者授權並執行（Agent 不停止、不啟動正式程序）。
- 一次授權即可執行的完整順序：備份 6 檔並記錄 sha256 → `git apply --check` → `git apply` → Python310 跑 `test_gemini_server_clock_v1`（OK）→ 確認無持倉 → 停 PID 22344 → 照平常方式啟動 gemini.py → 10 分鐘內檢查日誌與 `parallel_shadow_v1.py check`（gates OK）→ 異常時照回復方案還原並核對 sha256。

## 已部署（2026-12-20 00:50–01:15 台灣時間，週六休市；使用者 2026-12-20 授權 Demo 環境操作）

- 帳戶唯讀確認：`trade_mode=0`（DEMO），XMGlobal-MT5 6，0 持倉、0 掛單。
- 部署前 6 檔 sha256 與上表一致；備份在 `D:\XM\數據\backup_p0_20261220\`（含部署前的 gemini stdout／stderr／launcher 日誌）。
- `git apply --check` OK → `git apply`；RISK 仍為 0.005。Python310 `test_gemini_server_clock_v1` OK；.venv 三組測試 OK。
- 停 PID 22344，以 `start_gemini_background.ps1` 啟動：新 run `20261219T165125008191Z_…`，無 `server clock` 例外，stderr 空。
- `parallel_shadow_v1.py check`：gates OK（觀察期 2026-12-21..2027-06-21 伺服器時間）。
- 正式工作副本與本分支的 7 個檔案，除了 gemini.py 的 RISK 一行外完全相同（忽略 CRLF）。

## 斷線重連：看門狗（`gemini_watchdog_v1.ps1`）

- 實測發現：MT5 終端重啟後，執行中的 gemini.py 會卡在 `Error: account_info failed`，因為它從不重新 `mt5.initialize()`。另外 `codex.py --paper` 在終端不存在時會自己把終端拉起來（不帶任何參數）。
- 看門狗每 60 秒檢查一次，以下情況會重啟 gemini.py（經由 `start_gemini_background.ps1`）：終端不在、gemini 不在、終端比 gemini 晚啟動、stdout 最後 36 行全是 `Error:`（約 3 分鐘；部署前 5,202 行日誌中 0 行 Error）。兩次重啟至少間隔 10 分鐘；重啟前把 stdout／stderr 改名保留。
- 不改策略、風險參數或帳戶；gemini.py 本身的 `require_demo_account` 照舊拒絕非 Demo 帳戶。
- 工作排程 `XM_gemini_demo_watchdog`（登入時啟動；不是訓練工作）。日誌 `runtime_logs/gemini_watchdog.log`。
- 實測：沙盒三種路徑（缺程序、健康、錯誤循環）都正確；正式環境終端重啟 3 次，gemini 都被重新啟動並寫出新的 `Demo research run`。

## 經濟日曆與點差收集（`CalendarCaptureV1.mq5`，EA，無任何交易函式）

- 評估：MT5 Python API 沒有日曆介面，只能用 MQL5。EA 掛在現有 Demo 終端的 GOLD# H1 圖表，不呼叫交易函式（`expertmode=0`），不影響 gemini 的 Python 連線，所以不另建終端。
- 用啟動設定檔 `/config` 掛上的 EA，在終端關閉時會被移除，而且 codex.py 會不帶參數重新拉起終端，所以改為把圖表寫入 Default 設定檔（`research_evidence/demo_ops_v1/chart05_calendar_capture.chr`）。實測：終端經 codex.py 重新啟動兩次，EA 都自動恢復。
- 日曆：每 5 分鐘讀取 USD 日曆 [現在 − 3 天, 現在 + 10 天]，第一次看到或任何欄位改變時寫一列，附 `capture_utc` 與 `capture_server`，所以能保留「公布前的預測值」與修正版本。輸出 `Common\Files\calendar_capture_v1\usd_YYYYMMDD.csv`。首次擷取 127 筆（高重要性 12 筆）。
- 點差（v1.01）：每筆 GOLD# 報價累計，每分鐘寫一列：報價筆數、點差 min／mean／max（points）、最後 bid／ask。輸出 `spread_GOLD#_YYYYMMDD.csv`。週末休市，開盤後才能驗證。
- 成交與執行資料：gemini 原本就寫入 `runtime_logs/demo_foundation_v1/<run>/`（deals：成交價、時間、損益、swap；orders：請求價、成交價、成交當下 bid／ask、retcode）。
- 使用限制：S4 v5 只保護凍結候選的結果，正式 gemini 照常執行與監控（協定第 13、33 行）。但依使用者指示，2026-12-21 起收集的資料在觀察期內不用於模型或參數開發。
