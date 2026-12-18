# 平行前推模擬登記 v1（parallel_shadow_v1）

- 登記者：Claude；審查者：Codex。第 1 輪審查 FAIL，10 項必須修正，本版逐項修正（見 §10）。
- 程式：`parallel_shadow_v1.py` 的 `REGISTRATION`。
- 凍結：審查通過後執行 `parallel_shadow_v1.py freeze`，產生 `PARALLEL_SHADOW_V1_FREEZE.json`。
  - 它記錄本檔、本模組，以及執行時載入的每一個本地模組與模型檔的 sha256。
  - 之後任何一個檔案改變，`run` 都會拒絕執行。要修改規則只能另立 v2；v1 已產生的結果照樣保留與報告。

## 1. 目的與範圍

- 在同一份市場資料、同一組模型訊號上，比較不同部位管理與風控規則的帳戶表現。
- 一律只做模擬：程式不呼叫 `order_send`，不修改 `gemini.py`、模型檔或任何正式設定。
- 回答「能否用單一資料來源同步維護多個虛擬帳戶」：**可以**。
  - 每次執行只向 MT5 唯讀抓取一次 21 個時框的資料，存成 snapshot，附 sha256。
  - 最新那根正在形成的 M1 不收錄。
  - 正在形成的高時框 bar 只保留時間、價格留空。barrier 的管線會把趨勢位移一根、再依開盤時間合併，因此這一列只承載前一根已完成 bar 的趨勢；gemini 則依收盤時間把它排除。
  - Barrier 與 Gemini 各自對每根 bar 只打分一次，所有帳戶共用同一份訊號與出場模擬。帳戶之間只有部位大小與風控狀態不同。
- 離線驗證：見 §9。

## 2. 觀察期間（規則事前鎖定，起點由使用者核准）

- **前推開始**：由使用者寫在 `PARALLEL_SHADOW_V1_APPROVAL.json` 的 `forward_start_server`。程式強制它必須是：
  - 伺服器時間星期一 00:00；
  - 晚於凍結時間。
- **評估截止**：前推開始後 **26 週**，由程式計算。
- 截止時尚未平倉的交易視為未平倉，不計入任何指標。
- 截止之後的資料完全不使用：gemini 的進場與出場都只用截止前的 bar。
- ~~期間內只產生描述性報告，不做檢定。~~ 協定 v5 起：**期間內不產生任何策略結果**，只允許 `snapshot`（資料健康）。
- 正式檢定只做一次，對象是涵蓋完整期間的那次執行：`run_parallel_shadow.bat evaluate <run 目錄>`。
  - 它會用 `training_run_history.py create` 建立正式 run 目錄，停在 finalize 之前，等獨立審查。
  - 其他時間窗口會被拒絕。

## 3. 帳戶（初始資金皆為 10,000）

| 系統 | 帳戶 | 部位大小 | 風控 |
|---|---|---|---|
| Barrier | original | 餘額 × 2.8% ÷ 停損成本 | DD、LS、LP、RG、DL 全開（FINAL_PARAMS） |
| Barrier | no_rg | 同上 | 移除 Rolling PF 降倉（RG），其餘照開 |
| Barrier | fixed_lot | 固定手數（§5） | 無 |
| Barrier | equal_risk | 初始資金 × 2.8% ÷ 停損成本 | 無 |
| Barrier | pct_no_guards | 餘額 × 2.8% ÷ 停損成本 | 無（參考用，不檢定） |
| Gemini | original | 餘額 × 0.5% ÷ 停損成本 | RG（30 筆／至少 18 筆／PF 1.15／×0.5，以美元損益計）＋每日虧損鎖定（照正式版實際行為，見下） |
| Gemini | no_rg | 同上 | 移除 RG，保留每日虧損鎖定 |
| Gemini | fixed_lot | 固定手數（§5） | 無 |
| Gemini | equal_risk | 初始資金 × 0.5% ÷ 停損成本 | 無 |

**交易商參數**：最小手數 0.01、手數步進 0.001、最大手數 50（2026-12-18 從 MT5 `symbol_info` 讀取）。

**Barrier**：計算出的手數向下取整到 0.001，取整後低於 0.01 就跳過（`min_lot`）。進出場用 `sizing_risk_ablation_v1.sim`（`simulate_barrier` 的移植版）：
- 在訊號 bar 的收盤價進場；
- 同一根 bar 同時碰到 TP 與 SL，先算 SL。

**Gemini 的手數**：與 `gemini.normalize_lot` 相同。
- 低於 0.01 時，若 原始手數 × 1.5 ≥ 0.01 就提高到 0.01，否則跳過（`lot_below_minimum`）。
- 否則取 min(原始手數, 50)，再以 0.001 向下取整。

**Gemini 的進出場**：用 `shadow_replay_v1`：
- 在下一根 bar 的開盤價以 ask 進場；
- 同時只能持有一筆部位；
- 虧損後冷卻 15 分鐘；
- 套用點差上限；
- 以 bid 價判定出場。

**Gemini 的餘額**：只在交易出場後才更新。RG 只使用已平倉的交易。

**Gemini 的每日虧損規則照正式版的實際行為**（`gemini.get_daily_realized_pnl`）：
- 正式版把主機本地時間（UTC+8）的 naive datetime 交給 MT5。MT5 先依主機時區把它換算成 UTC，再和成交時間比較，而成交時間是以伺服器時鐘記錄的。
- 因此，以伺服器時鐘來看：
  - 統計窗口從**主機日期**前一天的 16:00（伺服器時鐘）開始，不一定是伺服器日期的前一天；
  - 窗口結束在真實的 UTC 時間，比伺服器時鐘落後 2 到 3 小時。最近 2 到 3 小時內的已實現虧損不會被計入。
- 門檻是 當下餘額 × 5%。
- 進場決策時不會有持倉，所以正式版公式中的浮動損益為 0。
- 依據：T-037 第一版 snapshot 以 naive datetime 呼叫 MT5，正好少了 8 小時；2026-12-18 又以 `history_deals_get` 做邊界唯讀實測確認：以最後一筆成交為基準，naive 窗口要多加 8 小時才查得到，UTC aware 窗口直接查得到（AGENT_TASKS 待人工 13）。

**Gemini 的 RISK 0.5%**：這是登記時磁碟上 `gemini.py` 的值（使用者把 0.02 改成 0.005），固定寫在登記中。協定 v5 起，模擬改用已移除下單功能的研究副本 `parallel_shadow_v1_gemini.py`（見 §13），正式 `gemini.py` 不在凍結清單中，部署修正不影響模擬。

**虛擬帳戶的初始狀態**：RG 歷史與冷卻都從空白開始，和正式帳戶的歷史無關。

## 4. 成本模型

- Barrier：進場 bar 的 SPREAD × 1.204 + 5 points，每筆來回各計一次（T-028 K1）。
- Gemini：以 ask 進場（bar 開盤價 + bar SPREAD），每筆來回另加 0.085（T-010 慣例）。
- 未模擬：swap，以及超出上述成本的滑價。
- 各帳戶採用相同的成本假設。但手數與風控路徑不同，成本對各帳戶的實際影響不一定相同。

## 5. 固定手數（事前規則，由程式計算並鎖定）

- 公式：固定手數 = 10,000 × 風險比例 ÷ 停損成本中位數。
  - 風險比例：Barrier 0.028，Gemini 0.005。
- 停損成本中位數的取樣：前推開始前 45 天內、該系統允許進場的小時與星期之中，所有已收盤的 M1 bar。
  - Barrier 停損成本 = max(ATR × 2.0, 0.6) × 100 + SPREAD × 1.204。
  - Gemini 停損成本 = max(ATR × 1.6, 0.6) × 100 + SPREAD。
  - ATR 為 M1 的 14 期 TR 平均，兩個系統的定義相同。
- 第一次執行時算出結果並寫入 `parallel_shadow_runs/fixed_lots_v1.json`。之後每次執行都重算並核對，數值不同就停止（代表資料被修訂）。
- 這是中位數校準，不保證固定手數帳戶的平均曝險與等風險帳戶相同。
- 這條規則是在看到開發期試跑結果之後才改的（原本用 T-033 的全期間中位數，對 2026 年的波動而言曝險約為兩倍）。前推資料當時尚不存在。

## 6. 記錄欄位

- `barrier/candidates.csv`：每一根通過機率門檻的 bar。欄位：時間、p_buy、p_sell、點差、ATR、RSI、小時／星期、SL／TP 距離、是否為 episode 起點。
- `barrier/<帳戶>_trades.csv`：進出場時間、出場原因、每單位損益、手數、停損成本、各風控乘數、進出場前後餘額、狀態（closed／open）。
- `barrier/<帳戶>_episodes.csv`：每個訊號段的處理結果：entered、occupied、paused、locked、min_lot、same_signal。
- `gemini/candidates.csv`：每一根被打分的 bar。欄位：buy_prob、RSI、ATR、是否通過進場條件。
- `gemini/<帳戶>_trades.csv`：buy_prob、進場價、SL／TP、點差、手數、原始手數、RG 乘數、停損成本、進出場前後餘額、出場時間／原因／價格、R、損益、狀態。
- `gemini/<帳戶>_rejects.csv`：每一個被拒絕的進場訊號與原因：occupied、loss_cooldown、no_next_bar、spread_limit、daily_loss_lock、lot_below_minimum。
- `summary.json`：各帳戶指標，以及 snapshot 各檔的 sha256、凍結時間、核准內容。
- 即使沒有任何交易，CSV 欄位也固定。

## 7. 驗收標準（事前鎖定）

**統計量**：年化日 Sharpe 的差。
- 日報酬 = 當日已實現損益 ÷ 前一日已實現餘額。
- 日期集合固定為觀察期間內所有平日，不受交易結果影響；週末出場的損益記在前一個星期五。

**檢定方法**：以 ISO 週為單位做配對區塊 bootstrap，2000 次，seed 20261221，雙尾。

**四項主要檢定**，以 Holm 法校正，α = 0.05：
1. Barrier no_rg − original
2. Barrier fixed_lot − equal_risk
3. Gemini no_rg − original
4. Gemini fixed_lot − equal_risk

**無法檢定的處理**：交易筆數不足，或 Sharpe 或 bootstrap 結果不是有限值時，該項的 p 記為 1，仍保留在四項檢定中一起做 Holm 校正。

**判定**：
- 任一方已平倉交易少於 60 筆：`insufficient_trades`。
- 統計量無效：`untestable`。
- 同時滿足以下四點：`candidate_preferred`。
  - Holm p < 0.05；
  - 差值 > 0；
  - 候選帳戶的已實現餘額最大回撤，不超過對照帳戶的 1.25 倍；
  - 淨損益 > 0。
- Holm p < 0.05 且差值 < 0：`comparison_better`。
- 其餘：`no_change_recommended`。

**回撤的定義**：以已實現餘額計算，不含持倉中的浮動損益。

**檢定力（事前揭露）**：依 6 週開發期 bootstrap 區間寬度粗估，26 週約只能偵測年化 Sharpe 差 1 到 1.5 以上的效果；T-034 也推估 H-RG 需要約 9 個月的 gemini 交易。
- 最可能的結果是 `no_change_recommended`，意思是「未偵測到差異」，不等於「兩者相同」。

**結果的性質**：任何結果都只是模擬證據，不代表真實交易能力，也不自動授權修改 `gemini.py` 或正式風控。

## 8. 使用者核准檔（啟動前由使用者建立）

`PARALLEL_SHADOW_V1_APPROVAL.json` 範例：

```json
{
  "approved_by": "<你的名字>",
  "approved_utc": "2026-12-xxTxx:xxZ",
  "forward_start_server": "2026-12-28 00:00",
  "s4_execution_permitted": true,
  "covers_calibration_and_interim_runs": true,
  "s4_protocol_ruling": "<你對 GOLD_FUTURE_LOCKED_HOLDOUT_PROTOCOL_V4 的裁定：本模擬在 S4 holdout 前推期間的市場資料上執行 Barrier/Gemini（含 45 天校準窗口與期間報告），是否允許、範圍為何>"
}
```

**為什麼需要這份裁定**：
- S4 holdout 協定的 JSON 設有 `strategy_execution_prohibited=true`。
- 本模擬不讀 `future_holdout/gold_s4_v4`，也不執行 S4。
- 但它會在同一段市場期間執行其他 GOLD 策略，校準窗口也落在這段期間。
- 這是否在協定的禁止範圍內，Agent 不能自行判斷；沒有這份裁定，程式不會計算任何東西。

## 9. 離線驗證（2026-04-01..05-08，已看過的開發期）

證據放在 `forward_reports/20261218_parallel_shadow_validation/`。

**v1（第 1 輪審查前）**：`validate.json`。
- snapshot 與 CSV 的 bar、特徵、機率完全一致；
- barrier 進場序列相同；
- gemini 的 106 筆交易與 `sr.execute` 相同。
- Codex 指出：這個窗口沒有測到高時框 bar 正在形成時的邊界情況，所以一致不能排除那個反例。

**v2（修正後重跑）**：`validate_v2.json`。逐筆比對：
  - 結果：全部一致（35,847 根 bar，特徵差異 0、機率差 0，barrier 五個帳戶逐筆相同，gemini 106 筆的進場、出場與 R 都相同）。
  - 這次窗口的結束點落在 Weekly、Monthly 各一根正在形成的 bar 內（`snapshot_manifest_v2.json` 的 `forming_rows_blanked`），所以 Codex 指出的邊界情況這次有在實際資料上測到。
- barrier 五個帳戶在兩種資料來源上的進場與損益；
- gemini 在沒有任何帳戶規則生效時，與 `sr.execute` 的進場、出場與 R。

**驗證範圍的限制**：gemini 的餘額、RG、每日虧損與手數路徑，沒有獨立的參考實作可以對照，只用 selftest 的合成案例檢查：
- 出場後才入帳；
- 跨午夜的虧損鎖定；
- 截止後的 bar 不使用；
- 手數取整；
- 正式版每日虧損的窗口。

## 10. 第 1 輪審查（Codex FAIL 10 項）的修正

| # | 問題 | 修正 |
|---|---|---|
| 1 | BAT 時間戳 | 改用 `call` 寫法，時間戳為空就停止，拒絕重用既有目錄（實測會在凍結檢查處停止） |
| 2 | 收錄了正在形成的 M1 | 上界改為最新 M1 的開盤時間，最新那根不收錄 |
| 3 | 刪掉正在形成的高時框 bar，使趨勢落後一期 | 保留時間列、價格留空 |
| 4 | gemini 在進場時就把損益入帳 | 改為出場後才入帳；日鎖依事件時間判斷 |
| 5 | 每日虧損規則與正式版不同 | 照正式版的實際行為重現（§3），並揭露推論依據 |
| 6 | 截止處理不一致 | gemini 只用截止前的 bar；結束時間取 snapshot 結束、截止時間與參數三者的最小值；日期集合固定 |
| 7 | 凍結只寫在文件裡 | 以 sha256 凍結並強制核對；移除分數快取；固定手數鎖定 |
| 8 | 沒有走保存流程 | 最終檢定改在 `training_run_history` 的正式 run 目錄中執行，finalize 前先獨立審查；期間報告只作描述，不影響決策 |
| 9 | S4 協定 | 改由核准檔加程式把關；起點必須晚於凍結時間 |
| 10 | 低樣本與無效統計量 | 欄位固定；不足或無效時 p 記為 1，保留在 Holm 家族 |
| 建議 11 | 手數規則 | 改為與正式版相同（含最大手數、不加 epsilon） |
| 建議 12 | 驗證範圍說太滿 | 驗證改為逐筆比對，並寫明哪些路徑沒有參考實作可對照 |
| 建議 13 | 回撤與成本的措辭 | 改稱「已實現餘額回撤」，成本改寫為「相同假設」 |

**仍未解決**：原始 snapshot 只存在本機的 `parallel_shadow_runs\`，不進 git，**不是耐久保存**；正式 run 的 manifest 只記錄它的 sha256 與本機路徑。

## 11. 第 2 輪審查（Codex A FAIL 5 項）的修正

1. 最後一筆在窗口內出場、但之後沒有新訊號的交易，現在也會結算並寫入 `bal_after`（selftest 有檢查）。
2. 凍結清單只收實際存在的檔案（排除 torch 註冊的虛擬檔名），共 15 個。
3. 每週的期間執行也先用 `training_run_history.py create` 建立正式 run，snapshot 與報告都寫在 run 目錄內。
   - BAT 會先執行 `check`，把關條件不通過時不會建立 run。
   - 最終檢定會把來源的 summary、snapshot manifest 與所有交易 CSV 複製到 run 目錄的 `source/`，並記錄 sha256。
   - 原始 snapshot 仍不進 git，不是耐久保存。
   - 這條 `create` 路徑沒有實際執行測試，以免留下空的正式紀錄。
4. 核准檔必須明寫 `s4_execution_permitted: true` 與 `covers_calibration_and_interim_runs: true`，並有可解析的 `approved_utc`；前推起點必須同時晚於凍結與核准時間。
   - 用暫存檔測試：寫「不允許」、核准時間晚於起點、起點不是星期一、缺少範圍欄位，四種情況都會被拒絕。
5. `validate` 現在逐筆比對 gemini 的進場時間、出場時間、出場原因、進場價、出場價、R、SL 與 TP（`validate_v3.json`）。
6. 措辭更正：naive datetime 是由 MT5 依主機時區換算成 UTC，不是直接被當成 UTC。

## 12. 第 3 輪審查（最後一輪；A FAIL 2 項、B FAIL 1 項）之後的修正（**未經審查**）

1. **核准時間**：`approved_utc` 缺少、為 NaT，或沒有時區時，直接拒絕。
2. **保存流程**：
   - `run` 與 `evaluate` 會寫入 `report.md`、`metrics.json`，並補齊 manifest 的資料、MT5 抓取、模型不適用、搜尋不適用與登記表欄位。
   - 新增 `record-review` 子指令。BAT 的提示順序改為「獨立審查 → record-review → finalize」。
   - 模擬測試：以 `create_run(runs_root=暫存目錄)` 建立 run，跑開發期窗口，接著 record-review 與 finalize，`validate_run` 回報 **0 個錯誤**。這次測試沒有寫入 `training_runs` 或登記表。
   - 原始 snapshot 仍只存在本機的 run 目錄，`reproducibility_claim` 標為 partial。
3. **措辭**：每日窗口的 16:00 以主機日期為準。

依 AGENTS.md，同一任務最多審查 3 輪，所以這些修正沒有送第 4 輪審查。**凍結（freeze）前，是否追加一次限定確認，由使用者決定**。

## 13. 協定 v5 之後的變更（2026-12-18；`GOLD_S4_PROTOCOL_V5.md`）

這些變更取代上文中與它們衝突的內容。

- **截止前不計算任何策略結果**：
  - 所有計算路徑都受 `guard_outcomes` 把關，包括 `run`（不論 gated 與否）、`validate`、`barrier_accounts`、`gemini_scores`。只要前推窗口尚未依真實時鐘結束，與窗口重疊的計算一律拒絕。
  - 期間的 BAT 只能做 `snapshot`；`run_parallel_shadow.bat` 的期間報告路徑會被拒絕。
- **唯一的正式執行**：
  - 窗口結束後，`run` 只能執行一次，並建立 `PARALLEL_SHADOW_V1_FINAL_RUN.json`；檔案已存在時拒絕再執行。
  - `evaluate` 只接受這次正式執行的輸出，並核對真實時鐘已過截止、snapshot 雜湊未變。
  - 技術失效後要重試，必須先 commit 失效紀錄。
- **起點唯一**：凍結與核准兩者中較晚的時間，換算成 Europe/Athens 伺服器時間之後的第一個星期一 00:00。程式要求起點與此完全相同，並已修正固定加 3 小時的冬令錯誤。
- **研究副本**：`parallel_shadow_v1_gemini.py` 來自 git 3c064f9 的 gemini.py。
  - 移除了 7 個下單、改單、平倉函式與 `__main__`，其餘逐行相同。
  - 凍結清單會檢查它不含 `order_send`／`order_check`。
  - 開發期驗證重跑結果（`validate_v4.json`）與 `validate_v3.json` 完全一致（20 項，0 差異）。
- 凍結清單新增 `GOLD_S4_PROTOCOL_V5.md`。

### 13.1 第 2 輪審查（FAIL 3 項）後的修正

1. **保護下限固定**：`PROTECTION_FLOOR` 為 2026-12-21 00:00（伺服器時間），也就是最早可能的起點，在凍結前寫定。
   - 任何計算只要涵蓋這個時點之後的資料，就要等到核准窗口依真實時鐘結束後才可進行。
   - 核准檔不存在、無法解析、時間為 NaT、帶時區，或起點早於下限時，一律視為仍受保護。
2. **所有計算入口都有把關**：`barrier_frame`（產生機率之前）、`barrier_accounts`、`gemini_scores`、`gemini_account`、`run`、`evaluate`（不論 gated 與否）、`validate`。selftest 的合成資料改用 2024 年的日期。
3. **正式執行與評估綁定**：
   - `run` 完成後，在 `PARALLEL_SHADOW_V1_FINAL_RUN.json` 寫入 `status=completed` 與所有輸出檔（summary 與各系統 CSV）的 sha256。
   - `evaluate` 只接受 completed 狀態；輸出檔不可有任何增加、缺少或變更。
   - `evaluate` 只能執行一次，以 `PARALLEL_SHADOW_V1_EVALUATED.json` 確保。
   - 重試的條件：上一次未完成，而且 `PARALLEL_SHADOW_V1_FAILURES.md` 已在 git 中 commit、內容未改動，並寫明那一次的輸出目錄。每次嘗試都記在 `attempts`。
- 開發期驗證重跑後，與 `validate_v3.json` 完全一致。

### 13.2 第 3 輪（最後一輪）審查（FAIL 2 項）後的修正（**未經審查**）

1. `gemini_account` 原本只依訊號時間把關，但出場會讀取後續的 M1。現在改為以實際可能讀取的行情範圍把關：從訊號到 m1 的最後一根，若有 `end` 則取兩者較早者。審查指出的反例（訊號在 12-20 23:59、出場在下限之後）已加入 selftest，會被拒絕。
2. `evaluate(gated=False)`：只要窗口跨過保護下限，就強制執行正式產物、雜湊與單次評估的檢查。
- selftest 通過；開發期驗證重跑後仍與 v3 完全一致。
- 依 AGENTS.md 的 3 輪上限，這兩項修正**沒有送審**。因此**尚未凍結，也尚未啟動**。凍結與啟動，要等這兩項取得獨立確認之後。

### 13.3 限定確認與凍結（2026-12-18）

- 使用者 2026-12-18「XM 下一階段執行授權」第 1 項授權 Codex 對 §13.2 兩項修正做一次限定確認。結果 **PASS**（`research_evidence/s4_protocol_v5/codex_review_confirm.md`，審查 commit 9c2d35f）：跨保護下限的出場計算會被拒絕；`evaluate(gated=False)` 觸及受保護期間時，會執行正式產物、雜湊與單次評估的檢查；開發期合法計算沒有被誤擋。
- 凍結前檢查：在可寫環境執行 selftest 通過；凍結清單 12 個 .py 模組都不含 `order_send`／`order_check`。研究副本唯一的下單請求 `execute_trade` 會呼叫已清空、直接報錯的 `send_demo_order`，所以模擬沒有下單能力。
- 依同一授權，凍結後由 Agent 建立核准檔。起點由 `first_monday_after(max(凍結, 核准))` 唯一決定，程式核對。
- 窗口期間只執行資料健康監控（`parallel_shadow_monitor_v1.py`：每日檢查 MT5 連線、最後一根 M1 的延遲與伺服器時差；每週做一次唯讀 snapshot）。監控不計算任何策略結果。斷線時，下一次執行會自動補做，因為 snapshot 從起點前 60 天一路累積到當下。
