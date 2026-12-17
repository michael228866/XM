本批完成根目錄 **24 支 `barrier_*.py` 的呼叫盤點**，其中 3 支依指示僅引用，第 2a 批新增檢查 21 支。全程唯讀，未讀取 future_holdout／受保護資料，未訓練、重跑歷史策略或再委派。

主要發現是 **meta 訓練標籤跨入 test、test 參與候選選擇，以及樣本內結果被用作 validation**。以下是供 Claude 覆核的判定，尚未修改追蹤表或帳本。

**一、共用評估器與 M1–M12**

實際呼叫鏈為：

`各檔 evaluate_df → barrier_classifier_strategy.evaluate → simulate_barrier → strategy_grid_search.summarize`

`barrier_backtest.py` 是呼叫端，沒有另一套回測引擎。證據：[barrier_backtest.py:23](/D:/XM/數據/barrier_backtest.py:23)、[barrier_classifier_strategy.py:742](/D:/XM/數據/barrier_classifier_strategy.py:742)、[barrier_classifier_strategy.py:708](/D:/XM/數據/barrier_classifier_strategy.py:708)。

以下矩陣適用於本批呼叫端使用的共用引擎；特徵與訓練邊界另看呼叫端。

| 機制 | 本批判定 | 證據與適用範圍 |
|---|---|---|
| M1 提前釋放出場棒 | **未發現** | 進場、持倉處理分屬 `if/else`，出場後不回頭執行當列進場。[B:496、570、661](/D:/XM/數據/barrier_classifier_strategy.py:496) |
| M2 整組特徵額外 shift | **有延遲；相對實盤差異未重新查證** | 共用資料來源對全部特徵 `shift(1)`。[drl_trading_v2.py:137–138](/D:/XM/數據/drl_trading_v2.py:137)。不能直接套用第 1 批對另一個訓練入口的全部結論。 |
| M3 HTF 額外延遲 | **存在相同型態** | HTF 先 shift、merge，全部特徵再 shift。[drl_trading_v2.py:133–138](/D:/XM/數據/drl_trading_v2.py:133)。未發現使用當根未收盤 HTF；與實盤精確差距尚未查證。 |
| M4 列數 timeout | **存在** | `hold_ticks += 1`、`hold_ticks >= max_hold`。[B:571、607](/D:/XM/數據/barrier_classifier_strategy.py:571)。cooldown、pause 也以列推進，不能當分鐘。 |
| M5 壓力成本增量誤稱 | **不可一律套用** | overlay stress 明確設定絕對 `extra_cost=5/7.5/10/12.5`，沒有聲稱各自再加於基準。[barrier_meta_overlay_stress.py:37–46](/D:/XM/數據/barrier_meta_overlay_stress.py:37) |
| M6 close-only／訊號改變才進場 | **存在，傳播至本批全部評估入口** | 本批 wrapper 均未提供 HIGH/LOW；引擎要求 `signal != prev_signal`。[B:370、497、603–608](/D:/XM/數據/barrier_classifier_strategy.py:497) |
| M7 validation 交易出場跨入 test | **未發現第 1 批的同一路徑** | 本批將 validation/test 分別傳給回測，區間末端強制平倉；不是先算全段交易結果再按進場日切片。[B:685–706](/D:/XM/數據/barrier_classifier_strategy.py:685)、[barrier_adaptive_walk_forward.py:177–186](/D:/XM/數據/barrier_adaptive_walk_forward.py:177)。meta 標籤跨界另列 M13。 |
| M8 跳過未成熟持倉 | **未發現** | 引擎逐列維持單一部位，末端強平，沒有先篩除 NaN 交易的程序。[B:496、570、685](/D:/XM/數據/barrier_classifier_strategy.py:685) |
| M9 gap 穿 SL 仍按 barrier 成交 | **可選 intrabar 分支存在；本批未啟用** | intrabar 固定按 `stop_price` 成交，[B:579–595](/D:/XM/數據/barrier_classifier_strategy.py:579)；本批 wrapper 未傳 HIGH/LOW，不能把這項缺陷直接傳播至本批報表。 |
| M10 bar SPREAD 當開盤 spread | **本批未使用此機制** | 使用固定 `SPREAD_POINTS=30` 加額外成本，並非 bar SPREAD。[drl_trading_v2.py:17](/D:/XM/數據/drl_trading_v2.py:17)、[B:306–309](/D:/XM/數據/barrier_classifier_strategy.py:306)。固定成本是否充分，仍未驗證。 |
| M11 RL reward／RL purge | **不適用本批評估鏈** | 呼叫資料準備函式不等於執行 RL 環境；本批分類器使用 `BARRIER_TARGET`。[barrier_final_train.py:57–61](/D:/XM/數據/barrier_final_train.py:57)、[barrier_meta_regime_classifier.py:224–227](/D:/XM/數據/barrier_meta_regime_classifier.py:224) |
| M12 隨機對照未套部位占用 | **不適用** | 本批評估入口沒有該月配對隨機對照；例如 adaptive 使用相同 `evaluate_df` 評估候選。[barrier_adaptive_walk_forward.py:175–186](/D:/XM/數據/barrier_adaptive_walk_forward.py:175) |

`evaluate()` 僅轉送參數，上述機制由 `simulate_barrier()` 決定；`summarize()` 僅彙總輸入結果，本身不選交易或模型。其額外統計限制見 M18。

另確認：**沒有同 bar close 進場後，再使用該 bar HIGH/LOW 判出場的路徑**；新部位必須到下一列才進入持倉分支。這不消除 close-only 的執行近似。

**二、新機制：建議編號 M13–M18**

**M13：meta 訓練尾端未 purge，標籤使用 test 價格。**

標籤先對全資料建立，使用未來 240 列 HIGH/LOW：

- [barrier_classifier_strategy.py:20、44–59](/D:/XM/數據/barrier_classifier_strategy.py:44)
- [barrier_final_train.py:57–61](/D:/XM/數據/barrier_final_train.py:57)

但 meta／overlay 訓練區直接取到 test 邊界，沒有扣除 HORIZON：

- [barrier_meta_overlay.py:149–152](/D:/XM/數據/barrier_meta_overlay.py:149)，之後將這些標籤傳入訓練，`:164–167`。
- [barrier_meta_regime_classifier.py:206–208](/D:/XM/數據/barrier_meta_regime_classifier.py:206)，訓練使用 `meta_train["BARRIER_TARGET"]`，`:224–227`。
- [barrier_regime_position_sizing.py:183–186](/D:/XM/數據/barrier_regime_position_sizing.py:183)，訓練使用同區間標籤，`:202–205`。

**合成驗證通過：**600 列平坦價格，只修改第 400 列、即假定第一筆 test 的 HIGH，前面 240 筆標籤改變，最後一筆訓練標籤由 0 變 1。

這證明跨界依賴存在；**沒有量化它是否改變歷史模型、交易或結論**。base model 的切分有 purge，不能連帶判為未 purge。

**M14：test／holdout 直接參與候選篩選或排名。**

具體路徑包括：

- dynamic guard 在 `test_df` 評估所有 guard，依其績效排名：[barrier_dynamic_guard_sweep.py:94–104](/D:/XM/數據/barrier_dynamic_guard_sweep.py:94)。
- overlay optimize 以 test PnL、PF、連敗、DD 篩選，再依 test 衍生分數排名：[barrier_meta_overlay_optimize.py:125–143](/D:/XM/數據/barrier_meta_overlay_optimize.py:125)。
- validation sweep 雖先按 validation 排名，仍用 test 結果決定哪些候選被接受、列印：[barrier_validation_sweep.py:141–154](/D:/XM/數據/barrier_validation_sweep.py:141)。
- 其餘逐檔位置見下表。

**已確認失效的是「選中候選在該區間有獨立驗證」的解讀**，不是開發期數字本身。這些區間仍可作 development evidence。

**M15：meta 的樣本內預測被用於 validation／選參。**

- meta 模型在 `meta_train_frame` 擬合後，立即預測同一 frame，並用該品質分數選參：[barrier_meta_regime_classifier.py:224–239](/D:/XM/數據/barrier_meta_regime_classifier.py:224)。
- position sizing 同樣在 overlay 訓練資料上取得 meta 品質並選規則：[barrier_regime_position_sizing.py:202–207](/D:/XM/數據/barrier_regime_position_sizing.py:202)、`:238–241`。
- saved overlay optimize 明文稱為「Validation side」，實際使用 `overlay_train`，搭配已擬合的 main/meta 模型：[barrier_meta_overlay_optimize.py:99–108](/D:/XM/數據/barrier_meta_overlay_optimize.py:99)。

主模型的標準訓練入口也涵蓋 overlay 區間的大部分資料：[barrier_final_train.py:118、139](/D:/XM/數據/barrier_final_train.py:118)。

因此上述結果**不能作獨立 validation／OOF 證據**。`barrier_meta_overlay_train.py` 自己印成 `overlay_train saved_meta`，則只是樣本內診斷，不能單憑這個輸出名稱指控誤稱。

**M16：meta-regime 特徵程序再次改動原始 ATR，造成標籤與評估距離不一致。**

`prepare_data()` 先建立標籤，再呼叫 regime feature builder：[barrier_meta_regime_classifier.py:72–74](/D:/XM/數據/barrier_meta_regime_classifier.py:72)。

該 builder 的 shift 清單包含原有 `ATR`、`M1_RSI`、`VOLA_RATIO` 等欄位：[barrier_meta_regime_classifier.py:58–65](/D:/XM/數據/barrier_meta_regime_classifier.py:58)。

結果是標籤以 shift 前的 ATR 定義，評估卻讀 shift 後的 ATR，見同檔 `:148–155`。這是時間對齊／語義不一致，**不是使用未來特徵**。

合成檢查已確認原始 ATR 被再移一列。相對地，`barrier_meta_overlay.py:57–85` 使用 `REG_*` 副本，沒有改動原 ATR，**不受此特定機制影響**。

**M17：分段回測強制平倉並重置狀態，不能直接當連續曲線的分解。**

每次呼叫均重設資金、部位、訊號與 guard 狀態，並在區間末端強平：[barrier_classifier_strategy.py:382–417](/D:/XM/數據/barrier_classifier_strategy.py:382)、`:685–706`。

`barrier_robust_report` 對每月、每年分別重新回測：

- [barrier_robust_report.py:40–47](/D:/XM/數據/barrier_robust_report.py:40)
- [barrier_robust_report.py:145–148](/D:/XM/數據/barrier_robust_report.py:145)

合成檢查：同一持續訊號連續回測為 **1 筆、約 0 損益**；切成兩段各自回測則 **2 筆、合計 −40**。

獨立年度／月份實驗可以如此定義；但不能把其活躍月份、獲利月份或交易數解釋成連續策略交易帳的直接分組。

**M18：`max_drawdown_pct` 不是峰值相對 equity 最大回撤。**

- 引擎傳入的是已實現 `balance`，未加入持倉浮盈虧：[barrier_classifier_strategy.py:622、682、708](/D:/XM/數據/barrier_classifier_strategy.py:682)。
- 彙總函式用最大金額回撤除以**初始資金**：[strategy_grid_search.py:68–70、105](/D:/XM/數據/strategy_grid_search.py:105)。

合成檢查 `[1000, 2000, 1500]`，函式回傳 **−50%**；峰值相對 balance 回撤為 **−25%**。

因此報告中的 DD 與選參 DD 門檻受此定義影響；不能直接當成 equity MDD。**不能據此推定偏差一律有利或不利**，因為漏浮虧與分母不同是兩個因素。

成本方面，共用引擎只有固定 spread 加額外點數，沒有依實際時間計算 swap／滑價；且 sizing 的 `stop_cost` 未納入 `extra_cost_points`，見 [barrier_classifier_strategy.py:558–562](/D:/XM/數據/barrier_classifier_strategy.py:558)。成本壓力與實際風險占比不能視為完全相同。

**三、逐檔對照**

以下 `E`＝共用 `evaluate→simulate_barrier`；`O`＝`barrier_meta_overlay.evaluate_df→E`。**所有列均繼承前述 close-only、列數 timeout 與 M18**，不在每列重複。

| 程式 | 評估器證據 | 自身額外問題／反證 |
|---|---|---|
| `barrier_backtest.py` | E，`:23–33` | 本檔無選參；載入模型的實際訓練版本／資料身分尚未查證，`:19–22`。 |
| `barrier_param_sweep.py` | E，`:28–38` | **M14**：holdout 決定接受與否，`:113–124`。 |
| `barrier_risk_sweep.py` | E，`:18–28` | **M14**：holdout 篩選、全 test 排名，`:86–99`。 |
| `barrier_exit_filter_sweep.py` | E，`:18–28` | **M14**：holdout 篩選，full/dev/holdout 共同評分，`:104–118`。 |
| `barrier_balanced_sweep.py` | E，`:18–28` | **M14**：holdout 篩選及共同評分，`:100–114`。 |
| `barrier_dynamic_guard_sweep.py` | E，`:14–24` | **M14**：直接在 test 搜尋，`:94–104`。guard 執行時只讀已平倉結果，B`:536–544、623–643`，未發現 guard 本身偷看未來。 |
| `barrier_frequency_sweep.py` | E，`:14–24` | **M14**：test 同時決定獲利與頻率排名，`:117–127`。 |
| `barrier_growth_frontier.py` | E，`:19–29` | **M14**：test 搜尋、score／balance 排名，`:104–124`。不是獨立 OOS frontier。 |
| `barrier_trader_overlay_sweep.py` | E，`:14–27` | **M14**：holdout 通過門檻且參與總分，`:112–132`。 |
| `barrier_meta_filter_sweep.py` | E，`:28–41` | **M14**：holdout gate／合計分數，`:139–157`。`TREND_SCORE` 由既有 trend 建立，`:18–25`，未見額外未來欄位。 |
| `barrier_validation_sweep.py` | E，`:25–35` | train 有 purge，`:111`；**M14**：最後仍用 test 篩選候選，`:141–154`。 |
| `barrier_adaptive_walk_forward.py` | E，`:110–122` | train 有 purge，`:166`；validation 選定後才測試，`:175–186`，**未發現本檔直接用該 fold test 選參**。候選是否事後設計尚未查證；跨年為獨立重置實驗。 |
| `barrier_short_horizon_experiment.py` | 直接 simulate，`:79–89` | train 有 horizon purge，`:160`；單實驗按 validation 排，但跨實驗再按 test PnL 排名，**M14**，`:224–228`。 |
| `barrier_robust_report.py` | E，`:19–29` | **M14**：test 評級選 variant，`:177–204`；**M17**：月／年重跑，`:40–47、145–148`。 |
| `barrier_meta_regime_classifier.py` | E，`:145–158` | **M13、M15、M16**，證據如前；base train 本身有 purge，`:206`。 |
| `barrier_regime_position_sizing.py` | E，`:32–43` | **M13、M15**；另列 test winners 並依 test PnL 排，**M14**，`:261–272`。 |
| `barrier_meta_overlay.py` | E，`:111–122` | **M13**：split／meta training，`:149–167`；`REG_*` 副本避免 M16，`:57–85`。 |
| `barrier_meta_overlay_train.py` | O，`:49` | 繼承 **M13**；`:42–56` 是已明示的訓練區診斷，不能當獨立驗證。 |
| `barrier_meta_overlay_backtest.py` | O，`:48、60` | 本檔無搜尋；繼承模型訓練邊界風險，`:36–39`。載入 artifact 的確切訓練履歷尚未查證。 |
| `barrier_meta_overlay_optimize.py` | O，`:90、101、120、126` | **M14、M15**，`:99–108、125–143`；繼承 M13。 |
| `barrier_meta_overlay_stress.py` | O，`:44–45` | 成本條件同時套用 baseline／overlay，`:37–45`；未發現本檔依 stress 結果挑規則。模型與既有選參污染仍繼承。 |

第 1 批三支：`barrier_classifier_strategy.py` 僅追共用引擎；`barrier_final_train.py` 僅追資料、切分、模型來源；`barrier_research_suite.py` 沒有本批其他檔案呼叫它，因此不重做其研究流程。

**四、研究結論與候選的追溯**

帳本搜尋只找到 O-027／O-029 對 barrier 共用來源的引用，沒有找到獨立的 barrier meta overlay 或 dynamic guard 結論登記：

```powershell
rg -n -i 'barrier|dynamic.guard|meta.overlay|meta.regime' RESEARCH_MEMORY.md research_memory/ledger.jsonl
```

證據位置為 `research_memory/ledger.jsonl:125、127`，以及 `RESEARCH_MEMORY.md:50、53`。這兩項屬第 1 批，不重新判定。

找到的直接報告是 [VERSION_LOG.md:11–15](/D:/XM/數據/VERSION_LOG.md:11)，明列 overlay 的 train／backtest／optimize／stress 程式。其選定規則與現存設定一致：

- `VERSION_LOG.md:21–22`
- `gold_meta_regime_overlay.json:5–12`

此外已確認 overlay、optimize、meta-regime、dynamic-guard 四支來源的 AST 與首次 commit `0e6423d` 相同；VERSION_LOG 也於該 commit 入庫。這支持來源鏈，但**不能替代執行快照、資料與模型雜湊**。

| 研究／候選／主張 | 建議分類 | 證據與判定範圍 |
|---|---|---|
| Meta overlay：baseline 3186.93、overlay 4325.27、274 筆、PF 1.70 | **可能受影響** | [VERSION_LOG.md:31–52](/D:/XM/數據/VERSION_LOG.md:31)；連到上述 overlay 程式。M13、M6、M18 已有來源機制證據，未重建歷史影響。 |
| Overlay 規則具有獨立 validation 支持的解讀 | **已確認失效，限此獨立性主張** | optimize 的 validation side 使用模型訓練區，`:99–108`；position sizing 同樣用已擬合 meta 的樣本內品質選規則，`:202–241`。不能否定規則本身，但不能稱為獨立驗證。 |
| Overlay「Top practical candidates／test winners」具有獨立 test 證據的解讀 | **已確認失效，限此獨立性主張** | optimize`:125–143`、position sizing`:261–272` 明確用 test 篩選／排名，M14。 |
| Overlay 成本壓力：extra cost 5～12.5 仍 PF > 1 | **可能受影響** | [VERSION_LOG.md:55–61](/D:/XM/數據/VERSION_LOG.md:55)；stress`:37–45`。成本比較本身一致，但繼承模型、選參、close-only 與 DD 限制。 |
| 壓力測試是否有 M5「再加 10 點」誤稱 | **確認不受影響，限 M5** | 本報告列絕對 extra cost，沒有該增量主張；VERSION_LOG`:58–61`、stress`:37–46`。 |
| Dynamic guard 的具體勝出候選／歷史改善幅度 | **尚未查證** | 找到產生入口與 test 排名機制，dynamic_guard`:94–117`；未找到可綁定的獨立結果報告／帳本紀錄，不能猜測曾選中哪組。 |
| Dynamic guard 執行時直接偷看未來交易結果 | **確認不受影響，限此指控** | B`:536–544` 讀既有 rewards；rewards 在出場才追加，`:623`。其參數的 test 選擇仍有 M14。 |
| param／risk／balanced／exit／frequency／growth／trader／meta-filter sweep 的具體歷史勝出結果 | **尚未查證** | 程式的 M14 已確認，逐檔表有位置；缺執行結果與版本綁定，不能直接宣布歷史候選績效失效。 |
| Adaptive walk-forward 的特定歷史結論 | **尚未查證** | adaptive`:175–190` 的 fold 選擇順序可確認；未找到本次可綁定的結果報告及候選設計歷程。 |
| High Win／High Profit 第一名作為獨立 test 驗證 | **已確認失效，限獨立性** | [報告:8](/D:/XM/數據/high_win_profit_research/high_win_profit_report.md:8)；產生器引用 overlay`:16–23`，以 test 參與評分、通過門檻與排名，`:250–271`。數值是否改變仍屬可能受影響。 |
| GOLD axis smoke test「兩個獨立區間確認」的解讀 | **已確認失效，限獨立性** | [報告:11–19](/D:/XM/數據/precious_metals_axis_research/gold_axis_smoke_test.md:11)；產生器把 `split_overlay_data()` 的 overlay 訓練區稱為 validation，`:139–151`，再以 saved main/meta 評估，`:159–169`，M15。 |
| GOLD axis candidate 4461.81、70.88%、PF 1.82 的數值與 PASS | **可能受影響** | 同報告`:5、12`；直接使用 O 評估器，產生器`:165–190`。未重算，不能直接說數字或 PASS 已翻轉。 |

上述兩份下游報告只追查與 barrier overlay 的直接引用，未擴大稽核其整個研究家族。

**五、驗證與摘要**

完成 24 支 root barrier 檔的 AST 語法解析；合成檢查確認 M13、M16、M17、M18。未執行專案交易模組、模型擬合或歷史策略評估；沒有量化修正後的績效與排名。

| 項目 | 本批結論 |
|---|---|
| 共用評估器 | 一套 `evaluate→simulate_barrier`，搭配共用 `summarize` |
| 新增時間因果問題 | **M13** meta 標籤跨 test；**M14** test 參與選擇；**M15** 樣本內結果作 validation |
| 新增對齊／執行／統計限制 | **M16** 原 ATR 再 shift；**M17** 分段強平與重置；**M18** DD 定義不同 |
| 明確排除的誤判 | 本批無 M1 同列再進場；無同 bar close 進場再看該 bar 高低；guard 自適應本身未見前視；未使用 bar SPREAD |
| 可確認失效的範圍 | 指定候選的**獨立 validation／test 證據解讀** |
| 尚不能確認失效的範圍 | 歷史績效數字、改善方向、具體勝出參數及整份研究結論 |
| 下一個證據缺口 | Claude 覆核；歷史模型／資料／執行快照綁定；由另案授權的修正後比較 |

