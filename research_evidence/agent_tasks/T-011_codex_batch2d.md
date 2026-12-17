# T-011 第 2d 批（其他實驗程式與貴金屬研究）Codex 稽核原文（2026-12-17）

Claude 覆核記在 LOOKAHEAD_AUDIT_TRACKER.md M26–M31。

本批完成唯讀稽核，建議新增 **M26–M31**，均待主導 Agent 覆核。最重要的發現是：**貴金屬研究存在訓練標籤跨界、共享模型時間邊界缺口，以及跨商品計算樣本權重的問題；部分報告的 PF 也不能解讀為 pooled PF。**

這些證據不足以宣告所有歷史研究失效，也不足以認證原候選有效。**尚未確認失效，不等於已確認有效。**

未修改檔案、未再委派、未啟動訓練或歷史績效評估；未讀取行情、交易紀錄、模型或受保護資料內容，未執行禁止的 availability 工具。以下 `P/` 代表 `precious_metals_axis_research/`。

**一、版本與證據邊界**

本批檢查主 repo HEAD `4b5a0cb`。開工及結束時的 `git status --short` 相同，既有未提交修改未動。

| 程式群 | 本批檢查版本依據 |
|---|---|
| rules、ratio、trend_daily、cross_asset、web、combo、LSTM | 各檔最後修改 commit `c78f0c1` |
| long model optimization、Expected-R | `8f15e4a` |
| long ensemble、full-history、rule optimization、event-rank | `d741caf` |
| trade quality filter | `0e6423d` |
| axis 初期研究 | 入口 `axis_symbol_smoke.py` 為 `21b6a26` |
| four-metal paper logger | `d741caf` |

以上是**目前檔案的版本定位，不是歷史執行版本的證明**。本批沒有透過實際執行快照與 manifest，逐一認證每份舊報告的精確來源。

尤其目前 `gold_long_model_optimization.py:27–29` 寫的是 **aligned** 輸出；不能拿它直接認證舊 `gold_long_model_optimization.md`。目前 full-history 程式也包含 first-touch／reward families，舊非 first-touch 報告必須另綁歷史版本。

**二、共用評估器與 M1–M25 對照**

| 路徑 | 本批判定 |
|---|---|
| rules → `strategy_lab.first_touch/trade` | 繼承 M8、M9、M10；持有期限是 bar 數，不能無條件解讀成經過小時。入口 `rules_lab_v1.py:147–159`。 |
| combo A → confluence → 同一執行器 | validation 選 k，未排除跨 test 才結束的交易，屬 M7：`combo_lab_v1.py:47–52`。 |
| combo B → `run_strategy` | 繼承 M7；`combo_lab_v1.py:86`。 |
| LSTM → 自訂門檻選擇 → 同一執行器 | validation 同樣沒有結果成熟邊界，屬 M7：`lstm_h1_v1.py:88–99`。 |
| cross-asset → combo signals → rules.evaluate | 繼承上述執行與成本限制；有依商品 point 換算 spread，不能指控全部硬套 GOLD point：`cross_asset_combo_v1.py:38–45、92`。 |
| web 一般規則 → rules.evaluate | 繼承同一執行器；news straddle 另有自訂路徑及 M30。`web_strategies_v1.py:152、163–165`。 |
| long／short 多數研究 → `evaluate_frame` | wrapper 未傳 HIGH/LOW，繼承 M6 close-only：`gold_short_rule_research.py:48–58`。 |
| full-history → `strategy_stats` | **有傳 HIGH/LOW**，不能套用 close-only 指控：`gold_long_full_history_walk_forward.py:114–124`；仍有 M4、M9、M18 等執行限制。 |
| axis 初期 → barrier.evaluate | close-only，固定成本；`P/axis_symbol_smoke.py:225–232`。 |
| axis cost-aware／filtered／alternate exit | 都以 CLOSE 判斷 TP/SL、按列累計持有時間，繼承 M6／M4 類限制；例如 `P/cost_aware_xaueur_m5.py:98–126`。 |
| axis 候選搜尋 | 直接使用 test／walk-forward 評估 folds 選候選，屬 M14；例如 `P/axis_timeframe_smoke.py:273–278`、`P/optimize_xpt_xpd_extended_timeframes.py:562–615`。 |
| axis 分段績效 | 每段重新模擬並在段末平倉，屬 M17 類；`P/cost_aware_xaueur_m5.py:87–96、145–151`。 |
| axis readiness 的「paper holdout」 | 實際取歷史最後一個 fold，不能視為新的紙上前推：`P/readiness_silver_xaueur.py:184–196`。 |

本批沒有新增證據推翻 M1–M25；也沒有把不同問題一律改編新號。

**三、新增機制：建議 M26–M31**

**M26：貴金屬標籤在完整序列建立，訓練切片沒有 purge。**

完整序列先建立向後看 240 列的標籤，再直接切 train／validation：

- 標籤依賴未來 HIGH/LOW：`barrier_classifier_strategy.py:20、44–59`。
- 完整序列建立標籤：`P/axis_timeframe_smoke.py:145–148`。
- train 直接切到比例邊界：`P/axis_timeframe_smoke.py:233–242`。
- walk-forward train 緊鄰 test：`P/walk_forward_long_tf_cost.py:216–225`。
- XPD alternate target 也沒有依自己的 horizon purge：`P/xpd_alternate_target_exit.py:120–144、345–358`。

刪掉**整份資料最後** 240 列，不能保護中間各個訓練邊界。初期 smoke 主要污染 train→validation 的獨立性；相鄰 walk-forward 則直接讓訓練尾端標籤使用 test 價格。

合成驗證：horizon 設為 3，只修改 test index 6 的 HIGH，train `[0,6)` 最後一列標籤由 **0 改成 1**。

判定：**跨界機制已確認；歷史候選數字可能受影響，實質影響未量化。**

**M27：共享模型按各商品的列比例切分，沒有共同時間 cutoff。**

- 各商品分別切 70% 等比例，再合併訓練：`P/axis_shared_model.py:126–141`。
- all-metals 同類：`P/train_all_metals_h1_shared.py:109–126`。
- shared walk-forward 同類：`P/walk_forward_all_metals_shared.py:217–224`。
- readiness／profile search 繼承：`P/optimize_training_profiles_silver_xaueur.py:139–150`。

同樣的 70% 不代表同一天。若商品歷史長度或缺列不同，B 商品訓練資料可能晚於 A 商品評估起點。

合成反例：兩商品同樣切 70%，B 訓練結束 **2025-01-07**，A test 卻從 **2020-01-08** 開始。

判定：**時間隔離保證不足已確認；真實商品是否發生跨期、跨多少期，尚未查證。**不能把合成反例當成歷史洩漏筆數。

**M28：共享模型合併商品後，再沿整張表計算未來價格樣本權重。**

`build_profit_sample_weight()` 對整欄做 forward rolling，沒有商品分組：

- 權重公式：`barrier_classifier_strategy.py:272–302`。
- shared model 的輸入先 concat：`P/axis_shared_model.py:141、145–148`。
- shared walk-forward：`P/walk_forward_all_metals_shared.py:117–120`。

因此 A 商品尾端的權重，可能使用緊接著的 B 商品價格。這是**跨商品路徑錯配**；是否同時跨越時間，要另看 M27，不能直接畫等號。

合成驗證：A 完全不變，只把 B 價格由 100 改成 200，A 最後一列權重由 **0.3333 改成 0.6667**。

判定：**權重錯配已確認；模型、分數及排名的歷史影響未量化。**

**M29：fold 平均 PF／最差 fold DD，不能代表 pooled PF／連續帳戶 DD。**

- 無虧損 fold 的 PF 寫成 999：`P/cost_aware_xaueur_m5.py:156–172`。
- 再把 fold PF 等權平均：`P/final_silver_xaueur_robustness.py:131、162`。
- extended XPT/XPD 同類：`P/optimize_xpt_xpd_extended_timeframes.py:363、395`。
- DD 取各 fold 最小值：同檔 `:365、397`。
- shared summary 同類：`P/walk_forward_all_metals_shared.py:167–173`。

合成驗證：三個 fold 交易分別為 `[+1]`、`[+1,-10]`、`[+1]`，程式得到平均 PF **666.0333**，真正 pooled PF 是 **0.3**。

受影響的報告例子包括：

- XAUEUR PF 334.68：`P/final_silver_xaueur_robustness.md:14`。
- XPT PF 251.65：`P/xpt_h4_fold_coverage_report.md:9`。
- XPD PF 7.72：`P/xpd_alternate_target_exit_report.md:9`。

判定：把這些欄位解讀成 pooled PF／整段 DD，**已確認失效**。平均 PF 本身若明確標示，仍是描述統計；不能因此推定正 R 或所有 gate 必然翻轉。

**M30：news straddle 使用事件後資料決定事件前掛單的 spread。**

- window 包含事件前 10 分鐘到後 60 分鐘：`web_strategies_v1.py:163`。
- spread 取整個 window 中位數：`:164`。
- spread 又決定掛單區間上緣與寬度：`:92–108`。

因此事件後 spread 不只改成本，也可能改觸發方向、進場價與 R 分母。它比 M10 的 bar spread 近似更直接涉及未來資料。

合成檢查：事件前 spread 不變，只改事件後 spread，整窗中位數由 **10 改成 100**。

判定：**因果機制已確認；新聞策略歷史數字可能受影響。**日曆與 broker 時間映射仍尚未查證，不能認證所有事件窗口正確。

**M31：four-metal 前推記帳與研究特徵時點不一致。**

paper logger：

- 讀取最後已結束 bar：`P/four_metal_forward_paper_logger.py:266–273`。
- 開倉記為該 bar 的**起始時間與已知 CLOSE**：`:553–554`。
- spread 卻在程式執行當下取得：`:631`。
- 每次只處理最新 snapshot，持有根數每處理一次加一：`:485、614–624`。

因此該紀錄不能直接解讀成「在記載時間實際可成交的前推交易」；停機漏掉多根 bar 時，也不能保證持有根數與完整 bar 路徑一致。

另有訓練／執行落差：

- 研究 loader 把 features 整組 shift：`P/axis_timeframe_smoke.py:143–145`。
- multi trader 直接用最新已結束 H1 指標：`P/multi_precious_metals_trader.py:340–370`。
- paper logger 對 base features shift，但 TREND 另算，沒有完整複製研究 merge 後的整組 shift：`P/four_metal_forward_paper_logger.py:371–382`。

判定：**時點與記帳語義差異已確認；實際前推績效影響尚未查證。**沒有讀取 paper logs，不能宣稱曾發生多少筆錯價。

**四、逐檔對照表**

以下是程式機制盤點，不代表每個歷史執行版本已認證。

| 主目錄程式 | 對照與證據 |
|---|---|
| `strategy_lab_v1.py` | 共用 first-touch／occupancy；M7–M10，`:39–78、95–110`。 |
| `rules_lab_v1.py` | 訊號最後 shift；區間結束後才允許突破；`:125–145`。執行／swap 見 `:147–159`。 |
| `ratio_lab_v1.py` | close 決策、下一段 return 才計損益；`:30–51`。目前 spread／swap 回套歷史，`:94–103`。 |
| `trend_daily_v1.py` | weights 延後一列乘報酬，`:55–77`；最新成本回套歷史，`:43–50`。 |
| `cross_asset_combo_v1.py` | 商品 spread 換算正確；最近樣本估 floor，`:38–45、76–78`；共用 rules evaluator，`:92`。 |
| `web_strategies_v1.py` | 一般 signals shift，`:68–83`；news M30，`:163–165`。 |
| `combo_lab_v1.py` | 日線 rule 映射已先 shift，`:27–38`；A/B 均有 M7，`:47–52、86`。 |
| `lstm_h1_v1.py` | fit／early-stop 有 purge，標準化只用 fit，`:123–136`；門檻選擇仍有 M7，`:88–99`。 |
| `gold_long_recent_walk_forward.py` | train 有 purge；close-only wrapper；`:158–163、216–219`；M2–M6、M18。 |
| `gold_short_recent_walk_forward.py` | train 有 purge；`:101–106`；close-only，`:169–172`。 |
| `gold_long_model_optimization.py` | aligned label、兩次 fit 均 purge，`:52–60、201–204、232–235`；評估仍走 close-only wrapper，`:134–138`。 |
| `gold_long_ensemble_walk_forward.py` | binary train 有 purge；另載既有 incumbent/meta，`:200–224`，其完整來源須繼承舊鏈限制。 |
| `gold_long_full_history_walk_forward.py` | train purge，`:92–102`；有 HIGH/LOW，`:123–124`；reward 加權，`:132–157`。 |
| `gold_long_rule_optimization.py` | 固定 incumbent/meta，`:385–386`；dev→validation 選擇，`:424–451`；close-only，`:261–268`。 |
| `gold_short_rule_research.py` | dedicated train purge，`:221`；dev→validation 選擇，`:276–310`；close-only，`:48–58`。 |
| `gold_iterative_recent_threshold_scan.py` | recent 同段評估與排名，M14；`:58–89`；具體執行結果尚未綁定。 |
| `trade_quality_filter.py` | 標籤只在 val 切片內產生，**不適用 M13 同型跨 test 指控**；但尾端截短／最後列硬設虧損，`:78–80`；test 掃六個 threshold，`:174–176`。 |
| `gold_expected_r_walk_forward.py` | 未來 reward 作訓練目標本身合理，`:317–337`；train 有 purge，`:82–86`。 |
| `gold_expected_r_champion.py` | history_end 扣 maturity，`:141–168`；以歷史門檻逐列發訊號，沒有 M19 全天排序，`:220–236`。 |
| `gold_rolling_champion.py` | block 前扣 maturity，`:70–95`；內部校準／評分切點無 horizon purge，不能擴張為獨立內部驗證。 |
| `gold_regime_experts_iterative.py` | first-touch targets、train purge，`:99–108、470–473`；歷史 repeated selection 限制仍在。 |
| `gold_event_rank_walk_forward.py` | 新 geometry/context 先 shift，`:226–235`；label 是 reward>0，`:408–429`；不能把名稱 rank 認作當天未來排名。 |
| `codex.py` | `reward_r` 是價格差減已存 spread，`:267–272`；整個 paper ledger 的時序尚未認證。 |
| `gold_tickvol_information_study.py` | reward 為既有固定成本 reward 的成本重映射，`:582–597`；完整 information-study 時序仍需專查。 |
| `exp_h013_tradeability_v1.py` | 明分 ex-post label 與進場可知條件，`:46–61`；未發現單憑 label 用未來即可判洩漏的理由。 |

貴金屬目錄 **37 支 Python** 的逐檔盤點：

| `P/` 程式 | 對照與入口 |
|---|---|
| `probe_precious_metals_axis.py` | 當前 spread／近期 ATR 的成本描述；不是歷史策略驗證，`:33–69`。 |
| `axis_symbol_smoke.py` | M26、M14、M6；`:157–160、247–284`。 |
| `axis_timeframe_smoke.py` | M26、M14；`:143–148、233–278`。 |
| `axis_shared_model.py` | M26–M28、M14；`:126–148、219–222`。 |
| `optimize_xaueur_m5.py` | M26、M14；`:122–141、85–89`。 |
| `cost_aware_xaueur_m5.py` | M26、M14、M4/M6/M17；`:98–151、239–258`。 |
| `walk_forward_xaueur_m5_cost.py` | M26；train/test 切片與訓練在 `:202–260`。 |
| `long_tf_cost_smoke.py` | M26、M14；`:118–125、162–165`。 |
| `optimize_silver_h1_cost.py` | M26、M14；`:116–156、85–95`。 |
| `walk_forward_long_tf_cost.py` | M26、M17；`:216–228`。 |
| `optimize_silver_h1_walk_forward.py` | M26、M14、M29；`:66–74、128–157、164–180`。 |
| `stress_test_silver_h1_cost.py` | 繼承既選候選與 M26；`:149–202`；不是新的獨立選模證據。 |
| `optimize_silver_h1_stress.py` | M26、M14、M29；`:75–83、119–126、211–227`。 |
| `refine_silver_h1_stress_fold2.py` | 再用同 folds 排名，M14；M26；`:74–82、198–218`。 |
| `train_all_metals_h1_shared.py` | M26–M28、M14；`:109–126、131–153、163–226`。 |
| `walk_forward_all_metals_shared.py` | M26–M29；`:117–120、167–173、217–224`。 |
| `optimize_xaueur_shared_walk_forward.py` | M26–M29、M14；`:66–68、120–149、159–174`。 |
| `train_each_metal_custom.py` | M26、M14；`:235–257、294–303`。 |
| `train_each_metal_mtf_reference.py` | 特徵 shift，標籤仍先全序列建立；繼承 custom 切分／排名，`:112–118、126–156`。 |
| `readiness_silver_xaueur.py` | M26；XAUEUR 另有 M27/M28；「paper」為歷史末 fold，`:131–196`。 |
| `optimize_silver_xaueur_readiness.py` | M26–M29、M14；`:96–120、166–208、216–234`。 |
| `optimize_silver_regime_readiness.py` | M26、M14、close-only；`:121–125、168–225、373–398`。 |
| `refine_silver_regime_readiness.py` | 繼承上列 evaluator，再選同 folds；`:17、107–129`。 |
| `final_silver_xaueur_robustness.py` | 固定候選壓力／鄰域描述；繼承 M26–M29，`:77–118、121–168`。 |
| `optimize_training_profiles_silver_xaueur.py` | 同 folds 選模型及參數，M14；M26–M29，`:113–150、164–220、432–479`。 |
| `select_stable_training_profiles.py` | 從既有成本搜尋結果再選 profile；M14，`:13–46、104–110`；不產生新獨立證據。 |
| `train_selected_profile_models.py` | 全資料 refit；`:78–108`；不能將這個最終模型倒套舊區間稱 OOS。 |
| `optimize_xpt_xpd_main_candidates.py` | M26、M14、M29；`:136–142、284–316、420–465`。 |
| `optimize_xpt_xpd_extended_timeframes.py` | M26、M14、M29；`:200–209、353–401、562–615`。 |
| `refine_xpt_h4_fold_coverage.py` | 同 folds 再選 coverage，M14；`:106–151、217–270`。 |
| `xpd_alternate_target_exit.py` | future-close／dominant-swing label；M26、M14、M29；`:120–144、345–358、457–468`。 |
| `train_four_metal_paper_models.py` | 全資料 refit XPT/XPD，`:45–104`；不等於歷史 OOS 模型。 |
| `build_precious_metals_composite.py` | 讀取舊候選、設定研究權重；`:48–60、137–199`；不是組合回測。 |
| `build_four_metal_main_promotion.py` | 繼承候選；slow-main 門檻另設，`:31–46、76–86`；研究角色標記不是 production gate。 |
| `four_metal_forward_paper_logger.py` | M31、M23 類時間標示；`:266–273、553–554、614–631`。 |
| `multi_precious_metals_trader.py` | M31 特徵差異；`:340–370`；live timeout 改用經過秒數，`:495–504`，與研究列數持有不同。 |
| `test_gold_axis_candidate.py` | 舊 overlay 鏈，繼承 M13–M15／M6 等；`:137–169`；不得視為兩段獨立確認。 |

**五、結論與候選追溯**

下表「重算」都是**技術上有條件可做**：須先確認合法可用輸入、版本與快照，再由 USER 啟動新 run；本批沒有確認資料保存完整性。

「需新 OOS」指重新主張策略有效時需要；單純保存失敗紀錄或修正指標，不必為此啟動新實驗。

| 研究／受影響程式版本 | 分類、受影響結果與機制 | 實質影響 | 重算／修正後價值／新 OOS |
|---|---|---|---|
| M1 S1–S4；`strategy_lab`／`c78f0c1` | **可能受影響**：−0.16／−0.04／−0.01／−0.09R，M7–M10。`STRATEGY_RESEARCH_2026_11.md:90` | 未量化，不能說修後仍全敗 | 有條件／保留預定義比較／需 |
| rules 20 條；`c78f0c1` | **可能受影響**：「兩段均無獲利規則」，M8–M10、歷史 swap 情境。摘要 `:94` | 未量化 | 有條件／規則基準仍有價值／需 |
| trend_daily；`c78f0c1` | **可能受影響**：淨年報酬 −7%、DD −78%；成本使用當前 swap。摘要 `:93`，程式 `:43–50、72–76` | 成本情境與 demo 實際不同，修後結果未查 | 有條件／低頻成本比較／需 |
| ratio L60／L120；`c78f0c1` | **可能受影響**：−0.29%／−2.5%；最新 spread／swap 回套歷史。摘要 `:99`，程式 `:94–103` | 未量化；不是已證實 label 洩漏 | 有條件／配對策略假說可保留／需 |
| LSTM full／candles；`c78f0c1` | **可能受影響**：+0.137／+0.144R，M7–M10。摘要 `:95` | 未量化，不能認證與 XGB 排名 | 有條件／同條件模型比較／需 |
| combo A k2；`c78f0c1` | **可能受影響**：+0.19R、551 筆，M7–M10；另為看過規則後形成。摘要 `:96、138` | 未量化 | 有條件／confluence 假說可保留／需 |
| combo B stacked；`c78f0c1` | **可能受影響**：+0.115R，M7–M10。摘要 `:97` | 未量化 | 有條件／規則特徵消融／需 |
| cross-asset combo；`c78f0c1` | **可能受影響**：O-005「11 個不轉移」及 GOLD +0.147R；成本與共用 evaluator。摘要 `:98` | 未量化；「任何市場都無效」不能外推 | 有條件／固定規則轉移比較／需 |
| web EMA／range／RSI-KD；`c78f0c1` | **可能受影響**：包含 EMA H1 +0.24R，M8–M10；事後選家族。摘要 `:106–116、138` | 未量化 | 有條件／EMA 假說可保留／需 |
| news slip0／50／100；`c78f0c1` | **可能受影響**：test +0.05／−0.08／−0.17R，M30，時間映射未查。摘要 `:112` | 未量化 | 須先修事件／成本時點／有價值但需新 OOS |
| recent-long／frequency-long | **可能受影響**：15 筆 PF1.34、54 筆 PF0.61；M2–M6、M18。`gold_long_recent_walk_forward.md:7–11`；`gold_long_frequency_walk_forward.md:7–11` | 未量化；兩份皆原記 FAIL | 有條件；frequency 舊版本須另綁／保留失敗／需 |
| recent-short | **可能受影響**：36 筆 PF0.82；同上。`gold_short_recent_walk_forward.md:7–11` | 未量化 | 有條件／保留鏡像方向比較／需 |
| aligned-long optimizer；`8f15e4a` | **可能受影響**：71 筆 PF0.58；label first-touch，但 evaluator close-only。`gold_long_aligned_model_optimization.md:7–15` | 未量化 | 有條件／label-execution 對照／需 |
| 舊 long optimizer 報告 | **尚未查證精確版本**；124 筆 PF0.87。`gold_long_model_optimization.md:8、15` | 不可拿目前 aligned 程式認證 | 先綁舊執行版本／失敗紀錄有價值／需 |
| ensemble；`d741caf` | **可能受影響**：85 筆 PF0.66；共用 close-only，加上既有 incumbent/meta 來源限制。報告 `:7–15` | 未量化 | 有條件／保留受限組合失敗／需 |
| long-rule optimizer；`d741caf` | **可能受影響**：recent-forward 150 筆 PF0.77；舊 overlay 鏈及 close-only。報告 `:7–18` | 未量化 | 有條件／entry-gate 比較／需 |
| full-history first-touch／reward；`d741caf` | **可能受影響**：選出 rolling_2y_reward，recent PF0.53。`gold_long_full_history_first_touch_walk_forward.md:8–17`；**確認不受 close-only 指控影響** | 其他執行限制未量化 | 有條件／label 與 payoff 比較／需 |
| 舊 full-history 報告 | **尚未查證精確版本**；recent PF0.78。`gold_long_full_history_walk_forward.md:7–16` | 目前程式不足以綁定 | 先追版本／保留失敗／需 |
| short-rule／dedicated | **可能受影響**：8 筆 PF0.81；M6、M18；輸出曾否被不同模式覆寫尚未查證。報告 `:7–14` | 未量化 | 有條件／失敗紀錄／需 |
| iterative recent scan | **已確認失效，限獨立驗證解讀**：同 recent 段排名，M14；具體勝出結果**尚未查證**。程式 `:58–89` | 無已綁結果可量化 | 須保留完整搜尋結果／開發診斷／需 |
| trade-quality 六門檻 | **可能受影響**：尾端截短標籤、test 掃 threshold；具體歷史結果**尚未查證**。程式 `:78–80、174–176` | 未量化 | 有條件／二階過濾假說／需 |
| Gen1–5 iterative | **可能受影響**：原 qualified 全 False。`gold_regime_experts_iterative.md:8–13`；共用執行及 repeated selection | 未量化，非新成功證據 | 有條件／保留失敗／需 |
| Gen6 Expected-R | **可能受影響**：recent PF0.69，原 FAIL。`gold_expected_r_walk_forward.md:7–18`；**確認無 M19 同型全天排序** | 其他執行限制未量化 | 有條件／直接 reward 目標比較／需 |
| Gen7 event Expected-R | **可能受影響**：recent 30 筆 PF0.67、qualified=0。`gold_event_rank_walk_forward.md:7–17` | 未量化 | 有條件／事件特徵消融／需 |

貴金屬各研究／候選另外分類如下。版本均指本批主 repo 中對應程式；歷史精確執行版仍須另綁。

| 研究／候選及報告證據（`P/`） | 機制、分類與受影響結果 | 實質影響 | 重算／修正後價值／新 OOS |
|---|---|---|---|
| GOLD axis；`gold_axis_smoke_test.md:11–19` | **可能受影響**：PF1.82、261筆；舊 overlay 鏈。兩段獨立確認解讀已失效 | 未量化 | 有條件／舊候選診斷／需 |
| symbol smoke XAUEUR short；`axis_symbol_smoke_report.md:7` | M26、M14、M6；**可能受影響**：42筆 PF1.50 | 未量化 | 有條件／初探／需 |
| timeframe smoke；`axis_timeframe_smoke_report.md:7–22` | M26、M14、M6；**可能受影響**：含 XAUEUR M5/M15、XPT/XPD M30；原皆未過 | 未量化 | 有條件／時框比較／需 |
| shared 三商品；`axis_shared_model_report.md:7–21` | M26–M28、M14；**可能受影響**；原皆未過 | 未量化 | 須共同 cutoff、分商品權重／共享假說／需 |
| shared GOLD+XAUEUR；`axis_shared_gold_xaueur_report.md:9` | 同上；**可能受影響**：XAUEUR 63筆 PF1.21；兩商品執行設定精確來源**尚未查證** | 未量化 | 先綁版本／共享假說／需 |
| XAUEUR M5 optimizer；`xaueur_m5_optimized_report.md:7` | M26、M14、M6；**可能受影響**：166筆 PF1.54 | 未量化 | 有條件／開發候選／需 |
| XAUEUR M5 cost-aware；`xaueur_m5_cost_aware_report.md:7` | M26、M14、M6；**可能受影響**：243筆 +28.93R，validation 為負 | 未量化 | 有條件／成本診斷／需 |
| XAUEUR M5 WF 三候選；`xaueur_m5_cost_walk_forward.md:9–11` | M26、M17；**可能受影響**：robust_raw −14.05R、high_score_raw −30.38R、cost_best −34.92R | 未量化；原皆失敗 | 有條件／失敗保留／需 |
| long-TF smoke；`long_tf_cost_smoke_report.md:7` | M26、M14、M6；**可能受影響**：XPT 32筆 +6.16R | 未量化 | 有條件／時框成本假說／需 |
| SILVER cost optimizer；`silver_h1_cost_optimized_report.md:7` | 同上；**可能受影響**：69筆 +7.83R，原未過 | 未量化 | 有條件／失敗診斷／需 |
| long-TF WF；`long_tf_cost_walk_forward.md:9–12` | M26、M17；**可能受影響**：silver_optimized、silver_best、xpt_wide_sl、xpt_best | 未量化 | 有條件／固定候選比較／需 |
| SILVER direct WF optimizer；`silver_h1_walk_forward_optimized_report.md:7` | M26、M14、M29；**可能受影響**：205筆 +38.30R | 未量化 | 有條件／開發搜尋／需 |
| SILVER cost stress；`silver_h1_cost_stress.md:7–10` | 繼承上列選擇與 M26；**可能受影響**：3x 僅2/4過 | 未量化 | 有條件／固定候選成本敏感度／需 |
| SILVER stress optimizer；`silver_h1_stress_optimized_report.md:7` | M26、M14、M29；**可能受影響**：152筆 +22.13R | 未量化 | 有條件／成本假說／需 |
| SILVER fold2 refine；`silver_h1_stress_fold2_refine_report.md:7` | 同 folds 再選，M14；**可能受影響**：127筆 +22.13R、Strict=True | 未量化 | 有條件／受限開發結果／需 |
| all-metals shared；`all_metals_h1_shared_report.md:7–12` | M26–M28、M14；**可能受影響**：全部六商品最佳候選與通過數 | 未量化 | 修共同 cutoff／權重後重算／共享假說／需 |
| shared WF；`all_metals_h1_shared_walk_forward.md:7–10` | M26–M29；**可能受影響**：XAUEUR、XPT candidate；GOLD、XPD fail | 未量化 | 同上／共享假說／需 |
| XAUEUR shared WF optimizer；`xaueur_shared_walk_forward_optimized_report.md:7` | 同上加 M14；**可能受影響**：23筆 +8.79R | 未量化 | 同上／開發候選／需 |
| each-metal custom；`each_metal_custom_report.md:7–12` | M26、M14；**可能受影響**：六商品最佳候選；原皆未過 | 未量化 | 有條件／單商品比較／需 |
| each-metal MTF reference；`each_metal_mtf_reference_report.md:7–12` | 同上；**可能受影響**：六商品；原皆未過 | 未量化 | 有條件／MTF 消融／需 |
| readiness；`silver_xaueur_readiness.md:9–10` | M26、M29；XAUEUR 加 M27/M28；**可能受影響**，原 not_battle_ready | 未量化 | 有條件／擴展歷史診斷／需 |
| readiness optimizer；`silver_xaueur_readiness_optimized_report.md:7–8` | 同上加 M14；**可能受影響**：SILVER fail、XAUEUR +13.27R pass | 未量化 | 有條件／開發搜尋／需 |
| SILVER regime optimizer；`silver_regime_readiness_report.md:7` | M26、M14、M29；**可能受影響**：39筆 PF600.53，原 gate=False | PF 不能作 pooled；其他未量化 | 有條件／regime 假說／需 |
| SILVER regime refine；`silver_regime_refine_report.md:7` | 同上；**可能受影響**：62筆 +16.68R、5/5 | 未量化 | 有條件／開發候選／需 |
| final SILVER/XAUEUR robustness；`final_silver_xaueur_robustness.md:9–29` | 繼承 M26–M29、既有選擇；**可能受影響**；3x +16.68／+13.27R | PF 解讀已失效；gate 翻轉未查 | 有條件／固定候選壓力與鄰域描述／需 |
| training-profile optimizer；`training_profile_optimization_report.md:9–10` | M26–M29、M14；**可能受影響**：conservative_shallow、balanced_regularized | 未量化 | 有條件／模型 profile 比較／需 |
| stable profile selection；`training_profile_stable_selection.md:9–10` | 同一批結果再選；**可能受影響**：SILVER current_symbol、XAUEUR smooth_more_trees | 未量化；不是新增獨立證據 | 有條件／開發選擇紀錄／需 |
| XPT/XPD H1 main search；`xpt_xpd_main_candidate_report.md:9–10` | M26、M14、M29；**可能受影響**：69／34筆，原3x皆未過 | 未量化 | 有條件／保留失敗／需 |
| XPT/XPD extended；`xpt_xpd_extended_timeframe_report.md:9–10` | 同上；**可能受影響**：XPT H4 pass、XPD H12 fail | 未量化 | 有條件／較長時框假說／需 |
| XPT H4 coverage；`xpt_h4_fold_coverage_report.md:9、23–26` | 同上；**可能受影響**：44筆 +12.97R；**確認原 Strict=False、首fold僅2筆** | PF251.65不是 pooled；其他未量化 | 有條件／coverage 診斷／需 |
| XPD alternate target；`xpd_alternate_target_exit_report.md:9–19` | M26、M14、M29；**可能受影響**：future_close h8、27筆 +9.22R、WR59.26% | 未量化；不能當已達目前60%品質目標 | 有條件／方向目標與time-stop研究／需 |
| composite／four-metal plan；兩份 plan `:9–14`／`:7–10` | **可能受影響**：直接繼承上述候選；研究權重不是經過驗證的組合績效 | 未做組合驗證，不能宣稱分散效果 | 先修單策略，再做組合評估／規劃價值／需 |
| selected-profile／four-metal 最終模型 | **尚未查證實際模型身份及訓練執行**；程式是全資料 refit：`train_selected_profile_models.py:78–108`、`train_four_metal_paper_models.py:45–104` | 未查模型內容 | 須新 run 保存 provenance／供新前推使用／需 |
| four-metal paper／multi trader | **可能受影響**：M31；**尚未查證任何實際前推績效** | 未讀交易 logs | 修時點、特徵及fill後重新前推／有工程價值／需 |

補充三個不可混淆的判定：

- `P/xpt_h4_fold_coverage_report.md:9` 已明列 **Strict=False**；不能說原報告宣稱嚴格門檻通過。
- `P/build_four_metal_main_promotion.py:76–86` 另將 slow-main 最少 fold trades 設為 2。這是**另一套研究門檻**，不能取代原 strict gate。
- `P/build_four_metal_main_promotion.py:142–144` 的 `all_four_research_main` 只檢查角色字串，不能當四個策略均通過驗證的證據。

**六、反面證據與確認不受影響的部分**

| 檢查 | 限定結論 |
|---|---|
| rules 亞洲／倫敦全天 range aggregation | 訊號只在 range 結束後使用；合成前綴檢查通過。不能據 `groupby(day).transform()` 直接判前視。`rules_lab_v1.py:125–145`。 |
| web 前日 range | 日彙總已 shift，再位移訊號一列；未發現同日未來 range 洩漏。`web_strategies_v1.py:68–83`。 |
| LSTM 標準化／early stopping | mean/std 只用 fit_idx；fit 與 stop 已隔 horizon。限此機制確認不受影響。`lstm_h1_v1.py:123–136`。 |
| trend_daily 收益位移 | weights 先 shift 才乘當日 return，未發現把決策日前報酬計入的 M11 同型錯誤。`trend_daily_v1.py:65–69`。 |
| rules／H1 random baseline | 隨機 pick 有經 `trade()`，不適用 M12「完全沒有占用」指控；但抽的是 qualifying rows 數，不能稱成交數嚴格相同。`rules_lab_v1.py:163–170`；`h1_lab_v1.py:98–105`。 |
| Expected-R champion | 既有合成 self-check 通過；未來 reward 改動不影響較早輸出。`gold_expected_r_champion.py:251–288`。 |
| labels 使用未來 | 是合法監督目標；真正要查的是成熟時間、切分與是否流入特徵。XPD、RL、H-013 不因「label 看未來」四字就全數失效。 |
| probe／研究計畫 | 成本快照或配置規劃仍有描述價值；不能擴張成歷史獲利或 production readiness。 |

**七、舊檔與歷史複本**

只追引用，沒有逐一稽核快照。

- **H1 frozen 程式仍在使用**：runner 明確優先載入 frozen code，`h1_runner_v1.py:42–48`；forward checker 也檢查來源，`h1_forward_check_v1.py:55–71`。因此修改 root evaluator 不會自動修復 frozen 評估。
- E-001 仍引用 frozen H1 與 combo／EMA：`exp_edge_decomposition_v1.py:29、35`。其後續結論仍須繼承相應機制限制。
- 舊 long／short 失敗報告仍由 README 引用：`README.md:183`，不是完全無人使用的廢檔。
- 舊貴金屬結論仍由 composite、promotion、model training 使用：`P/build_precious_metals_composite.py:49–52`、`P/build_four_metal_main_promotion.py:67–70`。不能因檔案舊就忽略。
- 歷史複本與報告的精確對應、當時 CLI 參數及模型身份，**尚未逐一查證**。

**八、驗證與最後摘要**

已執行 `.venv` 下的唯讀 AST／合成檢查：

- 54 支指定程式 AST 解析通過。
- M26 標籤跨界、M28 跨商品權重、M29 PF 彙總反例均重現。
- M27 共同時間邊界缺口與 M30 未來成本依賴完成合成反例。
- Expected-R champion 既有合成 self-check 通過。
- 亞洲／倫敦區間規則前綴檢查通過。

| 分類 | 本批摘要 |
|---|---|
| **已確認失效** | 將 test／同 folds 選出的候選當獨立驗證；將歷史末 fold 當新 paper holdout；將平均fold PF當pooled PF；將最差fold DD當連續帳戶DD；將研究角色字串當驗證通過。 |
| **可能受影響** | 貴金屬候選與排名、news straddle、labs 比較、long／short 舊績效，以及承接它們的研究配置。 |
| **確認不受影響** | 僅限上表已列機制：完成區間後使用range、前日range、LSTM fit標準化、trend收益位移、Expected-R未採M19排序等。 |
| **尚未查證** | 真實共享時間交疊、每個候選受影響筆數、修後WR/PF/排名、精確歷史執行版本、paper實際成交合理性與全部資料保存狀態。 |

這批之後仍沒有被任何一批**完整涵蓋**的高價值範圍：

1. **原始資料資格與跨市場共同時間**：各商品資料起訖、缺列、DST、收盤同步、歷史spread與swap身份。本批只查程式及報告，未讀資料。
2. **Gen1–7完整來源與選擇歷史**：本批補查label／champion機制及既有摘要，尚未逐次綁定全部模型、搜尋結果與執行版本。
3. **information-study完整因果鏈**：TICKVOL、macro、Treasury、COT、FX等的發布版本、可得時間、fit／calibration與決策紀錄；前批與本批未形成全面認證。
4. **前推／實盤一致性全鏈**：`codex.py`、four-metal logger／trader的實際logs、重啟補算、成交價與特徵對齊。本批只確認程式差異。
5. **未保存於正式報告的探索**：EMA相鄰參數、combo leave-one-out、recent threshold scan等。摘要有結論，但逐次試驗與執行證據尚未完整追溯。
6. **歷史結果版本綁定與合法重算**：這是所有批次尚未完成的驗收工作；靜態盤點不能替代。

本批未重跑任何歷史績效，不能判定修正後哪些 FAIL、PASS 或候選排名會改變；M26–M31 與上述分類仍待另一位 Agent 覆核。
