# 平行前推模擬登記 v1（parallel_shadow_v1）

登記時間：2026-12-18（前推開始前；登記者 Claude，審查者 Codex）。
程式：`parallel_shadow_v1.py` 的 `REGISTRATION`。本檔與 `REGISTRATION` 以引入它們的 commit 為準。
前推開始後若要修改任何規則，只能另立 v2，從 v2 的登記時間重新起算；v1 的結果照樣保留與報告。

## 1. 目的與範圍

- 在同一份市場資料、同一組模型訊號上，比較不同部位管理與風控規則的帳戶表現。
- 一律只做模擬：程式不呼叫 `order_send`，不修改 `gemini.py`、模型檔與任何正式設定。
- 回答「單一資料來源能否同步維護多個虛擬帳戶」：**可以**。
  - 每次執行只向 MT5 唯讀抓取一次 21 個時框的已收盤 bar，存成 snapshot（含 sha256）。
  - Barrier 與 Gemini 各自只對每根 bar 打分一次，所有帳戶共用同一份訊號與同一份出場模擬。
  - 帳戶之間只有部位大小與風控狀態不同。
- 離線驗證（2026-04-01..05-08，已看過的開發期，在 holdout 之前）：
  - snapshot 與 CSV 匯出的 bar、特徵、機率完全一致（35,847 根，機率差 0）；
  - Barrier 帳戶進場序列與 CSV 版本相同；
  - Gemini 帳戶與 `shadow_replay_v1.execute` 的 106 筆交易相同。
  - 證據：`forward_reports/20261218_parallel_shadow_validation/validate.json`。

## 2. 觀察期間

- 前推開始：**2026-12-21 00:00（MT5 伺服器時間）**。
- 評估截止：**2027-06-30 23:59（伺服器時間）**。
- 截止時尚未平倉的交易視為未平倉，不計入任何指標。
- 期間內只產生描述性報告，不做檢定、不下結論。正式檢定只在截止後跑一次：`run_parallel_shadow.bat evaluate <run 目錄>`。程式會拒絕在其他時間窗口上執行檢定。

## 3. 帳戶（初始資金皆為 10,000）

| 系統 | 帳戶 | 部位大小 | 風控 |
|---|---|---|---|
| Barrier | original | 餘額 × 2.8% ÷ 停損成本 | DD、LS、LP、RG、DL 全開（FINAL_PARAMS） |
| Barrier | no_rg | 同上 | 移除 Rolling PF 降倉（RG），其餘照開 |
| Barrier | fixed_lot | 固定手數（§5） | 無 |
| Barrier | equal_risk | 初始資金 × 2.8% ÷ 停損成本 | 無 |
| Barrier | pct_no_guards | 餘額 × 2.8% ÷ 停損成本 | 無（參考用，不檢定） |
| Gemini | original | 餘額 × 0.5% ÷ 停損成本 | RG（30 筆 / 至少 18 筆 / PF 1.15 / ×0.5）＋每日虧損 5% 鎖定 |
| Gemini | no_rg | 同上 | 移除 RG，保留每日虧損鎖定 |
| Gemini | fixed_lot | 固定手數（§5） | 無 |
| Gemini | equal_risk | 初始資金 × 0.5% ÷ 停損成本 | 無 |

- 手數處理：交易商的最小手數為 0.01，手數單位（step）為 0.001，於 2026-12-18 從 MT5 `symbol_info` 讀得。
  - 計算出的手數一律向下取整到 0.001。
  - Barrier：取整後低於 0.01 就跳過，記為 `min_lot`。
  - Gemini：依 `gemini.normalize_lot`，若原始手數 × 1.5 ≥ 0.01，則提高到 0.01；否則跳過，記為 `lot_below_minimum`。
- Gemini 的 0.5% 是登記時磁碟上 `gemini.py` 的值（使用者把 0.02 改成 0.005，該修改尚未 commit）。這個值已寫死在登記裡，之後不隨檔案變動。
- 進出場規則沿用既有實作，不做任何修改：
  - Barrier 用 `sizing_risk_ablation_v1.sim`，等同 `simulate_barrier` 的移植版：在訊號 bar 的收盤價進場，同一根 bar 同時碰到 TP 與 SL 時先算 SL。
  - Gemini 用 `shadow_replay_v1`：在下一根 bar 的開盤價以 ask 進場；同一時間只持有一筆部位；虧損後冷卻 15 分鐘；套用點差上限；出場價以 bid bar 判定。

## 4. 成本模型

- Barrier：進場 bar 的 SPREAD × 1.204 + 5 points，每筆來回各計一次（T-028 K1）。
- Gemini：進場價為 ask（bar 開盤價 + bar SPREAD），另加每筆來回 0.085（沿用 T-010 的慣例）。
- 未模擬：隔夜利息（swap）與超出上述成本的滑價。兩個帳戶所用成本相同，因此帳戶間的比較不受影響。

## 5. 固定手數（事前規則，由程式自動計算）

- 公式：固定手數 = 10,000 × 風險比例 ÷ 停損成本中位數。
  - 風險比例：Barrier 0.028，Gemini 0.005。
- 停損成本中位數的取樣範圍：前推開始前 45 天（2026-11-06 至 2026-12-21），該系統允許進場的小時與星期內，所有已收盤的 M1 bar。
  - Barrier：停損成本 = max(ATR × 2.0, 0.6) × 100 + SPREAD × 1.204。
  - Gemini：停損成本 = max(ATR × 1.6, 0.6) × 100 + SPREAD。
  - ATR 為 M1 的 14 期 TR 平均，兩個系統的定義相同。
- 每次執行都由程式自動算出，數值寫入 `summary.json` 的 `fixed_lots`。
  - 校準窗口位於 S4 holdout 期間；這份資料不由人查看，只由程式依上述規則使用。
- 背景：改用這條規則，是因為在離線檢查中發現 T-033 的全期間中位數（每 1,000 對應 0.037174 手）已不符合 2026 年的波動水準。
  - 用該數值時，固定手數帳戶的平均曝險約為等風險帳戶的兩倍，回撤標準因此失去比較意義。
  - 這是在看到開發期結果後才做的設計修正，在此揭露。前推資料目前尚不存在。

## 6. 記錄欄位

- `barrier/candidates.csv`：每一根通過機率門檻的 bar，記錄時間、p_buy、p_sell、點差、ATR、RSI、小時與星期、SL／TP 距離、是否為 episode 起點。
- `barrier/<帳戶>_trades.csv`：進出場時間、出場原因、每單位損益、手數、停損成本、各風控乘數（m_dd、m_ls、m_rg）、進出場前後餘額、是否為 episode 起點、狀態（closed／open）。
- `barrier/<帳戶>_episodes.csv`：每個訊號 episode 的處理結果：entered、occupied（已有部位）、paused（暫停中）、locked（當日已鎖定）、min_lot（手數不足）、same_signal（與前一訊號相同）。
- `gemini/candidates.csv`：每一根被打分的 bar，記錄 buy_prob、RSI、ATR，以及是否通過進場條件。
- `gemini/<帳戶>_trades.csv`：buy_prob、進場價、SL／TP 距離、點差、手數、原始手數、RG 乘數、停損成本、進場前後餘額、出場時間／原因／價格、R、損益、狀態。
- `gemini/<帳戶>_rejects.csv`：每一個被拒絕的進場訊號與原因：occupied（已有部位）、loss_cooldown（虧損冷卻中）、daily_loss_lock（當日虧損鎖定）、spread_limit（點差超限）、lot_below_minimum（手數不足）、no_next_bar（沒有下一根 bar）。
- `summary.json`：各帳戶指標，以及 snapshot、程式與模型檔的 sha256。

## 7. 驗收標準（事前鎖定）

- 統計量：年化日 Sharpe 的差。日報酬 = 當日已實現損益 ÷ 前一日權益；日期範圍為觀察期間內所有平日。
- 信賴區間：以 ISO 週為單位做區塊 bootstrap，2000 次，seed 20261221，雙尾。
- 四項主要檢定，以 Holm 法做多重比較校正，α = 0.05：
  1. Barrier no_rg − original
  2. Barrier fixed_lot − equal_risk
  3. Gemini no_rg − original
  4. Gemini fixed_lot − equal_risk
- 判定規則：
  - 任一方已平倉交易少於 60 筆：`insufficient_trades`。
  - Holm p < 0.05、差值 > 0，且候選帳戶的最大回撤不超過對照帳戶的 1.25 倍，且淨損益 > 0：`candidate_preferred`。
  - Holm p < 0.05 且差值 < 0：`comparison_better`。
  - 其餘情況：`no_change_recommended`（證據不足，或沒有改善）。
- 檢定力（事前揭露）：
  - 依 6 週開發期 bootstrap 區間的寬度推估，26 週約只能偵測年化 Sharpe 差 1 至 1.5 以上的效果；T-034 也推估 H-RG 需要約 9 個月的 Gemini 交易。
  - 因此最可能的結果是 `no_change_recommended`。這個結果的意思是「未偵測到差異」，不等於「兩者相同」。
- 任何結果都只是模擬證據，不代表真實交易能力，也不自動授權修改 `gemini.py` 或正式風控。

## 8. 待人工確認

1. 前推期間（2026-12-21 起）與 S4 holdout 的前推期間（2026-09-25 起 365 天）在市場時間上重疊。
   - 本模擬不讀取 `future_holdout/gold_s4_v4`，也不執行 S4 模型。
   - 但它會在同一段 MT5 市場資料上執行其他 GOLD 策略。是否與 `GOLD_FUTURE_LOCKED_HOLDOUT_PROTOCOL_V4.md` 的意圖衝突，請使用者確認；確認之前不要啟動 BAT。
2. 執行方式：AGENTS.md 規定策略評估由使用者啟動，所以 `run_parallel_shadow.bat` 由使用者手動執行（每週一次即可），不可排入排程。
   - 每次執行約 5 到 30 分鐘，Gemini 的打分時間會隨期間變長而增加。
   - 輸出寫在 `parallel_shadow_runs\`，不進 git；BAT 不會 commit，也不會 push。
