本批完成 **21 支 Generation 程式的唯讀盤點**。主要新增發現是：**全日排序選交易具有前視、預先計算的交易結果可跨出評估切片，以及舊 forward cutoff 會被直接沿用。**

以下為供主導 Agent 覆核的判定；未修改追蹤表、帳本或任何檔案，未讀取 future_holdout／受保護資料，未執行訓練或歷史策略評估，未再委派。

**一、共用評估器與 M1–M18 對照**

本批有兩種主要執行路徑：

| 路徑 | 使用範圍 | 證據 |
|---|---|---|
| `evaluate_frame → evaluate → simulate_barrier → summarize` | Gen8、10–14 | `gold_regime_experts_walk_forward.py:168–179`；Gen13 自訂 wrapper 見 `gold_generation13_directional_exits.py:433–454` |
| 預先建立 first-touch reward／exit offset，再由 `execute_entries()` 排序及限制持倉 | Gen15–19；Gen20–21 繼承其交易集合 | `gold_generation15_signal_mining.py:380–431`、`gold_generation16_independent_families.py:634–677` |
| 固定 Gen17 cohort 後篩選／評分 | Gen20–21 | `gold_generation20_direct_net_edge.py:414–446`、`gold_generation21_new_information.py:380–408` |

`gold_event_rank_walk_forward.py`、`gold_long_ensemble_walk_forward.py`、`gold_long_full_history_walk_forward.py` 未出現在本批 Generation 及已追查共用模組的 import／呼叫鏈，故未擴大稽核它們的獨立研究流程。README 亦將 event-rank 列為 Gen7：`README.md:176`。

| 既有機制 | 本批判定與證據 |
|---|---|
| M1 提前釋放出場棒 | **未發現相同機制。**舊引擎進場／持倉分支互斥；ledger 使用 `index + exit_offset + 1`。`barrier_classifier_strategy.py:496、570`；`gold_generation16_independent_families.py:677`。 |
| M2 整組特徵額外 shift | **繼承此對齊方式。**歷史／近期分別見 `drl_trading_v2.py:138`、`gold_recent_walk_forward.py:145`；未重新量化相對實盤差距。 |
| M3 HTF 額外延遲 | **繼承相同型態。**HTF 先 shift，整組再 shift：`drl_trading_v2.py:133–138`、`gold_recent_walk_forward.py:134–145`。 |
| M4 列數 timeout | **存在。**引擎按 `hold_ticks`；標籤與 offset 也按列。`barrier_classifier_strategy.py:571、607、95–125`。90 列不能保證等於 90 分鐘。 |
| M5 壓力成本增量誤稱 | **未發現同一誤稱。**本批通常明列 base extra 5、stress extra 10，實際增量為 5；例如 `gold_generation19_cost_aware.py:34–35`、`gold_generation19_transaction_cost_audit.md:11–14`。 |
| M6 close-only／訊號改變才進場 | **須拆開。**Gen8、10–14 wrapper 有傳 HIGH/LOW，不能套用 close-only 指控；但引擎仍要求訊號改變。`gold_regime_experts_walk_forward.py:178–179`；`barrier_classifier_strategy.py:497`。Gen15 後另用 ledger。 |
| M7 validation 結果跨入下一區間 | **舊引擎分段末強平，無相同交易切片路徑；ledger 有新增跨界風險，列 M20。**`barrier_classifier_strategy.py:685–706`。 |
| M8 先跳過未成熟交易再處理持倉 | **ledger 有類似篩除。**`gold_generation16_independent_families.py:655–658`；歷史是否實際跳過未結束持倉，尚未查證。另見 M20。 |
| M9 gap 穿 SL 仍按 barrier 成交 | **存在相同近似。**引擎固定按 stop price；標籤固定給 `−stop_loss`。`barrier_classifier_strategy.py:590–592、113`。 |
| M10 bar SPREAD 代替成交 spread | Gen8–18 主要固定 spread；Gen19–21 改用 bar SPREAD／fallback。`gold_generation19_cost_aware.py:61–66`。它仍不能證明精確成交點差；本批按 close 進場，不能直接套成「開盤即知」的同一指控。 |
| M11 RL reward／RL purge | **不適用本批執行路徑。**使用 first-touch reward 不等於執行 RL 環境。`gold_generation8_residual_walk_forward.py:219–244`。 |
| M12 隨機對照未套部位占用 | **不適用。**本批沒有該月配對隨機對照。 |
| M13 meta 訓練標籤跨 test | **未發現相同未 purge 路徑。**Gen8、10 有 horizon purge；Gen16、17、20 有 exact label-end purge。`gold_generation8_residual_walk_forward.py:372–390`；`gold_generation10_adaptive_portfolio.py:364–377`；`gold_generation16_independent_families.py:375–387`；`gold_generation20_direct_net_edge.py:169–180`。 |
| M14 test／holdout 參與選擇 | **2018–2024 確實用來選候選，屬 development selection。**例如 `gold_generation11_execution_aligned.py:484–506`。未發現該檔再按 2025 holdout 排候選；但反覆使用的 holdout 不再獨立。 |
| M15 樣本內預測作 validation | **未發現同一 meta 路徑。**Gen10 先產生年度 OOF，再依 cutoff 訓練 meta：`gold_generation10_adaptive_portfolio.py:277–297、359–400`。模型分數 OOF 不代表後續交易選擇必然因果安全，見 M19。 |
| M16 原 ATR 被再次整欄 shift | **未發現本批額外套用該 regime builder。**Gen17 新增欄位使用獨立名稱，例如 `gold_generation17_cross_regime.py:179–183`。 |
| M17 分段重置／強平 | Gen8、10–14 繼承強平與重置；Gen15 後每次 ledger 執行亦重置 `free_index`。`gold_generation16_independent_families.py:646`。跨段交易另見 M20。 |
| M18 DD 定義 | Gen8、10–14 繼承原 `summarize`；**Gen15 後已改用峰值分母**，不可整項照搬，但仍只有已實現 balance。`gold_generation15_signal_mining.py:472–481`、`gold_generation16_independent_families.py:701–710`。 |

另有一項重要反證：Gen12–14 的內部事件分割不能僅因沒有明寫 purge 就判洩漏。事件先經 `sequential_event_indices()`，下一筆必須晚於前筆出場；其後才切 fit／calibration。證據：`gold_generation12_executable_events.py:80–110、172–174`、`gold_generation13_directional_exits.py:244–252`、`gold_generation14_precision_frequency.py:165–182`。

**二、新機制：建議 M19–M21**

**M19：用當天全部訊號排名，回頭決定較早時刻的交易。**

三個實際函式都有此路徑：

| 位置 | 行為 |
|---|---|
| [gold_generation15_signal_mining.py:674](/D:/XM/數據/gold_generation15_signal_mining.py:674) | 加單候選按全日 `rank_score` 排序，再取每日前 K。 |
| [gold_generation16_independent_families.py:610](/D:/XM/數據/gold_generation16_independent_families.py:610) | 每個 expert 按全日 `priority` 排序，再取每日前 K。 |
| [gold_generation18_payoff_alignment.py:137](/D:/XM/數據/gold_generation18_payoff_alignment.py:137) | `daily_top_k()` 全日排序；`absolute_entries()` 呼叫它重建 Gen17 基準，`:155–163`。 |

**合成驗證通過：**同一天 09:00 分數 0.7、15:00 分數 0.9、K=1。三個函式只收到上午資料時都選上午；加入下午資料後，都撤掉上午、改選下午。上午決策因此依賴未來分數。

傳播範圍：

- **Gen15：**加單候選有此機制；已展示的 fallback 沒有加單，不能把該問題直接套到 fallback 數字。`gold_generation15_signal_mining.md:25、33–37`。
- **Gen16：**候選執行直接使用上述 `candidate_entries()`：`gold_generation16_independent_families.py:824–825`。
- **Gen17：**呼叫 Gen16 的候選評估，繼承全日排名：`gold_generation17_cross_regime.py:1066–1072`。
- **Gen18：**Gen17 absolute 基準重建受影響；**自身 rolling-rank 候選並非全日 top-K**，它先用歷史 reference 評分，再追加目前 block：`gold_generation18_payoff_alignment.py:218–233、845–865`。
- **Gen19：**Gen17 repriced baseline 繼承；動態候選另由 margin gate 產生，不能整批套用 M19：`gold_generation19_cost_aware.py:399–418`。
- **Gen20–21：**固定 Gen17 cohort 繼承選取來源的前視。後續模型即使 past-only，也不會讓原 cohort 變成因果可執行集合。`gold_generation20_direct_net_edge.py:414–446`、`gold_generation21_new_information.py:395–408`。

**已確認失效的是上述路徑「嚴格因果可執行」的保證。**歷史上究竟多少交易會改變、PF／WR 是否翻轉，仍屬可能受影響。

Gen16／17 validator 的 execution PASS 主要檢查 ledger 不重疊、指標一致及 first-touch，沒有驗證「加入未來資料是否改變過去選擇」：

- `gold_generation16_walk_forward_validation.py:278–287`
- `gold_generation17_walk_forward_validation.py:347–358`

因此這些 PASS 不能作為排除 M19 的證據；Gen20／21 對固定 cohort 的重算也有相同限制：`gold_generation20_walk_forward_validation.py:659–661`、`gold_generation21_walk_forward_validation.py:395–397`。

**M20：標籤先在完整資料建立，切片 ledger 卻未限制出場落在評估範圍內。**

Gen15 先對完整 history 建立 targets，再切 validation；執行器接受正值 exit offset，直接記錄 `index + exit_offset`，沒有要求其小於切片長度：

- `gold_generation15_signal_mining.py:1130–1131、1157–1165、404–431`
- [gold_generation16_independent_families.py:655](/D:/XM/數據/gold_generation16_independent_families.py:655)

**合成驗證通過：**只有 2 列的評估 frame，在 index=1 提供 exit offset=2，Gen16 執行器仍接受交易，寫出 `exit_index=3`。

這表示：

1. 評估切片可能含有切片外才揭曉的損益。
2. 下一切片重置持倉，不能直接視為連續執行。
3. Gen15 會把上一 fold 的 records 加入下一 fold 的 discovery；若存在跨界交易，下一 fold 起點便可能使用尚未成熟的結果。`gold_generation15_signal_mining.py:1186–1187`。

**機制與合成反例已確認；歷史上是否實際出現跨界交易、影響哪些候選，尚未查證。**不能僅憑這條路徑宣布歷史結論全部失效。

**M21：沿用既存 forward protocol，沒有重新確認候選凍結及區間污染狀態。**

`forward_protocol()` 只要檔案存在便直接返回；新建時也按執行時間產生 cutoff，沒有檢查候選凍結：

- [gold_generation21_new_information.py:620](/D:/XM/數據/gold_generation21_new_information.py:620)
- `gold_generation21_walk_forward_validation.py:348–356` 僅比較 cutoff 與原報告時間、pending 狀態。

現存文件仍列 `2026-09-01T02:00:00+00:00`：`gold_generation21_forward_protocol.md:3`。但目前規範已明定該 cutoff 後資料遭查看、屬污染資料，且新 cutoff 必須在候選凍結後建立：`AGENTS.md:265–275`。

所以，**今天仍把該 cutoff 當成可用 untouched gate 的主張已確認失效**。這不代表 Gen21 執行當下的 pending 描述必然錯誤；當時完整污染歷程尚未重新查證。

**三、逐檔對照**

下表 E＝共用 barrier 執行器；L15／L16＝對應 ledger 執行器；F＝固定 cohort 評分／篩選。

| 程式 | 路徑與主要證據 | 判定重點 |
|---|---|---|
| `gold_generation8_residual_walk_forward.py` | E，`:583–593` | M5 訊號時間加 5 分鐘，`:186`；訓練／校準有 purge，`:372–390`；按開發 folds 排候選，`:844–866`。 |
| `gold_generation10_adaptive_portfolio.py` | E，`:680–691` | 年度 OOF 與 meta cutoff 有限制，`:269–297、364–377`；allocator 歷史結果已退 maturity，`:581–610`。 |
| `gold_generation11_execution_aligned.py` | E，`:326–336` | 用 offset 限制品質計算持倉，`:150–156`；候選由開發 folds 選出，`:484–506`。 |
| `gold_generation12_executable_events.py` | E，`:336–343` | 事件先按持倉去重，`:80–110`；內部分割未發現相同跨界機制；開發排名，`:489–511`。 |
| `gold_generation13_directional_exits.py` | 自訂 E，`:433–454` | 有 HIGH/LOW、按 profile 距離執行；事件序列分割，`:244–252`；開發排名，`:628–650`。 |
| `gold_generation14_precision_frequency.py` | E，`:717–728` | base/meta 分開事件區間，`:174–182`；rolling 使用退 maturity 的歷史，`:488–496`；開發選參，`:906–935`。 |
| `gold_generation15_signal_mining.py` | L15，`:380–431` | 加單 M19；切片與 discovery 傳播 M20；fallback 無新增交易。 |
| `gold_generation16_independent_families.py` | L16，`:634–677` | 直接 M19，`:610–614`；M20；內部模型邊界有 exact purge，`:375–387`。 |
| `gold_generation16_walk_forward_validation.py` | ledger reconciliation，`:192–218` | 能檢查指標／占用；execution PASS 未排除 M19，`:278–287`；明列 holdout 污染，`:270–272`。 |
| `gold_generation17_cross_regime.py` | L16，`:1066–1072` | 繼承 M19；past-state 在 exit+1 才發布，`:155–178`；2025 明列 development，`:1102–1108`。 |
| `gold_generation17_walk_forward_validation.py` | reconciliation，`:235–261` | execution PASS 有 M19 缺口；明確拒絕 untouched 解讀，`:338–341`。 |
| `gold_generation18_payoff_alignment.py` | L16，`:534–536` | 自身 rolling rank 未見 M19；Gen17 基準重建有 M19，`:137–163、845–865`；繼承 M20 風險。 |
| `gold_generation18_payoff_audit.py` | 已有 ledger 統計，`:284–321` | Gen17 cohort 繼承 M19；TP-first／net-win 分開報告，`gold_generation18_payoff_audit.md:3、12、18`。 |
| `gold_generation18_walk_forward_validation.py` | ledger／boundary 審查 | 報告明列 untouched FAIL；自身候選與基準應分開判讀。`gold_generation18_walk_forward_validation.md:7–8、19–22`。 |
| `gold_generation19_cost_aware.py` | L16 後 repricing，`:219–237` | baseline 繼承 M19；動態 margin 先在過去 policy 區選擇，`:334–365、399–418`。 |
| `gold_generation19_transaction_cost_audit.py` | 固定 Gen17 ledger 重定價，`:204–255` | 不會移除 cohort 的 M19；缺失／零 spread fallback 已明示。 |
| `gold_generation19_walk_forward_validation.py` | reconciliation／boundary，`:154–178` | execution PASS 不能洗除 baseline M19；明列 contamination／multiple testing FAIL。 |
| `gold_generation20_direct_net_edge.py` | F，`:414–446` | 自身 threshold 在過去 policy 區決定，`:202–209`；固定 cohort 繼承 M19。 |
| `gold_generation20_walk_forward_validation.py` | subset／指標審查，`:635–661` | 重現 subset 不等於驗證 cohort 因果性；明列污染，`:651–653`。 |
| `gold_generation21_new_information.py` | F，`:380–408` | 固定 cohort 繼承 M19；XAG backward merge，`:296–304`；protocol 有 M21。 |
| `gold_generation21_walk_forward_validation.py` | 固定 cohort／protocol 審查，`:348–397` | execution PASS 未排除來源 M19；舊 cutoff 檢查不足以證明目前仍 untouched。 |

**四、Generation 結論、候選與重複使用資料的追溯**

帳本直接命中的是 **O-007**：`RESEARCH_MEMORY.md:18`、`research_memory/ledger.jsonl:8`。它將早期新資訊研究限定為短週期分類器附加特徵，沒有宣稱各來源在原生時間尺度都無效。未找到 Gen8–20 各自獨立的 observation 登記；以下以 Generation 報告與 README 追溯。

共用 selection folds 一直是 **2018–2020、2021–2022、2023–2024**，2025 起區間也反覆出現：`gold_regime_experts_walk_forward.py:36–41`。

| Generation／候選或主張 | 分類 | 結論與獨立性證據 |
|---|---|---|
| Gen8：`min_R=0.1 / controlled_expanded / quality_115`；recent 43 筆、PF 1.17 | **可能受影響** | 原報告 qualified=0、promotion FAIL；數值繼承執行／成本／DD 限制。`gold_generation8_residual_walk_forward.md:10–16`。 |
| Gen9 | **尚未查證** | 未找到獨立程式／報告；README 明確記錄缺口。`README.md:156`。 |
| Gen10：adaptive fallback；recent 10 筆、30% | **可能受影響** | qualified=0、FAIL；OOF meta 有程式證據，但不足以保證全部執行語義。`gold_generation10_adaptive_portfolio.md:11–17`。 |
| Gen11：top3／quality_105；recent 9 筆 | **可能受影響** | qualified=0、FAIL；不是新 untouched 資料。`gold_generation11_execution_aligned.md:7–17`。 |
| Gen12：top3／min_R −0.05；recent 51 筆 | **可能受影響** | qualified=0、PF 0.93、FAIL；內部事件不重疊是反證，不能誤判未 purge。`gold_generation12_executable_events.md:11–17`。 |
| Gen13：top4／baseline session／quality_105 | **可能受影響** | qualified=0、FAIL；directional exit 的模型與執行有明確連接，但未重算 gap／列數限制。`gold_generation13_directional_exits.md:11–17`。 |
| Gen14：target WR 0.60；recent 82 筆、PF 1.18 | **可能受影響** | 早期 folds 仍負、qualified=0、FAIL。近期有利數字不能補成獨立驗證。`gold_generation14_precision_frequency.md:7–22`。 |
| Gen15：展示 fallback 的「沒有改善」 | **確認不受影響，限 M19 加單路徑** | fallback 無 added trades，與 parent 相同；不能因其他加單候選有 M19 就否定它。其他機制影響仍待查。`gold_generation15_signal_mining.md:10–27、33–37`。 |
| Gen15：其他加單候選的績效與排名 | **可能受影響** | M19；未量化修正後結果。`gold_generation15_signal_mining.py:648–680、828–835`。 |
| Gen16：`both_trend_continuation__none__top1` | **可能受影響** | M19 直接進入候選；原本也是 diagnostic fallback、qualified=0。`gold_generation16_independent_families.md:7–21`。 |
| Gen16：「execution alignment PASS 足以排除前視」 | **已確認失效** | validator 未檢查全日排名依賴；限該保證，不等於全部數字已翻轉。`gold_generation16_walk_forward_validation.py:278–287`。 |
| Gen17：short-trend 206 筆、60.19%、PF 0.89 | **可能受影響** | 選取繼承 M19；原報告 discovery FAIL。`gold_generation17_cross_regime.md:10、16–21`。 |
| Gen17：「internal chronological PASS 涵蓋交易選擇因果性」 | **已確認失效** | 模型 past-only 與全日選交易是兩件事；validator 漏查 M19。`gold_generation17_walk_forward_validation.md:7、21`。 |
| Gen18：rank 候選全部 FAIL | **可能受影響** | 自身 rolling rank 沒有 M19 全日排序，但比較基準有；另有 M20 風險。`gold_generation18_payoff_alignment.md:7–15`。 |
| Gen18：TP-first WR 不等於 realized WR | **確認不受影響，限語義區分** | 報告明確分開兩者；不代表其歷史數值全獲認證。`gold_generation18_payoff_audit.md:3、7、12`。 |
| Gen19：Gen17 observed-cost parent PF 0.994、Mean-R −0.0024 | **可能受影響** | 固定 cohort 的成本重算沒有消除 M19；仍未合格。`gold_generation19_cost_aware.md:9`。 |
| Gen19：兩個 dynamic candidates | **可能受影響** | 自身 margin 選擇有過去資料限制；baseline 比較受 M19、成本為 bar proxy。`gold_generation19_cost_aware.md:10–25`。 |
| Gen20：四個 fixed-cohort selectors 全 FAIL | **可能受影響** | 自身 selector 未見用 evaluated outcomes 選 threshold，但 cohort 繼承 M19。`gold_generation20_direct_net_edge.md:9–13`。 |
| Gen20：沒有進行 Phase6 擴頻 | **確認不受影響，限此紀錄** | 報告明列 `Phase 6 executed: False`。`gold_generation20_direct_net_edge.md:32`。 |
| Gen21：新增 microstructure／XAG 未過資訊 gate | **可能受影響** | 判定依賴固定 Gen17 cohort；不能把它外推成所有可執行機會上的無效。`gold_generation21_new_information.md:17–22、45`。 |
| Gen21：沒有建立策略候選 | **確認不受影響，限此紀錄** | 報告明列未執行 candidate construction。`gold_generation21_new_information.md:53–55`。 |
| Gen21：舊 cutoff 現在仍能提供 untouched gate | **已確認失效** | M21；目前 AGENTS 已宣布污染。`gold_generation21_forward_protocol.md:3`、`AGENTS.md:265–275`。 |
| O-007：「早期附加特徵研究不能否定來源的原生 horizon」 | **確認不受影響，限研究範圍敘述** | `research_memory/ledger.jsonl:8`；本批未支持把短週期失敗外推到其他 horizon。 |

關於 **AGENTS §9 是否重新包裝 OOS**：

- **Gen8、10–15：**反覆使用同樣 selection folds 與名為 holdout／recent 的區間已確認。這些區間現在的「新 untouched OOS」解讀失效；但報告未直接寫出該主張時，不補造作者意圖。各代設計是否曾依前代 holdout 結果調整，完整決策歷程仍是**尚未查證**。
- **Gen16–21：**已有明確反證，不能一律指控其重新包裝。validator 主動將 holdout contamination／multiple testing 判 FAIL，Gen17 之後也明列 development／diagnostic。見 `gold_generation16_walk_forward_validation.md:15–19`、`gold_generation17_cross_regime.md:21`、`gold_generation20_direct_net_edge.md:34`、`gold_generation21_walk_forward_validation.md:18、22、35`。
- 這些報告的 **internal PASS 不等於新樣本外證據**，也沒有排除本批新發現的 M19。

**五、驗證與摘要**

使用 repository `.venv`，以 AST 擷取指定函式後僅餵入合成資料，未 import 專案模組。M19 三個函式的反例、M20 越界反例、事件序列分割反證，以及 **21 支 Generation 程式 AST 解析均通過**。

| 項目 | 第 2b 批摘要 |
|---|---|
| M19 | 全日 top-K 會使用未來分數；Gen16／17 直接受影響，Gen18–21 的部分基準／固定 cohort 繼承。 |
| M20 | ledger 可接受評估切片外才出場的交易；Gen15 discovery 還有跨 fold 傳播路徑，歷史實際影響待查。 |
| M21 | 舊 forward protocol 直接沿用；目前 2026-09-01 cutoff 已不能作 untouched gate。 |
| 已確認失效 | 指定路徑的因果安全保證、將重用區間視為新 untouched OOS 的解讀、舊 cutoff 的目前有效性。 |
| 可能受影響 | 相關候選績效、排名、基準比較及固定 cohort 的資訊增益結論。 |
| 確認不受影響 | 限定機制下的反證：Gen15 fallback 無加單、Gen18 rolling rank 非全日 top-K、TP-first／net-win 的語義區分。 |
| 尚未查證 | Gen9；歷史 M19／M20 受影響筆數；各代完整設計決策歷程；來源與不可變執行快照的一致性。 |

未重跑歷史績效，因此不判定修正後 WR、PF、排名或原有 FAIL 會如何改變。上述新增判定仍待另一位 Agent 覆核。
