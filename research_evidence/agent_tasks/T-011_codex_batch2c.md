# T-011 第 2c 批（S4 證據鏈）Codex 稽核原文（2026-12-17）

提示見 AGENT_TASKS.md T-011 交接；Claude 覆核記在 LOOKAHEAD_AUDIT_TRACKER.md M22–M25。

本批完成 **34 支指定程式的唯讀盤點**，並追溯 09-14～09-19、secondary improvement v1–v4、trade economics 與 entry edge decomposition 的程式及報告。

**沒有證據足以宣告整條 S4 研究失效；也沒有證據足以認證其為未污染、符合實盤語義的樣本外績效。**主要新增發現建議列為 M22–M25，仍待主導 Agent 覆核。

未修改檔案、未再委派、未執行訓練或歷史評估；未讀取任何資料檔內容，也未對資料檔計算雜湊。以下 `R/` 代表 `training_runs/`。

**一、共用評估器與 M1–M21 對照**

主要呼叫鏈如下：

| 路徑 | 使用範圍 | 證據 |
|---|---|---|
| C1 standalone 標籤 → chronological folds → secondary 訓練 | discovery、confirmation、手動重訓、improvement | `gold_gemini_execution_aligned_label_v1.py:334`；`R/20260913T141817Z_gemini_cftc_gold_cot_b0_b1_v1/training_script.py:261` |
| B0／secondary 聯集 → S5 continuous simulation | discovery、confirmation、improvement v1–v4 | `gold_independent_secondary_classifier_v1.py:217`；`gold_secondary_s4_confirmation_v1.py:277`；`gold_s4_secondary_improvement_v2.py:81` |
| 固定 787 筆 accepted entries → 自訂出場路徑 | trade economics | `gold_s4_trade_economics_v1.py:17`；`gold_s4_trade_economics_path_audit.py:6` |
| 固定 ledger＋進場特徵快照 → 分桶統計 | entry edge decomposition | `gold_s4_entry_edge_decomposition_v1.py:46`；`gold_s4_entry_edge_feature_inventory_v1.py:66` |

| 機制 | 本批判定與證據 |
|---|---|
| M1 提早釋放出場棒 | **未發現相同機制。**S5 先處理 OPEN timeout，才允許同時刻進場；盤中出場後直接結束該列。`gold_gemini_execution_semantics_v1.py:765、797、812、820`。economics 亦區分 OPEN 與盤中出場：`gold_s4_trade_economics_path_audit.py:15`。 |
| M2 整組特徵額外 shift | **沿用歷史 lag 管線。**`drl_trading_v2.py:138`。不能因此宣告前視；與目前實盤的完整差異未重新量化。 |
| M3 HTF 額外延遲 | **沿用 HTF shift 再全組 shift。**`drl_trading_v2.py:133、138`。 |
| M4 列數 timeout | **主要 S5 路徑不適用。**S5 按經過分鐘；economics 同樣按 timestamp。`gold_gemini_execution_semantics_v1.py:766`；`gold_s4_trade_economics_path_audit.py:72`。C1 有 90-row 搜尋上限，但 timeout 判斷本身按分鐘：`gold_gemini_execution_aligned_label_v1.py:361、368`。 |
| M5 「再加 10 點」誤稱 | 實際 nominal extra=5、stress extra=10，差額為 5；本批文件明列兩者，**未發現相同誤稱**。`README_GOLD_S4_TRADE_ECONOMICS_V1.md:65`。 |
| M6 close-only／訊號改變才進場 | **S5 不適用。**使用 HIGH/LOW、OPEN entry、barwise signal。`gold_gemini_execution_semantics_v1.py:93、706、798、814`。 |
| M7 validation 結果跨界選參 | 外層有 C1 與 legacy maturity purge；內層另見 M22。`gold_s4_secondary_improvement_v2_support.py:154`；`gold_s4_v4_label_definitions.py:44`。 |
| M8 先篩未成熟結果 | 上游 score cohort 確實用 `mature` 篩選：`R/20260913T141817Z_gemini_cftc_gold_cot_b0_b1_v1/training_script.py:283`。**歷史 score 是否因此刪除原可交易列，尚未查證。**不能直接套成已發生的持倉錯算。 |
| M9 gap 穿 SL 仍按 barrier 成交 | **確認存在且傳播。**C1、S5、economics 都按 barrier 價。`gold_gemini_execution_aligned_label_v1.py:381–388`；`gold_gemini_execution_semantics_v1.py:818`；`gold_s4_trade_economics_path_audit.py:83`。 |
| M10 bar SPREAD 當成交時 spread | **確認沿用此近似。**當列 SPREAD 用於進場 gate 與成本；缺失／非正值用 30 點。`gold_gemini_execution_semantics_v1.py:407、608、697`。實質影響未量化。 |
| M11 RL reward／purge | **不適用所追查的 S4 路徑。**使用 C1 標籤不等於執行 RL reward。 |
| M12 隨機對照缺持倉限制 | 未見該月配對隨機評估器進入本批主要路徑。 |
| M13 meta 標籤跨 test | **外層有反證。**同時要求 train、C1 maturity、legacy maturity 早於 fold start。`gold_s4_secondary_improvement_v2_support.py:155`。 |
| M14 evaluated outcomes 選候選 | **有開發期選擇。**v1–v4 使用已評估 folds 排候選，不能再當新的 untouched 證據。`gold_s4_secondary_improvement_v1.py:244`；`gold_s4_secondary_improvement_v2.py:159–166`。報告已有 development 限定。 |
| M15 樣本內分數作獨立驗證 | B0 train 分數確為樣本內路由值，原報告已揭露；內部切分的依賴另見 M22。`gold_independent_secondary_classifier_v1.py:287`；`R/20260915T151723Z_gold_independent_secondary_classifier_v1/report.md:5`。 |
| M16 regime builder 再 shift ATR | 未見呼叫該 meta-regime builder；不能直接傳播此缺陷。 |
| M17 分段重置／強平 | S4 主路徑先串接三個 score folds，再跑一次 S5，**不是逐 fold 重置**。`gold_s4_secondary_improvement_v2.py:87–103`。最終 cohort 尾端仍強平：`gold_gemini_execution_semantics_v1.py:873`。 |
| M18 DD 定義 | S4 主要報的是累積 R 的已實現 drawdown，不能當 account equity／浮虧 DD。`gold_s4_secondary_improvement_v2.py:74–78`。不宜直接套用舊百分比 DD 公式指控。 |
| M19 全日 top-K 前視 | **未發現相同路徑。**09-14 ranking 先查歷史分布，之後才加入當前 timestamp batch；episode 也先發布 prior anchor。`gold_score_ranking_v1.py:143–147`；`gold_anchored_episode_expansion_v1.py:133–137`。 |
| M20 ledger 切片外出場 | 本批主體直接跑串接的價格路徑，不使用 Gen16 offset ledger；無相同越界寫帳路徑。跨 fold 交易仍須保持成熟度與模型邊界，不能把按進場時間分組誤稱完全獨立 folds。 |
| M21 沿用舊 cutoff | availability 沒有把舊 cutoff 改寫成乾淨起點；其 safe start／完整區間維持未知。`audit_gold_s4_untouched_availability_v1.py:665–685`。 |

**二、新機制：建議 M22–M25**

**M22：內部 fit／calibration／development 切分，沒有同步隔離 B0 路由模型的訓練範圍。**

證據鏈：

1. B0 使用整段外層 training window 的 C1 target 擬合：  
   `R/20260913T141817Z_gemini_cftc_gold_cot_b0_b1_v1/training_script.py:373–381`。
2. 再以該模型對同一 training window 產生 `b0_train`：  
   `gold_independent_secondary_classifier_v1.py:287–293`。
3. 內部分割先用 `b0_train < .75` 決定樣本資格，再切 fit／cal／dev：  
   `gold_s4_secondary_improvement_v2_support.py:112–116`；  
   `gold_s4_v4_label_definitions.py:57–62`。
4. validator 重建相同 membership，沒有要求路由模型必須早於內部 cutoff：  
   `validate_gold_s4_secondary_improvement_v3_run.py:85–103`；  
   `validate_gold_s4_secondary_improvement_v4_label_objective_run.py:122–134`。

因此，內部 dev／cal 的結果可能透過 B0 擬合，影響較早 fit 樣本是否被選入。**僅有 secondary label maturity purge，不能證明整個內部管線獨立。**

影響範圍：

- v1：`F3_PLATT`。
- v2：`B_PLATT`、`B_ISOTONIC`。
- v3：`CAL_PLATT`、`CAL_ISOTONIC`。
- v4：重新訓練且使用內部 development 選門檻的候選。
- discovery／confirmation 的原始樣本內路由已揭露；不能據此宣告它們的外層 score 洩漏。

合成檢查確認：`partitions()` 接受沒有路由訓練時間證明的 `b0_train`；只改一筆路由分數，fit membership 即改變。**這證明驗證缺口，未量化歷史資料的實際敏感度。**

判定：內部獨立性的充分保證失效；候選數字**可能受影響**。未確認外層 score outcome 洩入訓練。

**M23：未確認的 broker naive clock 被標成 actual UTC，並用於 UTC 分桶及台灣日損邊界。**

- 原文件明說未解決歷史 UTC 映射：  
  `README_GOLD_MANUAL_S4_SECONDARY_RETRAIN_V1.md:23–30`。
- 評估使用 `offset_hours=0`：  
  `gold_s4_secondary_improvement_v2.py:92`。
- `decision_time_actual_utc` 直接由 API clock 減 offset 得到：  
  `gold_gemini_execution_semantics_v1.py:418`。
- 日損 guard 將該時間視為 UTC 再加八小時：  
  `gold_gemini_execution_semantics_v1.py:720–727`。
- decomposition 接受 naive timestamp，直接按其 hour／weekday 分桶：  
  `gold_s4_entry_edge_decomposition_v1_support.py:199–202`。
- manifest 又標示 `timezone="UTC"`：  
  `gold_s4_trade_economics_v1.py:104`；`certify_gold_s4_entry_edge_decomposition_v1.py:55`。

合成檢查：naive `08:30` 被放進 08 時桶；假設其為 UTC+3，正確 UTC `05:30` 會進 04 時桶。**UTC+3 僅為反例假設，未認定實際歷史 offset。**

判定：UTC／台灣日界的解釋**可能受影響**；真實 offset、DST 與受影響交易數**尚未查證**。相同 broker clock 下的重現一致性不能補足 UTC provenance。

**M24：availability 工具缺少受保護資料的讀取阻擋。**

這與它保守的 untouched 結論是不同問題：

- 遞迴排除清單只有 Git、環境、cache 等目錄：  
  `audit_gold_s4_untouched_availability_v1.py:50、361–368`。
- 文字檔篩選依副檔名及 model 名稱，沒有 protected／unseen 路徑檢查：  
  `audit_gold_s4_untouched_availability_v1.py:371–386`。
- 原始 CSV 會被讀取；其他部分資料檔也會讀 bytes 計算 SHA：  
  `audit_gold_s4_untouched_availability_v1.py:609–623`。
- audit hook 限制寫入、網路、subprocess，**沒有封鎖上述讀取**：  
  `audit_gold_s4_untouched_availability_v1.py:203–219`。

只用虛構路徑測試，`research_text()` 接受：

- `future_holdout/gold_s4_v4/protected.json`
- `frozen_unseen/untouched.txt`

沒有存取這些路徑。

判定：**不能在本次限制下直接執行完整 availability audit。**既往是否真的讀過受保護資料、是否造成污染，均**尚未查證**；不能從程式存在推定執行事實。

**M25：研究 gate 可在負期望下給出 TARGET，且候選排序優先 WR。**

此項是**結論語義與現行政策差異，不是直接前視**。

- v2 safety 允許 PF≥0.8、負 Mean-R、stress PF≥0.75：  
  `gold_s4_secondary_improvement_v2_support.py:65–76`。
- 排序先 WR，再 trades/day：  
  `gold_s4_secondary_improvement_v2_support.py:85–88`。
- v1、v3、v4 有相同類型：  
  `gold_s4_secondary_improvement_logic_v1.py:20–55`；  
  `gold_s4_secondary_improvement_v3_support.py:122–145`；  
  `gold_s4_secondary_improvement_v4_label_objective_support.py:117–145`。

合成輸入 WR=61%、TPD=0.6、PF=0.9、Mean-R=−0.05、PnL=−30R、stress PF=0.8，v2 回傳：

` safety_pass=True / interesting=True / gate=TARGET `

因此，**INTERESTING／STRONG／TARGET 不能解讀為通過目前經濟與品質門檻**。歷史報告若只是依舊研究定義貼標籤，不能追溯改稱數字錯誤。trade economics 已另要求正 PF／Mean-R／PnL，不能整批套用此缺口：`gold_s4_trade_economics_v1_support.py:176–183`。

**三、逐檔對照**

| 程式 | 主要證據與判定 |
|---|---|
| `approve_gold_manual_s4_training_v1.py` | `:23–43、84–90`：核對 certification seal、來源及 USER ownership；核准的是工作流程，沒有證明資料未見。 |
| `audit_gold_s4_untouched_availability_v1.py` | `:665–725`：保守阻擋 readiness；`:361–386、609–623`：M24 讀取範圍缺口。 |
| `certify_gold_s4_secondary_improvement_v2.py` | `:60–96`：明限靜態／合成測試，不能作歷史績效或 untouched 證明。 |
| `certify_gold_s4_secondary_improvement_v3.py` | `:60–96`：同上；23 個預定配置。 |
| `certify_gold_s4_secondary_improvement_v4_label_objective.py` | `:61–98`：同上；label／objective infrastructure certification。 |
| `certify_gold_s4_trade_economics_v1.py` | `:89–97`：明列 787 固定進場、22 配置、gap 限制及未執行真實研究。 |
| `certify_gold_s4_entry_edge_decomposition_v1.py` | `:101–125`：PASS 是 fixture／schema／seal 檢查；真實 missingness 留待 USER runtime。 |
| `gold_manual_s4_secondary_retrain_v1.py` | `:49–114`：重建 frozen folds、B0 路由及固定 S4；沒有建立新 untouched test。 |
| `gold_manual_s4_train_validate_v1.py` | `:39–58、98–119`：驗證 exact run；latest discovery 僅供顯示。 |
| `gold_manual_s4_training_data_v1.py` | `:37–75`：SHA／schema／cutoff／列檢查；資料身分一致不代表未見。 |
| `gold_manual_s4_training_output_adapter_v1.py` | `:17–51`：run-local 模型；末 fold 僅是歷史模型身分，明確禁止 production overwrite。 |
| `gold_s4_secondary_improvement_launcher_v1.py` | `:9–29`：核對 committed approval 與 certificate。 |
| `gold_s4_secondary_improvement_logic_v1.py` | `:20–55`：M25；`:80–88`：secondary fit maturity purge，未隔離 B0 路由來源。 |
| `gold_s4_secondary_improvement_v1.py` | `:69–94、149–157、229–249`：S5；stage1 篩選後才做 stage2；全部屬開發選擇。 |
| `gold_s4_secondary_improvement_v2.py` | `:18–63、81–110`：模型／校準＋連續 S5；校準候選有 M22。 |
| `gold_s4_secondary_improvement_v2_support.py` | `:65–94、109–120、154–157`：M25、內切路由缺口、外層 maturity purge。 |
| `gold_s4_secondary_improvement_v2_launcher.py` | `:16–57、60–74`：USER session、一次性 run-bound validator permit；ready 是流程 readiness。 |
| `gold_s4_secondary_improvement_v3.py` | `:81–110、113–130`：S5；control 重用 reference models。 |
| `gold_s4_secondary_improvement_v3_support.py` | `:68–87、122–178`：逐列衍生特徵；M22／M25。 |
| `gold_s4_secondary_improvement_v3_launcher.py` | `:16–75`：USER session、approval、permit；不認證未見資料。 |
| `gold_s4_secondary_improvement_v4_label_objective.py` | `:18–68`：fit／cal／dev 後選門檻；M22。`:138–193`：外層選候選仍是 development。 |
| `gold_s4_secondary_improvement_v4_label_objective_support.py` | `:117–162、209–212`：M25、內部切分與外層 maturity purge。 |
| `gold_s4_secondary_improvement_v4_label_objective_launcher.py` | `:16–75`：手動執行與 run-bound permit。 |
| `gold_s4_v4_label_definitions.py` | `:4–29、44–84`：五種明確 label；dev-only threshold selection；B0 membership 有 M22。 |
| `gold_s4_v4_label_pipeline_audit.py` | `:9–24、46–59`：核對來源 hash、重建 C1 target／maturity；feature cutoff 採保守指定值，非逐欄實測發布時間。 |
| `gold_s4_v2_event_chain_repair_v1.py` | `:58–110`：修正 reference payload wrapper 判定；事件雜湊鏈不能證明研究資料未被看過。 |
| `gold_s4_trade_economics_v1.py` | `:17–57、101–109`：固定 entries；衝突整體 FAIL；不宣稱新 untouched test。 |
| `gold_s4_trade_economics_v1_support.py` | `:52–82、168–203`：固定進場重播及經濟 gate；M23 時鐘假設。 |
| `gold_s4_trade_economics_path_audit.py` | `:15–24、75–100、107–115`：持倉／冷卻檢查；stop 下根才生效；M9、M10 成本近似。 |
| `gold_s4_trade_economics_v1_launcher.py` | `:16–75`：USER session／approval／permit。 |
| `gold_s4_entry_edge_decomposition_v1.py` | `:23–62`：固定分桶、保存完整表、沒有選 production filter。 |
| `gold_s4_entry_edge_decomposition_v1_support.py` | `:101–127、194–290`：ledger identity、分桶與探索性排名；M23；排名不能升格獨立驗證。 |
| `gold_s4_entry_edge_feature_inventory_v1.py` | `:7–47、66–107`：禁用 outcome 作 grouping；model probability 是 secondary score，不能當所有 accepted entries 的統一置信度。 |
| `gold_s4_entry_edge_decomposition_v1_launcher.py` | `:60–77`：核對 approval／certification；不檢驗歷史 UTC 或 untouched 狀態。 |

**四、結論、候選與 certification 的追溯**

以下「可重算」均指技術上可設計重算；**本批沒有確認資料仍完整可用，也沒有執行重算**。任何正式重算仍須另立 run，由 USER 啟動。

| 研究／程式版本 | 分類與受影響結果 | 問題機制 | 實質影響 | 能否重算 | 修正後研究價值 | 是否需新 OOS |
|---|---|---|---|---|---|---|
| 09-14 score ranking；commit `71fc6d8` | **可能受影響**：13 個配置的數字與「family CLOSED」 | M9、M10、M23；沿用已看過區間 | 未量化；未確認原 FAIL 翻轉 | 有條件；manifest 明列 raw snapshot 未保留 | 可保留為受限候選集合的開發比較 | 若重新主張可交易改善，需要 |
| 09-14 anchored expansion；`f6e420c` | **可能受影響**：9 個配置及 CLOSED 結論 | 同上；**M19 不適用** | 未量化 | 有條件 | causal episode 設計仍可研究 | 同上 |
| 09-15 discovery；`53eaa02` | **可能受影響**：S1–S4 數字及 S4 INTERESTING | M9、M10、M23；M25 解釋限制 | 未量化 | 有條件 | residual specialist 假設仍可保留 | 需要 |
| 09-19 confirmation；`d38faea` | **可能受影響**：SUPPORTIVE 數字；**確認不受影響**：其 development-only 定位 | 繼承執行／成本／時鐘；重複同區間 | 未量化 | 有條件 | 可保留歷史穩健性診斷 | 若作確認性證據，需要 |
| 09-28 兩次 manual reproduction | **可能受影響**：743 筆、WR 56.66%、PF 0.8271；重現成功不等於語義正確 | 繼承 discovery | 未量化 | exact-reproduction 流程已存在；資料現況未驗 | 重現／provenance 有價值 | 重現本身不需；策略效力主張需要 |
| improvement v1；`0ff7c3b` | **可能受影響**：F5 768 筆、WR 57.03%、PF 0.8436 | M9、M10、M23、M25；F3 校準另有 M22 | 未量化；原本仍負期望 | 有條件；原 manifest 未完成，須連修復證據追溯 | 可作 ablation 診斷 | 需要 |
| v1 source-binding repair | **確認不受影響，限 CRLF／LF 診斷**；其重驗 PASS 不認證實盤／未見 | byte representation 修復與策略語義分開 | 修復報告未宣稱改績效 | 可做來源／metadata 重驗；本批未執行 | 有 provenance 價值 | 修復本身不需 |
| improvement v2；`dd60320` | **可能受影響**：27 配置、A_NO_LONG_HTF 787 筆／PF 0.8522／INTERESTING | M9、M10、M23、M25；校準候選 M22 | 未量化；selected 仍負期望 | 有條件；需保留原 abort＋amendment 關係 | 有特徵消融價值 | 需要 |
| v2 event-chain repair | **確認不受影響，限 payload wrapper 錯配診斷**；有效 PASS 範圍仍受上述限制 | chain integrity 不涵蓋資料未見／成交真實性 | 無證據顯示修復改變候選數字 | 可重驗 metadata；未執行 | 有 provenance 價值 | 修復本身不需 |
| improvement v3；`a0f1c6a` | **可能受影響**：23 配置、NO_IMPROVEMENT_FOUND | M9、M10、M23、M25；CAL 候選 M22 | 未量化；不能斷言修正後仍無改善 | 有條件 | 可保留預定假設的失敗紀錄 | 若產生新效力主張，需要 |
| improvement v4；`f54f422` | **可能受影響**：8 配置、NO_IMPROVEMENT_FOUND | M22；繼承 M9、M10、M23、M25 | 未量化 | 須先修正／驗證路由與內切設計 | label／objective 比較仍有價值 | 需要 |
| trade economics；`79b279f` | **可能受影響**：22 配置、NO_POSITIVE_EXPECTANCY_FOUND | M9、M10、M23；條件於原 accepted entries | 未量化；不能外推成所有出場策略無效 | 有條件，須保留固定進場研究邊界 | 固定 cohort 的經濟診斷仍有價值 | 若提出完整策略，需要 |
| entry edge decomposition | **尚未查證真實分桶結果**；**確認不受影響，限禁止 outcome grouping 的設計** | 繼承 cohort／成本；UTC 桶 M23 | 未找到本次範圍內 real decomposition run | 程式已具備，資料可用性未驗 | 描述性研究有價值；選出的 filter 必須另驗 | filter 效力需要 |

主要歷史證據位置：

- 09-14 family CLOSED：`TRAINING_RUNS.md:37–38`。
- 09-15 明列樣本內路由、development only：  
  `R/20260915T151723Z_gold_independent_secondary_classifier_v1/report.md:3–5、1052`。
- 09-19 明說重訓不創造 untouched evidence：  
  `R/20260919T124853Z_gold_secondary_s4_confirmation_v1/report.md:3–4、3403–3420`。
- v1 F5 與原 validator FAIL：  
  `R/20260929T131155Z_gold_s4_secondary_improvement_v1/report.md:31–56`。
- v1 修復：  
  `R/20260929T160233Z_gold_s4_source_binding_validator_repair_v1/report.md:5–9、22–24`。
- v2 原 FAIL 與修復後 787 筆：  
  `R/20261003T172302Z_gold_s4_secondary_improvement_v2/report.md:3–23`；  
  `R/20261003T184515Z_gold_s4_v2_event_chain_validator_repair_v1/report.md:5–9、49–61`。
- v3、v4：各自 `report.md:3–22`。
- economics：`R/20261005T163507Z_gold_s4_trade_economics_v1/report.md:4–20`。

候選涵蓋範圍：

| 研究 | 本批涵蓋的候選集合 | 逐候選限制 |
|---|---|---|
| 09-14 ranking | A0；A1 的 1D／3D／5D×P95／P97；A2 SESSION P95／P97；A3 F065／F070×P95／P97，共13個 | 清單見該 run `manifest.json:101–175`；歷史數字未重算 |
| 09-14 anchored | A0；E1–E4；C1–C4，共9個 | 該 run `manifest.json:101–151` |
| discovery | A0、S1 P060、S2 P065、S3 P070、S4 P075 | 該 run `manifest.json:167–185` |
| confirmation | A0、S4_CONFIRMATION | 該 run `manifest.json:167–177` |
| improvement v1 | F0；F1 depth3／depth5／regularized；F2 pos090／110；F3 PLATT；F4 T700／725／775／800；F5 三個消融；F6 normalized／alignment，共16個 | `gold_s4_secondary_improvement_config_v1.json:89–1115`；各候選實際 stage 與數字未逐筆驗證 |
| improvement v2 | F5_CONTROL；A 八個消融；B 兩個校準；C 四個權重；D 八個容量／正則／抽樣；E 四個衍生特徵，共27個 | `gold_s4_secondary_improvement_v2_search_space.json:51–1749`；selected 有修復報告，其餘逐候選數字未驗證 |
| improvement v3 | control；H五個；HC四個；T六個；CAL兩個；W兩個；X三個，共23個 | `gold_s4_secondary_improvement_v3_search_space.json:6–1400`；後段 C_NONE／C_POS 是舊結果引用，不是新增候選 |
| improvement v4 | control；L0 RAW；L1 .25／.50 RAW；L2 −.25／−.50 RAW；L0 ISO；L1 .25 ISO，共8個 | 該 run `manifest.json:136` 起；各自修正後效益尚未查證 |
| economics | E0；SL三個；TP五個；RR三個；TIME四個；BE兩個；TRAIL兩個；NO_PROGRESS兩個，共22個 | `gold_s4_trade_economics_v1.py:60–98`；未讀 candidate ledger，不能判每個配置的衝突／績效 |

Certification 另外逐項分類：

| Certification／紀錄 | 分類 |
|---|---|
| 09-27 manual retrain workflow PASS | **確認不受影響，限 infrastructure-only 定位**。`R/20260927T173244Z_gold_manual_s4_secondary_retrain_workflow_v1/report.md:3–11`。 |
| 09-28 one-click PASS | **確認不受影響，限合成 orchestration／exact-run handoff**。`R/20260928T131905Z_gold_manual_s4_train_validate_oneclick_v1/report.md:3–7`。 |
| 09-29 improvement workflow PASS | **確認不受影響，限 source／synthetic certification**。`TRAINING_RUNS.md:64`。 |
| v2、v3 infrastructure PASS | **確認不受影響，限其明示的靜態／合成範圍**；不能排除 M22 或認證歷史效果。兩者 `report.md:5–9`。 |
| v4 第一次 infrastructure abort | **確認不受影響，限未跑測試的失敗紀錄**。缺 README 檔名：`R/20261004T151913Z_gold_s4_secondary_improvement_v4_label_objective_infrastructure/report.md:3`。 |
| v4 第二次 infrastructure PASS | **確認不受影響，限靜態／合成範圍**。`R/20261004T152035Z_gold_s4_secondary_improvement_v4_label_objective_infrastructure/report.md:5–9`。 |
| economics infrastructure PASS | **確認不受影響，限固定進場與 fixture 認證**；報告已揭露 gap 限制。`R/20261005T145918Z_gold_s4_trade_economics_v1_infrastructure/report.md:5`。 |
| 兩次 decomposition infrastructure PASS | **確認不受影響，限 schema／seal／synthetic 認證**；真實 missingness／分桶結果仍未驗。兩者 `report.md:5`。 |
| availability 的「沒有污染紀錄即可 READY」 | **程式沒有此判定，確認不受此指控影響**。但有 M24；真實執行與輸出尚未查證。 |

09-14 兩次 early abort 的 report 仍顯示 `in_progress`，registry／manifest 則記錄 aborted，不能當已完成研究：`TRAINING_RUNS.md:35–36`。本次列出的 run 目錄中未找到 09-16～09-18 獨立執行紀錄；這幾天是否另有未登錄決策或資料查看，**尚未查證**。

**五、三項特別檢查的結論**

**Certification／availability 是否保證沒看過資料：沒有。**

certification 證明的是受限測試與來源綁定。availability 更明確承認無法排除人工或 repo 外查看，並固定留下零個已認證日、未知 safe interval：

- `audit_gold_s4_untouched_availability_v1.py:665–685`
- `audit_gold_s4_untouched_availability_v1.py:713–725`

因此，把這些 PASS／approval／ready 解讀成「資料確實未見」的主張**已確認失效**；本批沒有證據顯示原報告作了這種擴張主張。

**標籤與執行語義：核心 C1 有一致證據，但不能宣告全部實盤一致。**

C1 與 S5 都採 OPEN entry、入場棒 HIGH/LOW、同棒 stop-first、90 wall-clock timeout、spread＋extra costs。C1 函式與原封存快照的 AST 相同；合成 timeout 的 C1／economics net-R 一致。

仍有以下邊界：

- C1 是 standalone outcome，沒有 portfolio occupancy／risk guard：`gold_gemini_execution_aligned_label_v1.py:335`。
- C1 尾端未成熟列與 S5 cohort-end 強平的處理不同；歷史影響未查。
- v4 L2 是容許小虧的目標，不是 positive-trade WR；公式有清楚區分：`gold_s4_v4_label_definitions.py:4–9`。
- M9、M10 與 M23 未解決，不能認證 live-fill／真實日界一致。

**已看過區間選參卻稱 OOS：已確認重複開發使用，未找到重新宣稱 untouched 的證據。**

confirmation 明說同窗 fresh fits 不創造 untouched evidence；v2–v4 也標明 historical development。**外層模型分數 past-only，不會讓事後候選選擇重新取得獨立性。**若把選出的 F5／A_NO_LONG_HTF 或後續結果稱為新的 untouched OOS，該解讀失效；作者是否另有未保留的選參決策，尚未查證。

**六、驗證與摘要**

本次使用 `.venv`，僅以 AST 擷取函式餵入合成輸入，未 import 專案研究模組。完成：

- 34 支指定程式 AST 解析。
- ranking、episode 的未來列前綴不變測試。
- M22 membership 驗證缺口。
- M23 naive UTC 分桶反例。
- M24 虛構受保護路徑篩選反例。
- M9 gap barrier fill。
- wall-clock timeout、C1／economics 合成一致性。
- M25 負期望仍回傳 TARGET 的反例。

| 分類 | 本批摘要 |
|---|---|
| **已確認失效** | 以 certification／來源一致／事件鏈 PASS 證明資料未見或全面無前視的充分性；將舊研究 TARGET 解讀成通過目前經濟門檻；將事後選出的候選視為新 untouched OOS。 |
| **可能受影響** | S4 候選數字、排名與比較：M9、M10、M23；內部校準／dev 選門檻另有 M22。 |
| **確認不受影響** | 限所列機制：09-14 ranking／episode 沒有 M19；S5 沒有 M1 同型錯誤；報告明示 development-only；靜態 certification 的限定範圍。 |
| **尚未查證** | 歷史實質變動筆數、修正後 WR／PF／排名、真正 UTC／DST、score maturity 篩選影響、availability 是否曾讀保護資料、逐候選實際受影響程度，以及真實 decomposition 結果。 |

未重跑歷史績效或完整 validator；不能判定修正後原有 FAIL、INTERESTING、SUPPORTIVE 或 NO_IMPROVEMENT_FOUND 是否改變。上述新增機制與分類均供另一位 Agent 覆核，尚未更新追蹤表或帳本。

