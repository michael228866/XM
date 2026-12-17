# 時間序列因果稽核：受影響研究追蹤（T-011，2026-12-17 起）

**規則**：不能因為某個機制有問題，就把所有用過它的研究一律判為無效；也不能因為修正後績效下降，就否定這個修正。每一項都要附證據，並由另一個 Agent 審查後才能改狀態。

**狀態分四種**：
- 已確認失效：限於列出的那項主張，不等於整份研究無效；
- 可能受影響：機制有問題，但還沒量化對結論的影響；
- 確認不受影響：限於列出的那個機制；
- 尚未查證。

**來源**：
- Codex 第一批盤點：`research_evidence/agent_tasks/T-011_codex_batch1.md`，含 23 支程式逐項檢查、行號與首次 commit；
- Claude 覆核：本檔「覆核」欄。

## 一、已確認的機制缺陷

| # | 缺陷 | 位置 | 最早出現 | 覆核 | 處置 |
|---|---|---|---|---|---|
| M1 | 舊重播在出場那根 bar 的開盤就釋放持倉（前視），偏誤方向依規則而定 | `shadow_replay_v1.execute`、`replay_gemini_v1_config` | c78f0c1（11-11）；v1 重播 43c85ff（12-16） | Claude、Codex 都確認（O-029、O-032） | 已修正；CLI 預設改為嚴格語義，舊結果用 `--legacy-exit-minute` 重現 |
| M2 | 訓練特徵整組 shift，比實盤晚一筆 | `gold_recent_walk_forward.py:145` | 8f15e4a（08-30 入庫；08-25 已執行） | 雙方確認（O-027、O-030） | v2 訓練程式已修正（T-013） |
| M3 | 高階時框比實盤再晚一分鐘 | `gold_recent_walk_forward.py:134-145` | 8f15e4a | 雙方確認 | v2 已修正 |
| M4 | timeout 用列數計算，不是分鐘 | `barrier_classifier_strategy.py:571,607`、`strategy_grid_search.py`、RL 環境 | 0e6423d（05-18） | 雙方確認 | v2 改用分鐘制的執行器 |
| M5 | 「+10 點」壓力測試只比基準多 5 點 | `gold_long_recent_walk_forward.py:218`、`barrier_final_train.py:41` | 8f15e4a | 雙方確認 | v2 明定為基準 +10 點 |
| M6 | 只用收盤價評估，不看盤中高低；進場要求訊號改變，和實盤不同 | `gold_short_rule_research.py:48-58`、`barrier_classifier_strategy.py:496` | 8f15e4a／0e6423d | Claude 讀碼確認 | v2 改用實盤規則的執行器 |
| M7 | validation 和 test 交界沒有 purge：validation 最後 hold 根內進場的交易，結果在 test 期間才揭曉，卻拿來選門檻 | `strategy_lab_v1.py:95-110`（H1 C、combo、LSTM 共用） | c78f0c1（11-11） | Claude 讀碼確認 | T-014：對 H1 C 的選擇沒有影響（O-033，Codex 已審查）；其他策略待查 |
| M8 | `trade()` 先篩掉結果未定的交易，再判斷持倉；結果未定的部位之後的交易仍被計入 | `strategy_lab_v1.py:76` | c78f0c1 | Claude 讀碼確認；T-003 已加診斷 | 待量化 H1 C 前推 headline（目前只有診斷欄位） |
| M9 | 跳空穿過 SL 時仍按 SL 價成交（−1R），對策略有利 | `strategy_lab_v1.py:62`；S5／C1 也類似 | c78f0c1 | E-012 快照已自行揭露 | T-015：對 H1 C 影響小（O-034，Codex 已審查）；E-012 等待查 |
| M10 | 把 bar SPREAD（該分鐘最小點差）當成開盤時的點差 | R、S 共用 | — | O-020 已記錄 | 已用 +0.085 近似，沒有重建 tick 點差 |
| M11 | RL：剛開倉就把進場前的漲跌計入 reward；訓練切片尾端沒有 purge 90 列 | `drl_trading_v2.py:301-313`、`:268` | 0e6423d | Claude 讀碼確認兩點（2026-12-17 覆核）。① 進場那一步用 `close[t]−close[t−1]` 計 reward（`drl_trading_v2.py:296-307`），這段漲跌發生在進場價 close[t] 之前。② reward 用到未來標籤 `TARGET`（`:268`、`:285-289`，標籤往後看 `LABEL_LOOKAHEAD`）。專家模型的訓練集有 purge（`drl_trading_v2.py:366`、`drl_train_candidate.py:242`），但 RL 訓練切片 `[expert_split:val_start)` 尾端沒有 purge（`drl_train_candidate.py:243`）：尾端 reward 裡的 TARGET 會用到 validation 期的價格，而 checkpoint 正是依 validation 選的。訓練 reward 本來就允許用到未來資訊；問題只在跨界那一段，以及 reward 和實際成交不一致。 | 標記；RL 績效尚未逐一綁定 |
| M12 | 月配對隨機對照沒有套用部位占用 | `research_eval_v1.py:60-63` | e455ca2（11-11） | Claude 讀碼確認（2026-12-17）：月配對隨機每筆交易各抽一根同月的有效 bar（`:60-63`），沒有經過 `trade()`，所以沒有一次一單，也沒有被持倉擋掉的 bar。它衡量的是「同月任意 bar 的平均 R」，不是「同樣規則下的隨機進場」。偏誤方向不確定 | 標記；用到的結論已列在「受影響研究」的 E-001 |
| M13 | meta／overlay 的訓練區直接取到 test 邊界，沒有扣掉 HORIZON。標籤往後看 240 列 HIGH/LOW，所以訓練尾端的標籤用到 test 的價格 | `barrier_meta_overlay.py:149-152`、`barrier_meta_regime_classifier.py:206-208`、`barrier_regime_position_sizing.py:183-186` | 0e6423d | Codex 找到並做合成驗證；Claude 讀碼確認（`barrier_meta_overlay.py:149-150`：base_train 有扣 HORIZON，overlay_train 沒有） | 標記；沒有量化對歷史結果的影響 |
| M14 | 用 test／holdout 篩選或排名候選 | `barrier_dynamic_guard_sweep.py:94-104` 等 12 支 sweep（見第 2a 批檔案的逐檔表） | 0e6423d | Codex；Claude 讀碼確認 dynamic guard（`:94-104` 直接在 test_df 上排名） | 這些候選的「獨立 test 證據」說法失效；數字本身仍是開發證據 |
| M15 | meta 模型在同一段資料上擬合又預測，再拿來選參；optimize 把 overlay 訓練區稱為「Validation side」 | `barrier_meta_regime_classifier.py:224-239`、`barrier_regime_position_sizing.py:202-241`、`barrier_meta_overlay_optimize.py:99-108` | 0e6423d | Codex | 這些規則的「獨立 validation」說法失效 |
| M16 | meta-regime 的特徵程序把原始 ATR 等欄位整欄 shift。標籤用 shift 前的 ATR，評估卻讀 shift 後的 ATR（對齊不一致，不是使用未來資訊） | `barrier_meta_regime_classifier.py:58-65,72-74` | 0e6423d | Codex 合成驗證；Claude 讀碼確認（`:65` shift 清單裡有 `ATR`、`M1_RSI`） | 標記；`barrier_meta_overlay.py` 用 `REG_*` 副本，不受影響 |
| M17 | 每月、每年分段重跑回測，每段都重置狀態並在段末強制平倉，不能當成連續交易帳的分組 | `barrier_robust_report.py:40-47,145-148` | 0e6423d | Codex 合成驗證 | 標記 |
| M18 | `max_drawdown_pct` 只看已實現的 balance，沒算浮動損益，而且除以「初始資金」，不是除以峰值 | `strategy_grid_search.py:68-70,105` | — | Codex 合成驗證；Claude 讀碼確認 | 用到這個 DD 門檻的選參都受影響，方向不確定 |
| M19 | 每天先把整天的訊號依分數排序，再取前 K 筆：上午要不要進場，取決於下午才出現的分數（前視） | `gold_generation15_signal_mining.py:674`、`gold_generation16_independent_families.py:610-614`、`gold_generation18_payoff_alignment.py:137` | Gen15 | Codex 合成驗證：加入下午資料後，原本選上的上午被撤掉。Claude 讀碼確認（Gen16 `:610-614` 先依 date、priority 排序，再 `groupby(date).head(K)`） | Gen16／17 直接受影響，Gen18–21 的基準和固定 cohort 繼承此問題；validator 的 execution PASS 沒有檢查這一點 |
| M20 | ledger 執行器沒有限制出場必須落在評估切片內，`exit_index` 可以超出切片；Gen15 還會把上一個 fold 的紀錄帶進下一個 fold 的 discovery | `gold_generation16_independent_families.py:655-677`、`gold_generation15_signal_mining.py:1130-1187` | Gen15 | Codex 合成驗證（2 列切片寫出 exit_index=3）；Claude 讀碼確認（`:668` 和 `:677` 沒有上界） | 機制已確認，歷史上實際出現幾筆尚未查證 |
| M21 | Gen21 的 forward protocol 只要檔案存在就直接沿用，沒有確認候選是否已凍結、區間是否已被看過；檔案裡的 cutoff 2026-09-01 已被 AGENTS §7 宣告為污染 | `gold_generation21_new_information.py:620-623`、`gold_generation21_forward_protocol.md:3` | Gen21 | Codex；Claude 讀碼確認 | 「舊 cutoff 目前仍可當 untouched gate」的說法失效 |
| M22 | S4 內部 fit／calibration／dev 切分用 B0 的樣本內分數（`b0_train < .75`）決定樣本資格，B0 是用整段外層訓練窗擬合；內部 dev／cal 的結果可能透過 B0 影響較早的 fit 樣本 | `gold_s4_secondary_improvement_v2_support.py:112-116`、`gold_s4_v4_label_definitions.py:57-62`；validator `validate_gold_s4_secondary_improvement_v3_run.py:85-103` 沒有檢查 | S4 improvement v1 | Codex 合成驗證（改一筆路由分數，fit 成員就改變）；Claude 讀碼確認 `split()` 直接用 `data['b0_train']` | 內部獨立性的保證失效；候選數字可能受影響；外層 score 沒有證據洩漏 |
| M23 | broker 伺服器時間被標成 UTC（`offset_hours=0`），再加 8 小時當台灣日界做每日虧損閘門，並用於 UTC 時段分桶 | `gold_s4_secondary_improvement_v2.py:92`、`gold_gemini_execution_semantics_v1.py:418,720-727`、`gold_s4_entry_edge_decomposition_v1_support.py:199-202` | S4 鏈 | Codex 合成反例；Claude 讀碼確認 `:418` 和 `:720-721` | 日界與時段解讀可能受影響；實際 offset、DST、受影響筆數尚未查證。這是對齊錯誤，不是使用未來資訊 |
| M24 | untouched availability 稽核工具遍歷 repo 讀取文字檔和 CSV，沒有阻擋 protected／frozen／unseen 路徑 | `audit_gold_s4_untouched_availability_v1.py:361-386,609-623` | — | Codex 只用虛構路徑測試；Claude 讀碼確認 `research_text()` 只看副檔名 | **修好之前不得執行此工具。** 過去是否真的讀過受保護資料尚未查證，不能從程式推定 |
| M25 | S4 研究 gate 在 PF 0.8、Mean-R 為負時仍可標 TARGET／STRONG／INTERESTING，排序先看勝率 | `gold_s4_secondary_improvement_v2_support.py:65-88`；v1、v3、v4 同類 | S4 improvement v1 | Codex 合成反例（PF 0.9、Mean-R −0.05 → TARGET）；Claude 讀碼確認 `:67-68` 的門檻 | 這是結論語義和現行政策（AGENTS §2、§12）不一致，不是前視。舊標籤不能解讀為通過目前的經濟門檻 |
| M26 | 貴金屬研究先在完整序列建立向後看 240 列的標籤，再切 train／validation／test，訓練尾端沒有 purge；只刪掉整份資料最後 240 列，保護不了中間的邊界 | `precious_metals_axis_research/axis_timeframe_smoke.py:145-148,233-242`、`walk_forward_long_tf_cost.py:216-225`、`xpd_alternate_target_exit.py:120-144` 等 | 21b6a26 | Codex 合成驗證（改 test 的一根 HIGH，train 最後一列標籤 0→1）；Claude 讀碼確認 `axis_timeframe_smoke.py:145` 建標籤、`:239-241` 直接切 | 貴金屬候選數字可能受影響；walk-forward 相鄰切片的訓練尾端直接用到 test 價格 |
| M27 | 共享模型對每個商品各自按 70% 列數切分，再合併訓練，沒有共同的時間 cutoff；B 商品的訓練資料可能晚於 A 商品的評估起點 | `axis_shared_model.py:126-141`、`train_all_metals_h1_shared.py:109-126`、`walk_forward_all_metals_shared.py:217-224` | 21b6a26 | Codex 合成反例；Claude 讀碼確認 `axis_shared_model.py:126-141` | 時間隔離沒有保證；實際有沒有跨期、跨多少，尚未查證 |
| M28 | 共享模型先合併商品，再沿整張表計算向後看的樣本權重，A 商品尾端的權重會用到緊接著的 B 商品價格 | `barrier_classifier_strategy.py:272-302`（`build_profit_sample_weight` 沒有分組）＋ `axis_shared_model.py:141-148` | 21b6a26 | Codex 合成驗證（只改 B 的價格，A 最後一列權重 0.33→0.67）；Claude 讀碼確認 | 跨商品的權重錯配；對模型和排名的影響未量化 |
| M29 | 各 fold 的 PF 等權平均（沒有虧損的 fold 記 999），回撤取最差 fold；不能當成整段 pooled PF 或連續帳戶回撤 | `cost_aware_xaueur_m5.py:156-172`、`final_silver_xaueur_robustness.py:131`、`optimize_xpt_xpd_extended_timeframes.py:363-397` | 21b6a26 | Codex 合成反例（三個 fold 平均 PF 666，真正 pooled PF 0.3）；Claude 讀碼確認 `:172` 的 999 和 `:131` 的平均 | XAUEUR PF 334.68、XPT PF 251.65、SILVER regime PF 600.53 等數字，當作 pooled PF 解讀已失效 |
| M30 | news straddle 用事件前 10 分鐘到事件後 60 分鐘整段的點差中位數，決定事件前的掛單區間 | `web_strategies_v1.py:163-164`、`:92-108` | c78f0c1 | Codex 合成檢查；Claude 讀碼確認 `:163-164` | 使用了未來資料；新聞策略的數字可能受影響 |
| M31 | four-metal 前推紙上記帳以 bar 起始時間和已知 CLOSE 記進場，但點差在程式執行當下才取；特徵時點也和研究的整組 shift 不同 | `four_metal_forward_paper_logger.py:553-554,631`；研究 `axis_timeframe_smoke.py:143-145`；`multi_precious_metals_trader.py:340-370` | d741caf | Codex；Claude 讀碼確認 `:553-554` 和 `:631` | 紙上前推不能直接當作可成交的前推績效；沒讀交易紀錄，實際錯價筆數尚未查證 |

## 二、受影響研究

| 研究／結論 | 狀態 | 理由 |
|---|---|---|
| 舊目前規則重播 237 筆 +0.039R（作為可執行績效） | 已確認失效 | M1；嚴格重跑結果是 −0.033R |
| 舊 v1 重播 after_v1 +0.007R | 已確認失效（數字） | M1；嚴格重跑 +0.020R，不能當作上界 |
| 「舊語義必然高估」 | 已確認失效 | O-032 是反例 |
| 正式模型 288 組選模、15 筆 test、成本壓力驗收 | 可能受影響 | M2–M6；T-013 v2 會在使用者啟動後提供修正後的對照 |
| 原報告「相對基準再加 10 點成本」的說法 | 已確認失效 | M5 |
| H1 C 開發期門檻選擇與 +0.161R | 確認不受影響（限 M7、M9；Codex 已審查）；可能受影響（M10） | T-014（O-033）：重現原報告後做 purge，四個候選的彙總完全相同；只比了彙總，沒有逐筆比對。T-015（O-034）：160 筆 SL 中 2 筆跳空，都是週末跳空，平均 R 差 −0.0008 |
| M1 S1–S4、combo stacked、LSTM 的門檻與排名 | 可能受影響 | M7 |
| H1 C 前推 O-023／O-024 的 headline | 確認不受影響（限 M8，資料到 2026-12-17 07:00） | 前推檢查 `forward_reports/20261217_153902_h1_C_forward`：open_position=null、trades_after_open_position=0；43 筆 −0.163R 和先前相同 |
| T-001／O-025 | 確認不受影響（限 M1、M8） | 主要進場集合都有完整的持有窗 |
| E-001 原「2018–2023 有 OOS 時機能力」 | 已確認失效 | O-009 已更正（期間重疊） |
| E-001 更正後的 2024+ 比較 | 可能受影響 | M9、M10、M12 |
| E-012／O-017／D-014 部位大小研究 | 可能受影響 | M9 |
| PPO／commander／candidate 的績效與 checkpoint 選擇 | 尚未查證 | M11 已確認存在，但還沒綁定到各個模型和執行版本 |
| O-028／O-030／O-031／O-032 | 確認不受影響（限 M1） | 都用嚴格執行器；仍受 M10 的近似影響 |
| 09-02 core gate、09-03 S0–S5／C1 | 尚未查證整體 | 部位釋放與成熟度檢查已確認安全；有 M9 類的近似 |
| 09-14～09-19 S4 證據鏈、S4 v2–v4、trade economics、entry edge decomposition 的數字與排名 | 可能受影響 | 第 2c 批：M9、M10、M23；內部校準／dev 選門檻的候選另有 M22。原本的結論多為負期望或 NO_IMPROVEMENT_FOUND，修正後是否改變尚未查證 |
| S4 certification、來源一致、事件鏈 PASS 可證明「資料未見」或「全面沒有前視」 | 已確認失效（只限這項主張） | certification 只證明靜態與合成測試；availability 工具自己承認無法排除人工查看（`audit_gold_s4_untouched_availability_v1.py:665-685`）。沒有證據顯示原報告做過這種擴張主張 |
| S4 舊研究的 TARGET／STRONG／INTERESTING 等於通過目前的經濟門檻 | 已確認失效（只限這項解讀） | M25 |
| S4 事後選出的候選（F5、A_NO_LONG_HTF 等）可當新的 untouched OOS | 已確認失效（只限這項主張） | M14 類的重複開發使用；報告本身已標 development |
| S4 主路徑的 M1、M4、M6、M19 | 確認不受影響（只限所列機制） | S5 執行器以 OPEN 處理 timeout、用 HIGH／LOW、按分鐘計時；09-14 ranking 先查歷史分布再加入當下 batch |
| S4 各類 infrastructure certification 本身 | 確認不受影響（只限其明示的靜態／合成範圍） | 第 2c 批逐項表 |
| 09-16～09-18 是否有未登錄的決策或資料查看 | 尚未查證 | 找不到獨立執行紀錄 |
| E-005～E-008、E-010、E-013 | 確認不受影響（限 S.first_touch 傳播） | 只呼叫統計函式 |
| E-014／E-015 成本研究 | 確認不受影響（限 M1） | 不使用重播執行器 |
| 12-02 gemini 2,080 組參數搜尋 | 尚未查證 | 出場結算正確，但來源 OOF 未追溯，程式未被 git 追蹤 |
| barrier meta overlay：overlay 4325.27、274 筆、PF 1.70（VERSION_LOG.md:31-52） | 已確認失效（數字；Codex 已審查） | T-019：V0 原樣重現；只把出場改成盤中高低價（M6），基準 PF 1.606 降到 1.044、overlay 1.703 降到 1.092，額外成本 10 點時基準 1.004。V1 也改變了交易集合（277 筆變 296 筆），不是逐筆比較。M9、M10、M14 還沒修，對本次數字的影響方向尚未量化；M13 只涉及 overlay |
| overlay 規則「有獨立 validation／test 支持」的說法 | 已確認失效（只限獨立性的說法） | M14、M15 |
| overlay 成本壓力（額外成本 5～12.5 時 PF > 1） | 可能受影響；M5 類的誤稱不適用 | 繼承模型和選參的問題 |
| high_win_profit 第一名、GOLD axis smoke test 的「兩個獨立區間確認」 | 已確認失效（只限獨立性的說法）；數字本身可能受影響 | M14、M15 |
| dynamic guard、各類 barrier sweep、adaptive walk-forward 的具體勝出結果 | 尚未查證 | 程式的問題已確認，但找不到可以對應的執行結果和版本 |
| Gen8、10–14 的候選數字（原本都 FAIL） | 可能受影響 | 繼承 M2–M4、M6（訊號改變才進場）、M9、M18；同一組 selection folds 反覆使用，不是新的 untouched 資料 |
| Gen15–17 加單候選與 Gen17 short-trend（206 筆、PF 0.89） | 可能受影響 | M19、M20 |
| Gen16／17「execution alignment PASS 就能排除前視」 | 已確認失效 | validator 沒有檢查 M19 |
| Gen18–21 以 Gen17 cohort 為基準的比較、成本重算、資訊增益判定 | 可能受影響 | 繼承 M19；自身的 rolling rank 和 margin gate 沒有 M19 |
| Gen15 展示的 fallback、Gen18 把 TP-first 和 net-win 分開、Gen20／21 沒有擴頻也沒有建立候選 | 確認不受影響（只限所列的機制或紀錄） | 第 2b 批的反證 |
| Gen21 舊 cutoff 2026-09-01 目前仍可當 untouched gate | 已確認失效 | M21、AGENTS §7 |
| Gen9 | 尚未查證 | 找不到程式和報告 |
| M1 S1–S4、rules、trend_daily、ratio、LSTM、combo A／B、cross-asset、web 規則的數字 | 可能受影響 | 第 2d 批：繼承 M7–M10；trend_daily 和 ratio 把目前的點差和 swap 套回歷史。修正後是否改變尚未查證 |
| news straddle（slip 0／50／100） | 可能受影響 | M30；日曆與伺服器時間對應也尚未查證 |
| recent-long／short、aligned、ensemble、long-rule、short-rule、Gen1–7 等舊 long／short 研究（原本多為 FAIL） | 可能受影響 | M2–M6、M18；舊 long optimizer 和舊 full-history 報告的執行版本尚未綁定 |
| full-history first-touch／reward | 確認不受影響（只限 close-only，M6） | 有傳 HIGH／LOW（`gold_long_full_history_walk_forward.py:114-124`） |
| 貴金屬所有候選與排名（XAUEUR、SILVER、XPT、XPD、共享模型） | 可能受影響 | M26；共享模型另有 M27、M28；多數報告另有 M14、M6 |
| 貴金屬報告的平均 fold PF 等於 pooled PF、最差 fold DD 等於帳戶 DD | 已確認失效（只限這項解讀） | M29 |
| 「歷史最後一個 fold」等於新的紙上 holdout | 已確認失效 | `readiness_silver_xaueur.py:184-196` |
| `all_four_research_main` 等研究角色標記等於四個策略都通過驗證 | 已確認失效 | `build_four_metal_main_promotion.py:142-144` 只檢查角色字串 |
| four-metal 紙上前推的績效 | 尚未查證 | M31；沒有讀交易紀錄 |
| 亞洲／倫敦 range、前日 range、LSTM 標準化、trend_daily 報酬位移、Expected-R champion | 確認不受影響（只限所列機制） | 第 2d 批的反證與合成前綴檢查 |

## 三、剩餘待查（第二批）

~~barrier 舊研究與各類 sweep~~（第 2a 批已完成，見 `research_evidence/agent_tasks/T-011_codex_batch2a.md`）、long／short 最佳化、~~Generation 8–21~~（第 2b 批已完成，`research_evidence/agent_tasks/T-011_codex_batch2b.md`）、~~S4 證據鏈~~（第 2c 批）、~~其他 strategy lab、其他 label／reward、貴金屬研究、舊檔引用~~（第 2d 批，`research_evidence/agent_tasks/T-011_codex_batch2d.md`）。

**仍未被任何一批完整涵蓋的範圍**（第 2d 批列出）：
1. 原始資料資格與跨市場共同時間（各商品起訖、缺列、DST、歷史點差與 swap）；
2. Gen1–7 的完整來源與選擇歷史；
3. information study 的完整因果鏈（TICKVOL、總經、公債、COT、匯率的發布時間與可得時間）；
4. 前推與實盤一致性的全鏈（`codex.py`、four-metal logger 的實際紀錄）；
5. 沒有寫進正式報告的探索（EMA 相鄰參數、combo leave-one-out、recent threshold scan）；
6. 歷史結果和程式版本的綁定與合法重算。這是所有批次都還沒完成的驗收工作。清單與入口行號見 Codex 第一批盤點檔末。

## 四、修正後仍成立的結論（目前）

- gemini 目前規則在嚴格語義、9–12 月下為負 R（O-028）；實盤 −0.048R（123 筆）。兩者一致。
- 正式模型的訓練程式沒有未來資料洩漏；缺陷屬於「和實盤不一致」（O-027）。
- 成本上界研究（E-014／E-015）的結論不受重播語義影響。
