# XM 研究記憶（自動產生，請勿手改）

由 `research_memory_v1.py render` 從 `research_memory/ledger.jsonl` 產生。事件數 321；帳本完整性：OK。

分類規則：**已驗證觀察**＝有證據且未撤回；**假說**＝尚未有結論；**失敗**＝被推翻或中止；**資料重複使用**＝評估區間在登錄前已被看過，只能當開發證據。

## 1. 已驗證的觀察

- **O-001** XM GOLD# costs: live spread median 31 points ($0.31, p90 33), commission 0, long swap -78.59 points/night (short +16.81), triple on Wednesday; swap_mode reports 0 but swap is charged  
  證據：gemini_signal_log.csv order fills (114) since 2026-06; MT5 deal history 252 rows; symbol_info; user confirmation
- **O-002** Shadow replay of gemini matches live fills: same 16 trades +0.133R replay vs +0.131R live; score parity 99.9%; replay spread about 6.5 points optimistic  
  證據：forward_reports/20261108_shadow_replay_v1_oct_nov
- **O-003** gemini M1 (0.65) has about zero-to-negative net expectancy: 321 replay trades Jun-Nov 2026, -0.031R, PF 0.93; break-even win rate about 55% with 1.3/1.6 ATR exits; spread is 6-10% of the TP distance  
  證據：forward_reports/20261103_shadow_replay_v1_thr065_jun_nov; STRATEGY_RESEARCH_2026_11.md section 3
- **O-005** Combo A does not transfer: unchanged on 12 other XM markets it is negative or about 0 on 11; on gold with swap its 2014-2023 mean is -0.086R  
  證據：forward_reports/20261111_cross_asset_combo_v1
- **O-007** All earlier 'new information' families (macro event timing, US Treasury real rates, CFTC COT, USD FX pressure, microstructure, TICKVOL) were evaluated only as extra features of the short-horizon (M1, about 90 min) long classifier; their closure says nothing about their native horizon  
  證據：TRAINING_RUNS.md rows 20260906T060148Z, 20260909T140906Z, 20260913T141817Z; gold_generation21_new_information.md; gold_tickvol_information_study.md
- **O-008** Public rule families on gold with XM costs (20 classic rules, 4 web strategies incl. news straddle with slippage, gold/silver ratio, daily 16-asset trend): none positive in both 2014-2023 and 2024+ except the EMA20/50 breakout long  
  證據：forward_reports/20261108_rules_lab_v1, 20261111_web_strategies_v1, 20261111_ratio_lab_v1, 20261105_trend_daily_v1
- **O-009** E-001 的 H1_C_frozen 判定無效：2018-2023 與它的訓練區間（fit 2014-2022、門檻挑選 2023）重疊，+0.44R 時機殘差是樣本內結果。只看樣本外 2024+：H1_C 殘差 +0.083R（CI -0.05~0.21），同月隨機進場有 15% 不輸它，RANDOM_2PCT 對照組自己也有 +0.11R。  
  證據：frozen/h1_C_long_v1/h1_lab_v1.py 第 8 行 splits；training_runs/20261111T111328Z_research_e001_exp_edge_decomposition_v1/report.md
- **O-010** 2024+ 單一區間的時機殘差噪音約 ±0.1R（隨機進場就能得到 +0.11R），幾百筆交易無法分辨 0.1R 等級的時機能力。  
  證據：E-001 RANDOM_2PCT recent_2024_on 列
- **O-011** E-001 與 E-002 在研究程式尚未 commit 的狀態下執行（manifest git_dirty=true，基準 commit c78f0c1），不符合 AGENTS.md 先 commit/push 再計算的規定。兩者都保存了 training_script 快照與 sha256，程式也與預先登記的雜湊相符，所以結果可追溯；但不能宣稱由某個 commit 完整重現。  
  證據：training_runs/20261111T111328Z_research_e001_exp_edge_decomposition_v1/manifest.json、training_runs/20261111T140822Z_research_e002_exp_information_horizon_v1/manifest.json；之後 research_run_v1 改為未 commit/push 時拒絕執行
- **O-012** research_eval_v1.py 在 E-001 執行之後只在檔尾新增 daily_stats()（E-005~E-007 使用），E-001 用到的函式未改；因此目前檔案的 sha256 不等於 E-001 登記值，這是預期的，不代表 E-001 結果被改動。  
  證據：git 提交 2026-11-11 研究治理版本；E-001 preregistration code_files
- **O-016** XM demo 帳戶的 GOLD# swap_mode = 0（SYMBOL_SWAP_MODE_DISABLED），雖然 swap_long 報 -78.59。唯讀檢查 400 天內 575 筆已平倉部位：9 筆跨過伺服器換日（多空皆有，含跨週三三倍夜的多單 2026-04-14→04-16），swap 全為 0。E-001、E-006、E-007 以每年約 7% 的 swap 計成本，對這個帳戶不成立；真實帳戶可能不同，需另行確認  
  證據：read-only MT5 symbol_info and history_deals_get on 2026-11-12 (no orders sent)
- **O-018** E-013（依預先登記判為 supported）：2014-2017 的 VR_day 0.434（CI 0.39-0.49），2018-2023 為 0.932（CI 0.85-1.02），差 0.498（CI 0.41-0.60），週頻差 0.458。逐年 VR_day：2014 0.67、2015 0.45、2016 0.35、2017 0.36、2018 0.69（過渡）、2019-2023 0.88-1.02、2024-2026 1.02-1.16。2018 年前伺服器 0 時與 1 時兩根 H1 合占全部 H1 報酬平方的 58%（各約 29%），2018 年後約 9%；0 時那根只在 2018 年前存在（每日 24 根→23 根，變更月 2018-04）；0 時與 1 時份額相等，呈現換日時段報價先跳開再回歸的型態。RV_H1／Parkinson 2014-2017 為 2.30，之後約 1.0。經變異比調整後，2018-2023 對 2014-2017 的 RV 水準比由 0.465 變為 0.999：所謂 2018 年後波動減半幾乎全部來自這個型態。SPREAD 欄位在 2013-2018 有一半以上為 0（變更月 2018-10），屬成本欄位缺失。XM 自家交叉匯率殘差 2017 下半年 1.49，2018 與 2020 約 0.55，2023 年後約 0.002，品質逐年改善。按預先登記的措辭，這是『與報價雜訊相符的日內反轉過多』，形式上不能排除真實的日內均值回歸；但集中在換日一小時並在下一小時回歸、規模達日變異的一半以上，解讀上指向換日時段的報價瑕疵。外部資料源無法取得，資料源層級差異未判定  
  證據：training_runs/20261112T154049Z_research_e013_exp_data_quality_v1/report.md
- **O-019** 訓練資料稽核（讀程式與紀錄，未重跑）：H1 C（frozen/h1_C_long_v1）以 GOLD# H1 擬合 2014-01-01 至 2022-12-31（依持有期 purge），2023 挑門檻，2024-01-01 起測試。16 個特徵中 ATR_PCT、BB_WIDTH、VOLA_RATIO、BODY_PCT、ROC_5、HOUR_SIN/COS 直接取自 H1 K 棒，標籤是以 H1 ATR 為單位（TP 3.0／SL 1.5）在 H1 高低價上的先觸及，兩者都暴露在 E-013 的換日時段型態（2014-2017 的 0、1 時 K 棒）之下；2018 年前 SPREAD=0，因此以價格的 0.008% 作成本下限。結論：H1 C 的擬合期受影響（約 5 年中有 4 年在 2014-2017、1 年在過渡年 2018），2023 門檻期與 2024+ 測試期不受影響。gemini.py 載入的 gold_long_recent_candidate_xgb.json 由 gold_long_recent_walk_forward.py 以 M1 訓練，資料起點 2025-01-01（驗證 2026-04-01、測試 2026-06-01），高階週期暖機最多回推 760 天（約 2022-12），全部在 2019 年之後，不受 E-013 揭露的問題影響  
  證據：frozen/h1_C_long_v1/h1_lab_v1.py（docstring 與 FEATURES）、frozen/h1_C_long_v1/config.json、gold_long_recent_walk_forward.json（data.start／validation_start／test_start）、gold_recent_walk_forward.py
- **O-020** E-014（2023-01 至 2026-11，47 個月）：(1) 點差異常（滾動 90 天同週內小時 z 前 10%，實際占 16.3%）之後 30 分鐘的波動比 0.965（Sidak CI 0.88-1.05），排除換日時段 0.966，逐年 0.91-1.08，中位數比 1.016，中間價 0.965；控制前 30 分鐘RV 後異常旗標係數 -0.005（CI -0.047~0.044），再控制前 4 小時 -0.013（描述）。異常時的點差平均 22.1 點、其他 18.1 點，點差占典型 30 分鐘波動的中位數 6.8% 對 5.4%：異常點差只帶來直接成本，不預告波動。(2) 成本模型：週內小時中位數（2019-2022 擬合）MAE 比全域中位數 0.945，但 2026 年 1.038，平均成本偏差 2023 +68%、2024 +33%、2025 +37%（點差水準逐年漂移：2023 平均 14.6、2026 25.0 點）；每月以前 90 天重估的版本平均偏差每年都在 ±6.3% 內，但排除換日時段後 MAE 比 1.008、2024 年 1.005：成本主要由近期水準決定，換日時段以外的週內小時結構樣本外不穩。(3) bar SPREAD 欄位是該分鐘 tick 點差的最小值（在點差有變動的 115,173 分鐘中吻合 99.8%），tick 平均／bar 平均 1.21，以 bar 欄位估成本會低估約 21%。demo 帳戶 1,162 筆成交對成交前最後一筆 tick（中位延遲 24 ms）幾乎沒有滑價（平均 -0.04 點，僅 0.17% 不利），成交時報價點差中位數 29、p90 33 點；這是 demo 成交，不代表實盤。(4) 描述：2018-10 欄位缺失 11.9%（第一筆有效 2018-10-10 16:40），2019 年起幾乎無缺失；2020 年點差 p99 257 點；時段中位數換日 24、亞洲 20、倫敦 19、紐約 18 點；超過週內小時 p99 的連續段落罕見（每 100 交易小時 0.29 段，中位 2 分鐘，最長 11）；換日點差尖峰在伺服器 0／1 時，2021-2022 冬季在 23 時（季節性時區差異，原因未判定）；所有 bar 對齊整分  
  證據：training_runs/20261116T153137Z_research_e014_exp_spread_cost_v1/report.md
- **O-021** E-015（前向 2025-01 至 2026-11，242 個抽樣交易日，33 萬分鐘，23 個月）：(1) 進場上界 C95（近 90 天第一筆報價點差的95 分位，換日與其他時段分開）覆蓋率 0.957（Sidak CI 0.923-0.979；3 個月區塊 0.917-0.979），2025 0.966、2026 0.947，換日 0.956、整點 0.932，未覆蓋成本占比 2.75%，上界／實際 1.27，通過；但最差月份 2026-03 只有 0.763、最差季 2026Q1 0.870。D95（水準調整）也通過（覆蓋 0.959，最差月 0.832）。B95 不分時段時換日只覆蓋 0.736，未通過。(2) 出場（+60 分鐘）上界 E95x（進場前最後報價 × 近 90 天出場／報價比值的 95 分位）覆蓋 0.955（CI 0.946-0.963），最差月 0.922，跨過每日休市的出場 0.926，未覆蓋成本 1.52%，上界／實際 1.43，通過；C95x、D95x 未覆蓋成本 3.9% 超過 3% 門檻。(3) 平均數規則不是上界：近 90 天平均 × 1.21覆蓋只有 0.683（換日 0.434），×1.5 為 0.973 但換日 0.798，×2 為 0.984 但上界／實際 1.98 過於保守。(4) 非換日時段超過當日水準 2 倍的尖峰（1,819 分鐘）進場上界全部漏判，出場上界漏判 66%：spikes_covered 皆為 false。(5) tick 平均／bar 欄位比值：校準期 1.224、前向 1.193，逐年 2023 1.253、2024 1.213、2025 1.211、2026 1.178（逐年下降但在 ±10% 內），換日時段 1.319；依規則判定穩定，但趨勢向下。換日尖峰小時 95 個月中 98.9% 落在伺服器 23／0／1 時（例外 2025-07 為 2 時），固定旗標成立。(6) demo 581 筆來回損益 100% 等於成交價差（點差已含在成交價中，另扣點差會重複計算），佣金、手續費、隔夜利息皆為 0；1,162 筆成交對報價的不利滑價平均 -0.04 點，成交時報價點差中位數 29、p95 33 點；gemini 成交所在分鐘的進場覆蓋率只有 0.910（低於整體），出場 0.940。demo 成交不代表實盤；2025+ 曾在 E-014 被看過，證據等級 development  
  證據：training_runs/20261117T021737Z_research_e015_exp_cost_bound_v1/report.md
- **O-022** 兩個 Demo runner 在 MT5 連線中斷後都不會重連，只會無限重複錯誤到被手動重啟：h1_runner_v1 自 2026-11-14 08:22 UTC 起 5,982 列 IPC send failed，11-15 17:36 程序結束後未再啟動，H1 C 前推從此沒有實盤資料；gemini 有 3 次 account_info failed 迴圈（11-14 08:22→11-15 17:36、12-06 05:10→12-08 01:03、12-12 18:03→12-14 16:10），都從週末開始。gemini 9/1–12/11 每週 session 分鐘涵蓋率 0.22–0.93（滿值約 0.93）。前推績效與重播比較必須區分『程式停機』和『策略不交易』。h1_runner 已加重連（commit eea1fbe，未重啟）；gemini 的修改待使用者核准。  
  證據：h1_runner_signal_log.csv；runtime_logs/demo_foundation_v1/*/events.jsonl；gemini_signal_log.csv；RESEARCH_SESSION_2026_12_17.md
- **O-023** H1 C 凍結後前推（cutoff 2026-11-04 16:19 UTC 至 2026-12-17 03:00，696 根 H1，凍結模型與程式只讀行情計算）：43 筆訊號，勝率 27.9%，平均 -0.163R（95% CI -0.57~+0.24），PF 0.77；同期一直做多 65 筆 -0.287R（CI -0.60~+0.02）。STRATEGY_RESEARCH_2026_11 §6 事前條件『30–50 筆新交易、平均 R > 0 且贏過一直做多』：贏過一直做多，但平均 R < 0，未達成，不考慮真實帳戶。訊號以每根 bar 計，48 小時持有可能重疊，與開發期計法相同；runner 實際一次只持一單。區間為黃金回檔期，CI 很寬，不能據此判定 H1 C 無優勢。  
  證據：forward_reports/20261217_111532_h1_C_forward/summary.json；STRATEGY_RESEARCH_2026_11.md §6
- **O-024** 更正 O-023（Codex 審查 T-001 第 1 輪指出，已核對）：(1) 凍結的 trade() 本來就一次只持一單，模型與一直做多都是，O-023 說『可能重疊』是錯的；(2) 43 筆是凍結程式在前推資料上的模擬交易，不是 Demo 實際成交；(3) 『贏過一直做多』只是平均 R 較高，沒有統計檢定；(4) 95% CI 是忽略時間相依的常態近似；(5) 『黃金回檔期』是事後描述，沒有驗證。O-023 『平均 R < 0、未達 STRATEGY_RESEARCH_2026_11 §6 條件』的結論不變。  
  證據：frozen/h1_C_long_v1/strategy_lab_v1.py:73；AGENT_TASKS.md T-001
- **O-025** T-001（事前宣告 v2 commit e9e9518，在計算前；Codex 審查兩輪）：H1 C 凍結後前推 2026-11-04 17:00 至 12-15 01:00（648 根可進場 bar，固定終點 12-17 03:00，每根進場都有完整 48 根後續 bar），模型 190 個訊號、一次一單成交 43 筆，平均 -0.163R；同樣抽 190 個隨機訊號 2,000 次（seed 20261217）：隨機平均 R 中位數 -0.285（5–95 百分位 -0.411～-0.153），隨機成交數中位數 50（37–62）；Δ = +0.122R，單尾 p = 135/2001 = 0.0675 > 0.05，依事前判定為『本次未顯示優於隨機』。不能解讀為 H1 C 沒有優勢（約需 0.5R 差異才有 80% 檢定力），也不能解讀為有優勢；模型本身平均 R 仍為負。隨機基準不保留訊號聚集結構，屬探索性結果。Codex 用 bars 快照獨立重算，得到相同的 p 與 Δ。  
  證據：forward_reports/20261217_113044_t001_h1c_random_baseline_r2/summary.json（含 SPREAD、分數、r 的快照）；forward_reports/20261217_112707_t001_h1c_random_baseline/summary.json（第一次執行，快照缺 SPREAD／分數）；h1_forward_random_baseline_v1.py commit 43cda7c
- **O-026** T-006（Codex 主導，Claude 審查兩輪；事前宣告由 Codex 在計算前寫出，分類規則有一處在看到資料後修正，已揭露）：重播目前規則 2026-09-01～12-12 共 237 筆，實際成交 67 筆。gemini signal log 在 session 內每評估一根 bar 寫一列：程式有紀錄的小時，9 月平均只評估 75.7% 的分鐘、10 月 73.9%，11 月 99.6%、12 月 99.8%（舊版等第 0 秒才評估，c78f0c1 改為輪詢；commit 日期不等於部署日期）。69 筆無實盤列的重播交易中，41 筆前後 30 分鐘完全沒有紀錄（評估中斷；只有 5 筆有 runtime_error 佐證），28 筆是程式在跑時漏評估的單一分鐘。但這 69 筆中有 59 筆分數低於 0.75 且在 11-04 前，當時實盤門檻可能會拒絕，因此不能全算執行流失。最小手數直接擋掉 9 筆（重播平均 +0.61R，n 小）。判定：嚴格因果為 Unknown（直接證據口徑 7.91%）；事後敏感度『評估中斷＋最小手數』28.25%。可行動的結論：11 月起漏評估已解決；剩下的流失來源是停機（重連修改待人工）與最小手數（風險設定待人工）。  
  證據：research_evidence/agent_tasks/T-006_codex_round1.md；AGENT_TASKS.md T-006 紀錄；forward_reports/20261216_225554_replay_current_sep_dec/comparison.csv；gemini_signal_log.csv
- **O-027** T-007（Codex 稽核實盤模型 gold_long_recent_candidate_xgb.json 的訓練程式，Claude 核對，Codex 第 2 輪確認 Claude 的延伸）：沒有找到未來資料洩漏或用 test 選門檻，train 邊界 purge 足夠。確認 4 項訓練／評估缺陷：(1) 訓練把 31 個特徵整組 shift(1)（gold_recent_walk_forward.py:145），所以訓練第 t 列用 bar t−1 的特徵、以 bar t 收盤進場；實盤用剛收完的 bar t 特徵。模型學的特徵比實盤餵的舊一筆，這是不一致，不是洩漏。(2) 高階時框在此之前已先 shift 一根再 merge，邊界上又再舊一分鐘。(3) 原回測的 max_hold=90 是 90 列資料，不是 90 分鐘，有缺口時持有會比實盤長。(4) 報告裡的『+10 點成本壓力測試』只比基準多 5 點，因為基準的 extra_cost_points 已經是 5。影響：該模型當初的驗收數字（含成本壓力測試）比字面上寬鬆；第 1 項的實際影響由 T-008 量化。這些只影響重訓時的修正清單，不授權修改正式模型。  
  證據：research_evidence/agent_tasks/T-007_codex_round1.md；research_evidence/agent_tasks/T-007_codex_round2.md；AGENT_TASKS.md T-007 紀錄；gold_recent_walk_forward.py:134-145；barrier_classifier_strategy.py:45,571,607；barrier_final_train.py:41；gold_long_recent_walk_forward.py:218
- **O-028** T-005（Claude 主導，Codex 審查兩輪，事前宣告）：期間 2026-09-01～12-12，gemini M1 用目前規則，嚴格語義（出場那一分鐘仍算持倉），額外成本 0.085。模型 214 筆，2.10 筆／日，勝率 52.8%，−0.045R，PF 0.91。同一組 RSI 候選的循環平移虛無，中位數 −0.165R；Δ=+0.120R，單尾 p=0.0225（可偵測差異 0.100R），依事前規則判『增量時機價值（探索性）』。限縮的解讀：在已檢視過的開發區間、指定成本和平移基準下，呈現相對優勢；拿掉冷卻規則後 Δ 只剩約 +0.037（描述性），所以優勢大多來自訊號聚集與持倉／冷卻路徑的互動。這個結果尚未證明在控制時段後、或在新資料上仍有增量時機能力；和 T-001 一起看並做多重檢定校正後，已不顯著（0.045～0.067）。結論和 H1 C 一樣：模型挑時機比隨機好，但候選池本身是負期望（全部 RSI 候選都進場是 −0.153R），扣成本後平均 R 為負。相對優勢不等於可獲利；要轉正，必須改變候選池或出場結構，而不是再調時機。  
  證據：forward_reports/20261217_125452_t005_gemini_shift_null_v22/summary.json；AGENT_TASKS.md T-005 v2–v2.2 事前宣告、結果與審查；research_evidence/agent_tasks/T-005_codex_round2.md；gemini_random_baseline_v1.py（commit fc51706）
- **O-029** 舊語義重播的前視偏誤（Claude 發現，Codex 驗證並限縮）：shadow_replay_v1.execute 的舊語義（exit_occupies_bar=False）在出場那根 bar 的開盤時間就釋放持倉，允許在上一筆 TP 出場的同一分鐘以開盤價再進場。目前規則 9/1～12/12 的 237 筆中有 56 筆屬於這種情況，平均 +0.230R，勝率 67.9%；其餘 181 筆平均 −0.020R。改用嚴格語義重跑是 217 筆、−0.033R，接近同期實盤的 123 筆、−0.048R。其中 55 筆的開盤價還沒到 TP，等於用『該分鐘會漲過 TP』來釋放持倉；另 1 筆開盤已越過 TP，是反例。實盤在 TP 先成交後，同一分鐘仍可能進場，但用的是當下 tick 價，所以嚴格語義是保守的分鐘級近似。這次只證明『這一份重播』被高估；其他用舊語義做的重播（例如 v1 重播 +0.007R），其正值也應視為可能被高估，結論要等嚴格語義重跑。原訓練回測（barrier_classifier_strategy.py）沒有同一列再進場的問題。  
  證據：forward_reports/20261216_225554_replay_current_sep_dec/comparison.csv、summary.json；forward_reports/20261217_125452_t005_gemini_shift_null_v22/summary.json（semantics_change）；shadow_replay_v1.py execute 的 exit_occupies_bar；research_evidence/agent_tasks/T-005_codex_round2.md 第 3–5 點
- **O-030** T-008（Claude 主導，Codex 審查事前宣告與結果）：期間 2026-09-01～12-12，實盤模型 gold_long_recent_candidate_xgb.json，比較兩種對齊：A 是實盤現行，B 是訓練的對齊。抽樣 300 列，B 的特徵和訓練程式算出的相符（取整到 6 位；缺口和邊界沒有分層驗證）。事前規則判定『實質不一致』：有訊號的 bar 中，39.7% 決策不同；交易集合 Jaccard 0.076。事後診斷：在連續分鐘上，B(t) 的分數約等於前一分鐘的 A（相關 0.999），所以訓練對齊大致等於『實盤的決策晚一分鐘執行』；但在高階時框換棒時（整點相關 0.964）以及交易路徑上並不等價。逐 bar 差異大，主因是訊號每分鐘都在閃動。期間平均 R：A −0.045、B −0.075，但誰比較好會隨月份翻轉，不能據此判定錯位造成實盤經濟損失，也不能說沒有損失。重訓時，要把特徵截止時間、高階時框收盤可用時間、標籤進場價、執行時點四者統一定義，不只是拿掉一個 shift。不授權修改正式模型。  
  證據：forward_reports/20261217_125452_t008_feature_lag/summary.json；AGENT_TASKS.md T-008 事前宣告、修正、結果與審查；research_evidence/agent_tasks/T-008_codex_round1.md；feature_lag_check_v1.py（commit 096b086）
- **O-031** T-010（Claude 主導，Codex 審查；固定既有出場的成本加回診斷）：gemini 目前規則，嚴格語義，額外成本 0.085，2026-09～12 共 214 筆，淨 R −0.0446。每筆模型成本 0.058R，其中點差 0.044R、額外成本 0.015R。在出場固定的前提下把成本加回，平均 R 為 +0.0136，95% 區間 [−0.108, +0.135]（t 分布；按交易日群聚修正後為 [−0.119, +0.146]），判『無法區分』。成本前期望是正是負無法分辨；這個分析也不代表完全零成本策略的表現，不能把虧損歸因到候選池、時機或報酬結構。實務含意只有一點：要在目前的點差下轉正，平均毛 R 必須高於約 0.06R／筆，而現有資料無法證明這組訊號做得到。  
  證據：forward_reports/20261217_125452_t008_feature_lag/trades_A.csv；AGENT_TASKS.md T-010 事前宣告、結果與審查；research_evidence/agent_tasks/T-010_codex_round1.md
- **O-032** T-009（Claude 主導，Codex 審查；修正 O-029 的範圍）：v1 設定（git 152b05a）的重播，改用嚴格語義（出場那一分鐘仍算持倉；timeout 例外）重跑 2026-05-18～12-12，未加額外成本。v1 實盤期 248 筆 +0.122R（舊語義 269 筆 +0.107R）；after_v1 289 筆 +0.020R，PF 1.05（舊語義 309 筆 +0.007R）；嚴格語義 9 月為 −0.397R。修正後 v1 的 R 反而略高，和 gemini 目前規則的方向相反。所以舊語義的前視偏誤方向取決於規則和執行路徑，不能把舊語義結果一概當作高估或上界；O-029 中應撤回的是『必然高估』，『可能高估』仍成立。依事前規則，只記為『修正後 v1 重播為正』，不據此建議退回 v1：區間已檢視過、沒有加 0.085 的點差差距、分段不穩定，而且重播和實盤的交易集合落差很大（成對 47 筆：重播 +0.012R，實盤 +0.050R），執行對齊尚未證明。順帶修正：嚴格語義原本也擋掉 timeout 出場的那一分鐘，現已改為在開盤釋放；已提交的數字不受影響。  
  證據：forward_reports/20261217_130439_t009_replay_v1_strict/summary.json；forward_reports/20261216_225554_replay_v1_config/trades.csv；AGENT_TASKS.md T-009 事前宣告、結果與審查；research_evidence/agent_tasks/T-009_codex_round1.md
- **O-033** T-014（Claude 主導，Codex 審查）：H1 C 的 validation／test 交界原本沒有 purge（追蹤表 M7）。前置檢查通過：不 purge 時完全重現原報告。共有 9 個 validation 進場列的持有窗跨進 2024-01-01。purge 之後，固定模型的四個候選（top 0.5／1／2／5%）彙總都不變，仍選 top 2%、門檻 0.6094。Codex 確認 purge 條件用 > 是正確的。結論限於『這個固定模型、這四個候選，邊界 purge 不改變選擇』。原本寫的『9 列都沒成為實際交易』已撤回，因為沒有逐筆比較，只比了彙總。這個結論也不恢復 2024 之後資料的獨立樣本外地位。  
  證據：forward_reports/20261217_153824_t014_h1c_boundary/summary.json；h1c_boundary_purge_check_v1.py；AGENT_TASKS.md T-014 事前宣告、結果與審查；research_evidence/agent_tasks/T-013_codex_round1.md（T-014 段）
- **O-034** T-015（Claude 主導，Codex 審查）：strategy_lab_v1.first_touch 遇到跳空穿過停損時，仍按停損價記 −1R（追蹤表 M9）。對 H1 C，只把『SL 出場 bar 開盤時已穿過停損價』的成交改按開盤價計，交易集合和持倉路徑不變。開發 test 期（2024-01-01 到凍結日）：268 筆中有 160 筆 SL 出場，其中 2 筆跳空，都是週末跳空，R 分別改為 −1.127 和 −1.090。平均 R 變化 −0.0008，PF 從 1.270 變成 1.269。前推期（到 12-17 07:00）：43 筆中有 31 筆 SL 出場，0 筆跳空。依事前規則判為『影響小』，兩段都先重現參考數字才做判定。不涵蓋一般滑價、tick 點差、TP 跳空和其他策略，也不代表 H1 C 有經濟可行性：前推期是 −0.163R。  
  證據：forward_reports/20261217_155301_t015_h1c_gap_fill_v11/summary.json；h1c_gap_fill_check_v1.py；test_h1c_gap_fill_check_v1.py；AGENT_TASKS.md T-015；research_evidence/agent_tasks/T-013_T-015_codex_round2.md
- **O-035** T-011 第 2a 批（Codex 稽核，Claude 讀碼抽查確認 M13、M14、M16、M18）：24 支 barrier_*.py 共用一套 evaluate→simulate_barrier 評估器。M1、M7、M8 未出現在這條路徑，也沒有「同 bar close 進場又用該 bar 高低判出場」的情況。另外新增六個機制：M13 meta／overlay 訓練區沒有 purge，標籤用到 test 價格；M14 有 12 支 sweep 用 test／holdout 篩選或排名；M15 meta 用樣本內預測選參，optimize 把訓練區稱為 validation；M16 原始 ATR 被再 shift 一列，標籤和評估的距離不一致；M17 分段重跑時每段強制平倉；M18 DD 只看已實現 balance，而且除以初始資金。已確認失效的只有 barrier overlay、high_win_profit、GOLD axis smoke test 這三類「有獨立 validation／test 證據」的說法；歷史績效數字和規則本身都歸為『可能受影響』，沒有重算。  
  證據：research_evidence/agent_tasks/T-011_codex_batch2a.md；LOOKAHEAD_AUDIT_TRACKER.md M13–M18
- **O-036** T-011 第 2b 批（Codex 稽核 Gen8–21，Claude 讀碼抽查確認 M19、M20、M21）。新增三個機制。M19：Gen15／16／18 每天先把整天的訊號依分數排序再取前 K 筆，上午的選擇取決於下午才出現的分數，是前視。M20：ledger 執行器沒有限制出場必須落在評估切片內。M21：Gen21 直接沿用舊的 forward protocol，裡面的 cutoff 2026-09-01 已是污染資料。已確認失效的有三項：Gen16／17『validator execution PASS 就能排除前視』的說法、舊 cutoff 目前仍可當 untouched gate 的說法、重複使用的 selection folds 可以當新樣本外證據的解讀。Gen8–21 的候選原本全部 FAIL，數字本身歸為『可能受影響』，沒有重算；所以這批稽核不會讓任何失敗變成成功，也沒有推翻任何正面結論。反證：Gen12–14 的事件先依持倉去重才切分，不算洩漏；Gen16 之後的 validator 自己就把污染和多重檢定判為 FAIL，不能一律指控它們重新包裝樣本外證據。  
  證據：research_evidence/agent_tasks/T-011_codex_batch2b.md；LOOKAHEAD_AUDIT_TRACKER.md M19–M21
- **O-037** S4 證據鏈前視稽核：新增 M22（內部切分用 B0 樣本內分數決定樣本資格）、M23（伺服器時間當 UTC 用於日界與時段）、M24（availability 工具沒有阻擋受保護路徑，修好前不得執行）、M25（研究 gate 在負期望下仍可標 TARGET）。S4 候選數字與排名可能受影響（M9、M10、M23、M22），修正後是否改變尚未查證；certification PASS 不能證明資料未見；S5 執行器沒有 M1、M4、M6、M19。  
  證據：T-011 第 2c 批：research_evidence/agent_tasks/T-011_codex_batch2c.md（Codex 稽核）＋ LOOKAHEAD_AUDIT_TRACKER.md M22–M25（Claude 讀碼覆核）
- **O-038** barrier 基準與 meta overlay 在 test 切片（2024-07-25～2026-05-08，開發期）上，V0 原評估器完全重現 VERSION_LOG（277 筆 PF 1.606；274 筆 PF 1.703）。只改成盤中高低價出場（同根先算 SL）後，基準 PF 1.044（額外成本 10 點為 1.004）、overlay PF 1.092（1.057），296 筆。依事前規則歸 B（邊緣），不是 OOS 證據；V1 會連帶改變交易集合，不是逐筆比較；M9、M10、M14 未修，影響方向未量化。  
  證據：T-019：barrier_recheck_v1.py、forward_reports/20261217_t019_barrier_recheck/result.json；Codex 審查 research_evidence/agent_tasks/review_queue_codex_round1.md
- **O-039** XM GOLD# 2019-01～2026-05 的 M1：以持倉期間高低區間為 1R，每筆成本（bar 點差＋0.085）的 R 值隨持倉時間下降。持倉時間每長約 4 倍，大約減半；2026 年逐筆中位數為 5 分 0.052、60 分 0.015、1 天 0.003；全期 5 分 0.23、1 天 0.012。描述性，不代表長尺度有毛優勢，也不能取代以事件為條件的成本。  
  證據：T-020：cost_hurdle_by_horizon_v1.py v1.1、forward_reports/20261217_t020_cost_hurdle_v11/；Codex 審查同上
- **O-040** 更正：「RISK_PER_TRADE 0.5% 約跳過 2/3 進場」在現有資料上無法重現。以 214 筆嚴格語義交易、最小手數與步進 0.01、風險倍率 1 的簡化假設，0.5% 的跳過比例為：餘額 1,781.01 時 1.87%（複利 2.80%）；餘額 1,000 時 40.2%。此組交易平均 −0.045R，提高風險只放大虧損與回撤（2% 時最大回撤約 33%）。  
  證據：T-017：risk_sensitivity_v1.py v1.1、forward_reports/20261217_risk_sensitivity_v11/；Codex 審查同上
- **O-041** 其他實驗程式與貴金屬研究的前視稽核：新增 M26（貴金屬標籤先在完整序列建立，訓練切片沒有 purge）、M27（共享模型各商品按列數比例切分，沒有共同時間 cutoff）、M28（共享模型合併商品後才計算向後看的樣本權重）、M29（各 fold PF 等權平均，不能當 pooled PF）、M30（news straddle 用事件後點差決定事件前掛單）、M31（four-metal 紙上前推的進場價與點差時點不一致）。貴金屬候選、各實驗程式與舊 long／short 研究的數字都可能受影響，修正後是否改變尚未查證；平均 fold PF 當 pooled PF、歷史末 fold 當紙上 holdout、研究角色字串當驗證通過，這三種解讀已失效。  
  證據：T-011 第 2d 批：research_evidence/agent_tasks/T-011_codex_batch2d.md（Codex 稽核）＋ LOOKAHEAD_AUDIT_TRACKER.md M26–M31（Claude 讀碼覆核）
- **O-042** H-012 成本校準（只估成本，沒有計算事件後價格）：MT5 GOLD# tick 2023-08-04 至 2026-09-01（1.98 億筆），bar SPREAD 等於該分鐘 tick 最小點差 99.81%，CSV 與 MT5 重疊期 SPREAD／OPEN 100% 相同。下一分鐘第一筆報價 ÷ 同分鐘 bar 欄位的平均成本比：一般分鐘 1.204 [1.198, 1.210]；急動（|C−O| > 3 ATR，60 分鐘去重，排除跳空）1.346 [1.324, 1.371]，逐筆 p90 1.67；低流動時段（伺服器 23、0、1 時）急動進場 1.450 [1.374, 1.532]，逐筆 p90 2.06；出場若用「≥ 目標的第一根」並跨每日休市，+60 分鐘 1.88 [1.73, 2.06]，逐筆 p90 3.87。倍數隨急動程度單調上升（≥ 6 ATR 為 1.93），2024、2025 年穩定（1.374／1.373）。依事前規則，D-020 的 1.21 在急動環境下低估；這只限定為『事件下一分鐘報價 ÷ bar 欄位』，不否定 D-020 整套成本模型。低流動小時（tick 數 ≤ 全時段中位數 50%，2018–2025 每年成立）為 23、0、1 時；依點差缺失規則，開發期起點為 2018-11。近期倍數用到 2018–2022 只是估計成本情境，實際倍數能否移轉未驗證。H-012 草稿 v3 的證據範圍修改待使用者核准。  
  證據：T-024 v1.1（h012_cost_calibration_v1.py；forward_reports/20261217_t024_h012_cost/result.json；Codex 2 輪審查 research_evidence/agent_tasks/T-024_codex_round1.md、review_r2_T024_T026.md，第 2 輪 PASS）
- **O-043** 日線趨勢狀態的選時價值（MT5 GOLD# D1 2014-01 至 2026-08，開發資料）：三個事前固定的只做多／空手規則（252 日報酬 > 0、收盤 > 200 日均線、63 日報酬 > 0）在基準成本下，沒有提供支持選時價值的證據。相對等曝險常數，全期 Sharpe 差 −0.097／−0.050／−0.038，CI 都跨 0；月區塊打亂 ≥ 規則的比例 0.57／0.43／0.33。這不等於證明選時價值不存在：S1 在 2024–2026 沒有空手日；swap ×2 時 S2／S3 的差轉為 +0.034／+0.058。描述：空手狀態之後的下一日平均報酬沒有明顯較低（S1 4.79 對 4.92 bp）。swap_long −74.84 點／晚，以常數比率計（執行時報價 ÷ 4449.02），每晚 −1.68 bp，計入週四三倍一年約 −5.9%，是長期做多的主要成本。目前不建議把日線趨勢當作只做多系統的不交易閘門。  
  證據：T-026 v1.1（daily_trend_state_v1.py；forward_reports/20261217_t026_daily_trend_state/；Codex 2 輪審查 review_r2_T024_T026.md、review_r3_T025_T026_T027.md，第 2 輪 PASS）
- **O-044** barrier 基準（FINAL_PARAMS，V2 語義，test 2024-07-25 至 2026-05-08，已看過的開發資料）的選時與成本拆解。模型機率整段循環位移 500 次：觀測 PF 1.087，虛無中位數 0.740，單尾 p = 9/501；但位移打亂了機率與時段過濾的對齊（虛無交易數中位數 181，觀測 296）。看過結果後新增的探索性檢定 T-025b：整週位移 93 次，保留星期與鐘面時刻，觀測 PF 高於全部位移（名目排名 1/94，虛無中位數 0.674）；但虛無交易數 210–292 全部低於 296，訊號留存率 0.90，也打亂了跨週狀態，所以不能單獨識別日內選時，也沒有控制模型選擇、多重比較和 test 重用。成本拆解（93 次整週位移）：成本約 0 時觀測 PF 1.439、虛無中位數 0.932；bar 點差時 1.130 對 0.719；bar 點差 + 5 點時 1.087 對 0.674。在目前的資金管理下，加入點差後平均每筆損益從 +4.71 降到 +0.92，約少 80%；這包含部位與風控路徑的變化，不是純直接成本。點差 × 1.204 + 5 點時 PF 1.050，每筆 +0.31。結論：模型相對隨機有優勢，但淨期望被成本壓到接近 0；出場結構的影響尚未分離。  
  證據：T-025、T-025b、T-027（barrier_timing_null_v1.py、barrier_week_shift_v1.py、barrier_cost_decomp_v1.py；forward_reports/20261217_t025*、t027*；Codex 審查 review_r3_T025_T026_T027.md、review_r4_T025_T027_T028.md，第 2 輪 PASS）
- **O-045** T-033（開發期診斷，barrier test 2024-07..2026-05，已看過）：原設定的整套風控（回撤降倉、連虧降倉與暫停、rolling PF 降倉、每日虧損鎖）相對無風控，使日 Sharpe 下降 1.23（週群集 CI [−1.96, −0.51]，Holm p 0.003），最大回撤只相對下降 7.7%；依事前規則歸為 B（不必要地削弱優勢）。rolling PF 降倉是單項最大來源。排除 2026Q1 後仍為 −1.05（事後）。反比停損與固定手數的 Sharpe 差 +0.22（CI 跨 0，D）；gemini 兩段方向相反。p1 在門檻以上未檢出與 R 的單調關聯。1,000 美元帳戶加 0.01 手下限時，68/461 個訊號段無法下單，PF 1.05→0.998。限制：單一路徑與期間、固定路徑 bootstrap、風控參數可能曾在 val 上調整；不構成停用正式風控的依據。  
  證據：AGENT_TASKS.md T-033；forward_reports/20261218_t033_sizing_risk_ablation/；sizing_risk_ablation_v1.py；Codex r1 FAIL 9 項已修正，r2 PASS（research_evidence/agent_tasks/T-033_codex_round2.md）
- **O-046** T-034（開發期診斷）：rolling PF 降倉（近 30 筆、≥18 筆、PF<1.15、×0.5，barrier 與 gemini.py 相同）的前提『近期 PF 低→下一筆較差』，在 barrier 無風控路徑與 gemini 兩段（共 780 筆）合併檢定為無法判定：觸發−未觸發 +0.008R，週群集 CI [−0.092, 0.119]（觸發狀態跨週延續，CI 涵蓋率未驗證）；三系統方向不一。barrier 從 19 個起始月重開 1,000 美元帳戶，『全部風控−無風控』日 Sharpe 差皆為負（中位 −1.47），但路徑共用 2026Q1 尾段，未排除其影響。前推等效性檢驗規劃需約 550–680 筆新 gemini 交易。  
  證據：AGENT_TASKS.md T-034；forward_reports/20261218_t034_guard_premise/；Codex r1 FAIL 5 項（措辭）已修正，r2 PASS（research_evidence/agent_tasks/review_r6_T034_T035_T036.md）
- **O-048** T-031／T-032（開發期描述，事後產生）：T-031 在 gemini 214 筆（2026-09..12）依停損距離排序三分組，遠組淨 R +0.128、近組 −0.183；所用毛 R 是把成本加回到已含成本出場路徑上的描述量，不能代表零成本優勢，H-VOL 僅為假設。T-032 在不重疊的 gemini v1 重播（2026-05-18..08-31，253 筆）以事前切點檢定，毛 R 遠減近 +0.006，CI [−0.312, 0.319]，單尾 p 0.473：依事前規則無法判定（不能稱為不重現）；計算是否發生在宣告之後無法證明；期間內混有 5/29 前後的 TP 設定差異。價格成本固定時成本 R 隨停損距離下降是機械性的，但不能據此認定 PF 差異主要由成本造成。  
  證據：AGENT_TASKS.md T-031、T-032；forward_reports/20261217_t032_hvol_gemini_v1/result.json；Codex r1 FAIL（數值可重現，措辭與解讀問題）已更正，r2 PASS（research_evidence/agent_tasks/T-031_T-032_codex_round1.md、_round2.md）
- **O-049** H-012 (E-019) independently cross-validated by Codex: 590 events, 60-min base net reversion -0.6289 USD/oz (day-cluster bootstrap CI [-0.905,-0.403]), break-even spread multiplier 0.056; gross reversion +0.225 (CI crosses 0); negative also without swap (-0.526). Refuted under the registered ESTIMATED-cost scenario; development evidence only.  
  證據：training_runs/20261218T084806Z_research_e019_exp_h012_v1; research_evidence/agent_tasks/H-012_E019_codex_crossvalidation.md
- **O-050** Broker server-clock bug impact (Codex read-only assessment): replay/bar-based conclusions T-009/T-010/T-031..T-038, O-002, O-026 unaffected (consistent bar clock, ID-based matching). 10 items need recomputation before their time-based reading is reused: forward_edge_diagnosis_v3 UTC session buckets (36/89 trades change 8h bucket) and daily/monthly groupings (19 exits change day), data_quality_v4 'UTC accepted 89/126', E-014/E-015 fill diagnostics (end=now_utc misses tail fills), live daily-loss/cooldown/RG/timeout behaviour vs replay equivalence, O-037 S4 day-boundary reading.  
  證據：research_evidence/gemini_server_clock_impact/codex_impact_assessment.md
- **O-051** gold_long_train_v2 research retrain (run 20261218T085516Z, Codex review PASS): proposal and original gates FAIL. Test 2026-06-01..12-12 (development diagnostic, already inspected): v2 selected (thr 0.75/TP0.9/SL2.0/90m) 28 trades PF 0.95 mean R -0.016 (validation 16 trades PF 3.15: small-sample selection); incumbent model + current rules on the corrected executor 381 trades PF 0.806 mean R -0.097. Decomposition (a) execution-side and (c) reselection effects not computable; (b) +0.081R mixes all factors with -93% frequency. T-009's +0.067R belongs to a different strategy (barrier v1 config) and does not show the current rules have positive expectancy.  
  證據：training_runs/20261218T085516Z_gold_long_train_v2; RETRAIN_PROPOSAL_GOLD_LONG_V2.md §14
- **O-052** T-041 (Codex r3 PASS; development, old T-009 trade sequence with current gemini sizing, not a full production replay): with USE_META_OVERLAY False (meta 1), RISK 0.5% and RG x0.5, the effective 0.25% risk occurs only while RG is active (52% of decisions). At balance 1781, 94/537 (17.5%) candidates are skipped for the 0.01 minimum lot (32.3% when RG on, 1.6% when off); skipped mean R -0.023 vs taken +0.086, difference CI [-0.324, +0.044]: effect of this hidden low-volatility filter undetermined. Balance 2500 still skips 4.3%. Unconditional round-up raises realised risk to several times the limit and is not admissible. T-039's 31% was correct under its own fixed-0.25% assumption (33.3% with spread).  
  證據：research_evidence/sizing_minlot_ablation_v1/; AGENT_TASKS.md T-041
- **O-053** gemini 的模型與策略身分（H013_PREREG_DRAFT_V2.md §4）：存檔模型 gold_long_recent_candidate_xgb.json（sha256 2dc32e3b…a755f2）以 TIME_DT < 2026-06-01 擬合，2026-04..05 的門檻選擇期也在訓練資料內；模型檔與 2026-08-25 報告的對應是時間戳推定，不是雜湊綁定。門檻在 2026-10-26（→0.70，003c2ff）與 2026-11-11（→0.65，c78f0c1）調整，依據未記錄，視為設定選擇用資料。2026-05-15..08-24 的 92 筆 demo 進場下單模型為 Unknown，08-25 之後最多約 68 筆可歸屬現存模型（11-17 的舊盤點）。策略身分還需同時記錄門檻、特徵時間與執行語義（O-027／O-030：兩種特徵對齊下交易集合 Jaccard 0.076）。任何用 demo 交易做的檢驗都必須按模型與設定版本分層。  
  證據：H013_PREREG_DRAFT_V2.md §4; research_evidence/agent_tasks/T-012_codex.md; git log gemini.py; training_runs/20260929T160233Z_gold_s4_source_binding_validator_repair_v1/source_binding_records_v1.json
- **O-054** 伺服器時鐘錯誤的 10 項受影響分析已重算（T-042，Codex 第 2 輪 PASS）。不變：V3 三個 8 小時時段的 PF 都 < 1（筆數 48/5/36→33/20/36）；V2/V3 全窗口財務數字相同（89 筆，淨 −115.65，PF 0.860），13 天日分組改變；E-014 無漏單；E-015 漏 6 筆成交但統計不變；實盤最長持倉 76.7 分鐘，90 分鐘逾時從未發生。V4 的 UTC 驗收修正後才有實證（88/89 筆與訊號差 −1～0 秒）。改變：實盤日損鎖定 21 次中 11-12 那 1 次是誤鎖，另 19 筆進場應被擋（淨 +22.42）；首次觀察到 guard 記錄（2026-07-14）後 131 筆進場中 38 筆落在真正的 15 分鐘虧損冷卻內（淨 −205.79，17 勝 21 負），實際 8 次冷卻阻擋全部不符合正確規則；22 筆的 RG 倍率與正確規則不同（17 筆應為 0.5、5 筆相反，淨 −85.32）。實盤冷卻與 RG 未依設計運作，實盤不能與 shadow_replay_v1 的重播視為等價（T-009 的 replay_gemini_v1_config 本來就沒有冷卻）。S4 系列日界只做了固定舊路徑的日期差異診斷（91 個帳本中 78 個鎖定日不同，差異日交易占比中位 0.57%、最大 7.97%），未完整重算；若要重用 S4 系列排名，須先修正日界並重跑。損益數字是描述，不是因果效果。  
  證據：research_evidence/gemini_server_clock_impact/recompute/RESULTS.md；codex_review_round1.md（FAIL）、codex_review_round2.md（PASS）；commit ba39b80、f02d273
- **O-055** Codex 結果審查（獨立，agree）：E-025（H-024）結果更正與限縮（Codex 結果審查 agree）：本次只代表「未建立選擇方法改善 v2 的證據」，不代表選擇方法無法改善，也不足以診斷模型缺少資訊；帳本 result 中 next 的敘述以此為準。report.md 標題的 E-022 應讀作 E-025（run 20261218T163555Z_research_e025_exp_v2_selection_v1）；Max DD −8.05 R 是 5 個種子平均後月末累積曲線的回撤，不是逐筆或單一種子的最大回撤。獲利極薄且集中（93/105 個月×種子棄權）。  
  證據：research_evidence/agent_tasks/E025_E028_codex_result_review.md
- **O-056** Codex 結果審查（獨立，agree；判定正確，以 used_bars／day_decisions 重算 2,044 筆、PF 1.0743、Max DD −2,751 bp 一致）：E-028（H-025）結果補充（Codex 結果審查 agree）：每日交易頻率以全部登記平日為分母是 2,044/2,074 = 0.9855（報告 0.9995 用可用日 2,045）。2023 後為正、2019–2022 為負只能作為假設線索；任何以此為基礎的新假設都必須另行預先登記、揭露來源於本次結果，且只能在凍結後的新資料上取得獨立證據，不得以既有歷史重切。  
  證據：research_evidence/agent_tasks/E025_E028_codex_result_review.md
- **O-057** Codex 結果審查（獨立，agree）E-031：由 rows.csv.gz 獨立重算 FULL 6,014 筆、平均淨 −1.6106 bp、PF 0.9054、Δ 0.2777，週區塊 CI 以登記 seed 重現；進出場價格與保存的 H1 原始檔一致，無方向反轉、重複扣成本或錯一根；swap 影響 0.0087 bp／筆，移除後仍 −1.60 bp；成本前平均 −0.27 bp。限縮：refuted 只代表這個固定 Ridge／H1／4 小時設計在估計成本下不成立；result 的 failure_cause=information 與 lessons 不得解讀為跨資產資訊不存在；Δ CI 跨零，FULL 不優於 OWN 未被確認也未被否定。  
  證據：research_evidence/agent_tasks/H-026_E031_codex_result_review.md
- **O-058** E-037（H-013）已以 research_run_v1 正式執行（run 20261219T110447Z_research_e037_exp_gemini_cost_gate_v1），計算完成，Claude 已看到結果；但 training_run_history 驗證失敗、未 finalize，也沒有寫入 result 事件。失敗原因只在 manifest provenance：實驗程式 finish() 沒填 reproducibility_claim 與 mt5_fetch 的 terminal_path、terminal_info、broker_info、fetch_start_utc、fetch_end_utc、retrieved_at_utc、returned_rows，且 source_files[0] 的 sha256 寫成說明文字。已看到的結果（照實保留）：判定 inconclusive；波動模型 AUC 0.932（週區塊 CI 0.922–0.942，44468 列，基準率 0.88；只用 rv30 不擬合 0.829；基準率逐年 2023 0.24、2024 0.40、2025 0.82、2026 0.95）；gemini 371 筆中預測低可交易性 0 筆（n_low 0），略過門檻只擋掉 1 個訊號、0 筆基準交易，與基準完全相同（Δ 0）。基準 gemini 在 C95 成本下：371 筆、每日 2.65 筆、勝率 49.3%、PF 0.79、平均 −0.107R、每日淨 −0.283R、總 −39.7R、最大回撤 −44.0R；×1.5 每日 −0.388R、×2 每日 −0.431R；不交易基準每日 0R。解讀限制：開發期資料（已看過）；n_low 0 代表這個門檻在 2026 的價格水準下幾乎不會觸發，不是『可交易性預測對交易沒有幫助』的證據；AUC 高部分反映基準率隨金價上升的年度漂移。失敗 run 目錄原樣 commit 保存。  
  證據：training_runs/20261219T110447Z_research_e037_exp_gemini_cost_gate_v1/report.md
- **O-059** E-039（H-013）結果經 Codex 審查 agree，並限縮如下（finalized 產物保留不改）：(1) 判定 inconclusive 停在第三關：評估 44,468 列、AUC 0.932 > 0.55、基準 371 筆，但低組 0 筆。result 中的『few trades』應讀作『低組為零，無法估計組間差異』；低組差值與 CI 為 null，不等於 0。(2) 波動預測能力：逐月 AUC 0.796–0.980（2026-02 全為正類，無法定義）；同月配對 AUC 0.880、跨月 0.934；只用 rv30 不擬合 0.829。月內也有排序能力，所以更正 O-058：『AUC 高部分反映基準率年度漂移』只是機制假說，未分離金價、波動與成本。這只是波動排序能力，不是方向預測，也不是可獲利訊號。(3) 交易優勢：gemini 371 筆進場時的預測值最低 0.757（中位 0.989），全都高於門檻 0.5，所以門檻沒有擋掉任何基準交易（只擋 1 個候選訊號）。本期無法估計過濾效果，不能說『過濾沒有幫助』。全評估格點仍有 22.05% 預測低於 0.5。p_pred 四分位的平均 R：−0.181、−0.088、−0.035、−0.123，不單調而且全為負，不構成有效門檻。(4) 不交易基準：bar SPREAD 384 筆 PF 0.827、每日 −0.235R；C95 371 筆 PF 0.789、每日 −0.283R；×1.5 −0.388R；×2 −0.431R；不交易 0R。不同情境的交易集合不同。限制：已看過期間、demo 報價、未模擬日損上限、手數與資金路徑。這只描述 gemini 在 2026-06..12 回放中扣成本後為負，不能外推實盤，也不能據此要求停用正式策略。(5) E-039 是看過 E-037 結果後的 provenance 重跑（指標逐項相同），不是新增獨立證據。trades.csv 的 baseline 列 p_pred 空白；因為兩個策略的交易集合相同，可以從略過策略列核對。  
  證據：research_evidence/agent_tasks/H-013_E039_codex_result_review.md
- **O-060** E-040（H-007）結果經 Codex 審查 agree，並限縮如下（finalized 產物保留不改）：(1) 判定 inconclusive：基準 377 筆、P1 172 筆；Δ 平均 R 0.027，CI [−0.043, 0.117]。這個區間同時容許『沒有改善』和『超過 0.03R』，result 中的『few trades』應這樣讀。登記文字寫『136 個平日』，實際計算是 140 日，更正，不影響判定。(2) 不是成本優勢：兩邊共有的 170 筆交易，成本與 R 完全相同。分解中的成本降低 +0.0044R 只是交易集合不同造成的平均成本差；毛結果 +0.0229R（占集合效果 84%）是已看過期間的時段選擇效果，不是可持續的成本優勢，也不是獨立 alpha。(3) 每日結果只能說『相對基準少虧』：P1 每日 −0.092R、基準 −0.275R、不交易 0R；每日差 +0.183R，CI [0.022, 0.335]。P1 仍虧損（PF 0.847），沒有證明優於不交易；交易頻率下降 54.4%。被移除的 207 筆合計 −25.75R，其中包含 100 筆贏家、合計 +81.25R。(4) P2（只報告）：未進場的基準交易 134 筆，原總 R −20.18（避開虧損）；新增 73 筆，總 R −29.50；共有的 243 筆幾乎不變；合計每日 −0.067R，CI 跨零。no_fill 501 是 2,044 個候選訊號中沒找到合格報價的次數，不是漏掉的基準交易；75.5% 是找到報價的比例，不是成交率。(5) 與 E-039 的差異來自成本與准入規則不同（第一筆報價 + 0.085 vs C95 與超界略過），連帶改變出場、占用與之後的交易集合：兩者共有 335 筆，各自獨有 42 筆與 36 筆。M1 與評分輸入逐項相同。限制：已看過的開發期、demo 報價、未模擬日損上限與手數。  
  證據：research_evidence/agent_tasks/H-007_E040_codex_result_review.md
- **O-061** E-046（H-027）、E-047（H-028）結果經 Codex 審查 agree，並限縮如下。(1) refuted 只限這兩個固定定義、2019–2026 開發期與登記的成本，不代表 SMC／ICT 整體被推翻。result 的 failure_cause『information』歸因過強：還沒有區分資訊不足、成本與成交／出場機制各自的影響。(2) H-027：1,312 筆，平均淨 −2.22 bp，97.5% CI [−3.99, −0.32]；H-028：3,610 筆，−1.16 bp，CI [−2.30, −0.02]。成本敏感度（固定交易清單、非完整重跑）：取消 0.085、取消 swap、停損跳空改按停損價、點差倍率 1.00 全部加回後，H-027 −1.56 bp（CI [−3.31, +0.33]）、H-028 −0.41 bp（CI [−1.54, +0.73]）。H-028 再把成交／出場歧義全部往有利方向處理，約 −0.27 bp。所以登記判定成立，但不能說在各種合理成本下都『顯著為負』。(3) H-027 停損／目標版本勝率 17.5%（停損 82%）；只持有到 20:00 的版本平均 −6.22 bp、勝率 48.2%。這和『掃單後延續（倫敦突破）』相容，但只是事後觀察，只能另立新假設，不能用同一批資料當證據。(4) H-028 原策略減鏡像的逐筆差 +0.38 bp，97.5% CI [−1.60, +2.40]：沒有穩健的方向優勢，也沒有證明方向資訊為零。鏡像有 139 筆在進場分鐘停損（M1 無法確定盤中順序），屬保守偏誤。2024 年 +1.19 bp、2025 年 +0.62 bp，CI 都跨零，不得據此挑選年份或市場狀態。H-028 報告應補明：盤中成交當根只判停損、不判目標。  
  證據：research_evidence/agent_tasks/H-027_H-028_E046_E047_codex_result_review.md
- **O-062** E-049（H-029）結果經 Codex 審查 agree，並限縮如下。(1) inconclusive 依登記：Δ 平均淨 R +0.063，CI [0.011, 0.114]；每日差 +0.257；但門檻後每日淨 R −0.113，未勝過不交易。只能說『相對未過濾版本少虧』，不能說成本感知『改善了策略』。不確定的是完整假設是否成立，不是本期是否虧損。(2) 前提的反面證據：Spearman(成本比, 毛 R) +0.40，毛 bp 也是 +0.29（CI [0.26, 0.32]）。主要是機械性：毛 R 是已實現路徑加回成本，停損交易的毛 R 含有『點差／風險』項（3,410 筆停損交易中相關 +0.98）。四分位毛 R 不單調。這不是高成本交易具有價格優勢的證據。(3) 分解：Δ +0.063 = 成本 R 減少 0.103 + 毛 R 下降 0.040。門檻後毛 R −0.026（H-027 −0.213、H-028 +0.002）：留下的交易沒有足以覆蓋成本的毛優勢，但不能證明母體優勢不存在。(4) 反面證據保留：H-027 多單在門檻後每日損失反而惡化（−0.021 → −0.026R）；H-028 因占用釋放新增 264 筆，合計 −35.0R；點差 ×1.5／×2 下門檻後每日 −0.095／−0.064R，仍輸給不交易，而且交易集合改變。結論只適用固定 0.10 門檻、這兩條 SMC 規則與重複使用的開發期。  
  證據：research_evidence/agent_tasks/H-029_E049_codex_result_review.md

## 2. 尚未驗證的假說（依 Research Priority Engine 排序）

分數綜合資訊增益、與過去研究的差異、可反證性、資料品質與取得成本、經濟價值、工程簡單度，扣掉資料探勘風險與同族群已試次數。失敗但能排除重要可能性的實驗同樣得分。公式見 `research_planner_v1.py`。
「原始分」是輸入值算出的分數；「系統自動調整」由依賴圖推得，每項都附決策與證據編號，屬於系統建議，狀態變更仍需決策核准（見 2c）。前提失效的假說不排序（見 2a）。

引擎 v2：生命週期、證據品質、前提、資料品質、執行資格、使用者核准分開計算；**排名不代表可以正式執行**，執行資格與解除阻擋所需的最小工作見 2e。

| ID | 項目 | 狀態 | 原始分 | 系統自動調整（證據） | 最終分 | 執行資格 | 推翻條件 |
|---|---|---|---|---|---|---|---|
| H-025 | GOLD# 伺服器日內，前段（01:00→16:30，亞洲到美股開盤）報酬的方向，能預測後段（16:31→22:50，美股盤中）報酬的方向；照前段方向在後段持倉，扣點差後平均報酬為正 | inconclusive | 35.5 | — | 35.5 | 可執行 | 2019-01-01..2026-12-12 的有效交易日中，扣點差 ×1.21 + 0.085 USD/oz 後的平均淨 bp <= 0 |
| H-013 | 可以預測未來 1 小時的波動是否大於 k 倍點差（不預測方向），而 gemini 的虧損集中在預測『不值得交易』的時段 | inconclusive | 33.5 | — | 33.5 | 可執行 | 樣本外波動大小分類 AUC <= 0.55，或低可交易性組的 gemini 回放 R 沒有比其他組低 0.05R 以上 |
| H-029 | 成本感知的不交易決策：每筆來回成本占計畫風險（停損距離）的比例在進場前可知；略過成本比 > 0.10 的交易，可在不降低每日淨 R 的情況下提高每筆淨 R，並勝過不交易 | inconclusive | 33.5 | — | 33.5 | 可執行 | 在 H-027 與 H-028 的合併交易上，門檻後平均淨 R 減去門檻前平均淨 R 的週區塊 95% CI 上界 < 0 |
| H-024 | v2 模型的參數選擇若改用最低有效樣本數與下信賴界（無合格者則不交易），逐月前推的成本後期望為正，且優於 v2 原本的加權分數選法 | inconclusive | 32.5 | — | 32.5 | 可執行 | 21 個評估月（2025-04..2026-12-12）、5 個種子平均下，M1 的月均 R <= 0；M1 平均每種子交易 < 30 筆則判定樣本不足 |
| H-016 | 波動調整倉位只在特定市況（如 2024 年後的高波動趨勢）改善風險調整後報酬；前瞻資料上仍成立 | open | 32.0 | — | 32.0 | 可執行 | 2026-11-12 起至少 12 個月的前瞻資料上，MANAGED 對 CONST_EQUAL_EXPOSURE 的 Sharpe 差 <= 0 |
| H-030 | 倫敦掃單後延續：倫敦時段第一個刺穿亞洲盤高點（低點）又收回區間的 5 分鐘 K 之後，順著刺穿方向持有到 20:00，扣估計成本後平均報酬為正（以從未計算過這條規則的 2014-01..2018-10 檢驗） | inconclusive | 32.0 | — | 32.0 | 可執行 | 2014-01-02..2018-10-31，以固定估計成本（21 點 × 1.21 + 0.085 USD/oz）計，每筆平均淨 bp <= 0 |
| H-003 | US macro surprises (actual vs forecast) cause post-release gold drift | open | 31.0 | — | 31.0 | 可執行 | post-release returns in the surprise direction are not positive beyond spread at the pre-declared horizon in 2014-2022 |
| H-010 | 重要美國數據公布前後的波動放大可由事件類型和預期差大小預測；公布前後停止進場能改善 M1 策略 | open | 31.0 | — | 31.0 | 可執行 | 公布後／公布前實現波動比與 &#124;預期差&#124; 的等級相關 <= 0，或 ±30 分鐘不交易使回放淨 R 改善 < 0.02R |
| H-007 | For M1 trading, execution cost (hour-of-day spread, entry method) matters more than the model | inconclusive | 26.5 | — | 26.5 | 可執行 | restricting to the cheapest hours does not raise replay mean R by more than 0.03R |
| H-002 | Exogenous macro data work at their native weekly horizon | underpowered | 27.5 | -2 證據品質：樣本不足／檢定力不足（核准為樣本不足；狀態變更不會消除）（D-006） | 25.5 | 可執行 | discovery (2016-2022) IC in the wrong direction or &#124;t&#124; < 1 |
| data:gold_h1_2014_2017 | 上游修復：處理 data:gold_h1_2014_2017 並重新驗證 H-018、H-019、H-020、H-022、model:h1_c | repair | — | +0 換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%）（D-017, O-018, E-013） | 25.5 | — | — |
| data:gold_h1_2018 | 上游修復：處理 data:gold_h1_2018 並重新驗證 H-018、model:h1_c | repair | — | +0 過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起（D-017, O-018） | 21.0 | — | — |
| data:gold_spread_field_pre_2018_10 | 上游修復：處理 data:gold_spread_field_pre_2018_10 並重新驗證 H-018、model:h1_c | repair | — | +0 SPREAD 欄位一半以上為 0（D-017, O-018） | 21.0 | — | — |
| H-006 | Strategy timing skill persists over months (premise of any regime switch or bandit) | parked | 20.0 | — | 20.0 | 阻擋 1 項 | rank correlation of consecutive 3-month residuals <= 0 |
| H-022 | 只做水準重新校準（每月一個尺度參數，用過去資料）的 EWMA_094 預測，在前瞻資料上優於凍結與未校準版本 | needs_revalidation | 23.5 | -4 資料品質：上游資料有缺陷（data:gold_h1_2014_2017），data_quality 降為 1（D-017, E-013, O-018, data:gold_h1_2014_2017）<br>-5 依賴證據可信度：H-022 → O-014 → E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合）（D-017, E-013, O-018） | 14.5 | 可執行 | 前瞻至少 250 個完整交易日，校準版 QLIKE 不低於原始 EWMA_094（DM 單尾 p >= 0.05） |
| H-018 | 波動預測能改善交易決策：倉位風險控制、實際回撤、辨識不值得交易的環境，且改善足以抵銷額外交易成本 | needs_revalidation | 22.5 | -2 證據品質：樣本不足／檢定力不足（核准為樣本不足；狀態變更不會消除）（D-014）<br>-4 資料品質：上游資料有缺陷（data:gold_h1_2014_2017、data:gold_h1_2018、data:gold_spread_field_pre_2018_10），data_quality 降為 1（D-017, E-013, O-018, data:gold_h1_2014_2017, data:gold_h1_2018, data:gold_spread_field_pre_2018_10）<br>-5 依賴證據可信度：H-018 → E-012 → model:h1_c → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 擬合 2014-2022；2023 門檻與 2024+ 測試不受影響，保留）；H-018 → E-012 → model:h1_c → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起）；H-018 → E-012 → model:h1_c → data:gold_spread_field_pre_2018_10（defective：SPREAD 欄位一半以上為 0 / 以 0.008% 成本下限代替）（D-017, E-013, O-018） | 11.5 | 可執行 | 2018-2023 以凍結預測做風險目標倉位與不交易濾網，在相同平均曝險下，扣除額外換手成本後 Sharpe 不高於固定風險版本，且最大回撤降低 < 10% |
| H-020 | E-008／E-010 固定參數模型的退化可分解為可量測的來源（目標分布、共變量、概念、校準、資料品質），且主要來源可在前瞻資料上單獨檢驗 | needs_revalidation | 19.5 | -3 資料品質：上游資料有缺陷（data:gold_h1_2014_2017），data_quality 降為 1（D-017, E-013, O-018, data:gold_h1_2014_2017）<br>-5 依賴證據可信度：H-020 → O-013 → E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合）（D-017, E-013, O-018） | 11.5 | 可執行 | 描述性診斷本身不判定；後續每個解釋各自預先登記前瞻檢驗 |
| H-019 | 對波動水準不敏感的 HAR（log-HAR 或無截距比例形式）凍結參數後不輸 EWMA | needs_revalidation | 19.5 | -4 資料品質：上游資料有缺陷（data:gold_h1_2014_2017），data_quality 降為 1（D-017, E-013, O-018, data:gold_h1_2014_2017）<br>-5 依賴證據可信度：H-019 → O-013 → E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合）（D-017, E-013, O-018） | 10.5 | 可執行 | 前瞻至少 250 個完整交易日，凍結 log-HAR 的 QLIKE 不低於 EWMA_094（DM 單尾 p >= 0.05） |
| H-015 | 同一組價格／技術指標特徵的方向預測變體（Gen1-21、S4、經典規則、網路策略、LSTM、組合規則）含有可交易的進場時機優勢 | exhausted_needs_new_data | 5.0 | — | 5.0 | 阻擋 1 項 | 前瞻資料上，預先凍結的候選時機殘差（扣當月漂移）連續 6 個月 <= 0 |

## 2e. 執行前置條件（硬性；research_run_v1 在任何阻擋存在時拒絕正式執行）

- **H-006**（排名分 20.0，核准層級 unrecorded）：
  - 阻擋：生命週期狀態 parked 不可正式執行 → 解除需要：以決策變更狀態（需核准）
- **H-015**（排名分 5.0，核准層級 unrecorded）：
  - 阻擋：生命週期狀態 exhausted_needs_new_data 不可正式執行 → 解除需要：以決策變更狀態（需核准）

## 2a. 前提失效（不排序；不等於假說被推翻）

- **H-008** 收盤前平倉、只做盤中多單，比一直持有多單（付過夜利息）的風險調整後報酬更好（核准狀態 premise_invalid）：H-008 → premise:overnight_swap_charged（invalid：本 demo 帳戶 swap_mode=DISABLED，跨換日部位未被收 swap（真實帳戶另需確認） / 隔夜持有多單要付 swap）
- **H-017** H1 C runner 在換日前平倉、隔日重新評估，能在今日 swap 水準下改善每筆淨 R（核准狀態 premise_invalid）：H-017 → premise:overnight_swap_charged（invalid：本 demo 帳戶 swap_mode=DISABLED，跨換日部位未被收 swap（真實帳戶另需確認））；H-017 → model:h1_c → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 擬合 2014-2022；2023 門檻與 2024+ 測試不受影響，保留）；H-017 → model:h1_c → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起）

## 2c. 系統自動建議（尚未核准；核准須以決策 set_status 記錄）

| 節點 | 核准狀態 | 系統建議 | 原因（依賴路徑） | 證據 |
|---|---|---|---|---|
| E-001 | — | annotate_only | E-001 → model:h1_c → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 擬合 2014-2022；2023 門檻與 2024+ 測試不受影響，保留）；E-001 → model:h1_c → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起）；E-001 → model:h1_c → data:gold_spread_field_pre_2018_10（defective：SPREAD 欄位一半以上為 0 / 以 0.008% 成本下限代替） | D-017, E-013, O-018 |
| E-005 | — | annotate_only | E-005 → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起 / 時段報酬以 H1 計算，開發期 2018-2022） | D-017, O-018 |
| E-006 | — | annotate_only | E-006 → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起 / 盤中／持有比較以 H1 計算，開發期 2018-2022） | D-017, O-018 |
| E-008 | — | annotate_only | E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合） | D-017, E-013, O-018 |
| E-010 | — | annotate_only | E-010 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 EWMA／GVZ 模型以 2014-2017 擬合） | D-017, E-013, O-018 |
| E-011 | — | annotate_only | E-011 → E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合） | D-017, E-013, O-018 |
| E-012 | — | annotate_only | E-012 → model:h1_c → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 擬合 2014-2022；2023 門檻與 2024+ 測試不受影響，保留）；E-012 → model:h1_c → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起）；E-012 → model:h1_c → data:gold_spread_field_pre_2018_10（defective：SPREAD 欄位一半以上為 0 / 以 0.008% 成本下限代替） | D-017, E-013, O-018 |
| H-001 | not_significant | annotate_only | H-001 → E-001 → model:h1_c → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 擬合 2014-2022；2023 門檻與 2024+ 測試不受影響，保留）；H-001 → E-001 → model:h1_c → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起）；H-001 → E-001 → model:h1_c → data:gold_spread_field_pre_2018_10（defective：SPREAD 欄位一半以上為 0 / 以 0.008% 成本下限代替） | D-017, E-013, O-018 |
| H-004 | refuted | annotate_only | H-004 → E-005 → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起 / 時段報酬以 H1 計算，開發期 2018-2022） | D-017, O-018 |
| H-011 | refuted | annotate_only | H-011 → E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合） | D-017, E-013, O-018 |
| H-014 | refuted | annotate_only | H-014 → E-010 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 EWMA／GVZ 模型以 2014-2017 擬合） | D-017, E-013, O-018 |
| O-013 | — | annotate_only | O-013 → E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合） | D-017, E-013, O-018 |
| O-014 | — | annotate_only | O-014 → E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合） | D-017, E-013, O-018 |
| O-015 | — | annotate_only | O-015 → E-011 → E-008 → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 凍結 HAR 以 2014-2017 擬合） | D-017, E-013, O-018 |
| O-017 | — | annotate_only | O-017 → E-012 → model:h1_c → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 擬合 2014-2022；2023 門檻與 2024+ 測試不受影響，保留）；O-017 → E-012 → model:h1_c → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起）；O-017 → E-012 → model:h1_c → data:gold_spread_field_pre_2018_10（defective：SPREAD 欄位一半以上為 0 / 以 0.008% 成本下限代替） | D-017, E-013, O-018 |
| model:h1_c | — | annotate_only | model:h1_c → data:gold_h1_2014_2017（defective：換日時段型態放大 H1 實現波動（VR_day 0.43，0/1 時占 58%） / 擬合 2014-2022；2023 門檻與 2024+ 測試不受影響，保留）；model:h1_c → data:gold_h1_2018（defective：過渡年（VR_day 0.69）；D-016 規定 H1 擬合與校準自 2019-01-01 起）；model:h1_c → data:gold_spread_field_pre_2018_10（defective：SPREAD 欄位一半以上為 0 / 以 0.008% 成本下限代替） | D-017, E-013, O-018 |

`annotate_only`：已有結論的假說、實驗結果、觀察與模型只標註其證據受影響，不改變狀態，也不宣稱過去策略失效。

## 2d. 重排紀錄（每次改變引擎輸入的決策造成的名次與分數變化）

事件 seq < 110 的歷史由引擎 v1 計算並凍結於 `research_memory/rerank_history_engine_v1.md`（不重算、不改寫）；v1→v2 對同一帳本的差異見 `research_memory/engine_v2_rank_diff.md`。以下為 v2 起的紀錄；⚠ 表示負面狀態變更卻加分（引擎缺陷）。

- **D-030**：H-023 34.5 → 未列入（名次 2 → —）
- **D-042**：H-026 39.5 → 未列入（名次 1 → —）
- **D-048**：H-012 31.5 → 未列入（名次 5 → —）
- **D-054**：H-027 33.0 → 未列入（名次 4 → —）；H-028 33.0 → 未列入（名次 5 → —）

## 2b. 證據狀態分類（結論不得超出這個範圍）

- **證據推翻**：H-004 Gold's drift concentrates in specific sessions; intraday-only longs capture it without swap；H-005 Scaling long exposure by inverse forecast volatility improves risk-adjusted drift harvesting；H-009 點差相對同時段常態異常擴大時，接下來的波動與滑價較大，是不值得進場的時刻；H-011 HAR 實現波動模型對次日波動的預測優於 EWMA，且高波動狀態下的報酬分布（偏態、尾部）顯著不同；H-012 低流動時段的單根急動（> 3 倍 ATR）在 15-60 分鐘內部分回補，扣除當下實際點差後期望為正；H-014 黃金隱含波動率（CBOE GVZ）與實現波動的差（變異數風險溢酬）預測未來 5-20 日的實現波動與報酬；H-026 EURUSD、USDJPY、US500、SILVER 最近 1 小時與 4 小時的報酬，加上黃金自己的，能預測 GOLD# 未來 4 小時報酬，且依預測方向交易扣成本後為正、並優於只用黃金自身報酬的模型；H-027 SMC／ICT 掃流動性反轉：倫敦時段（伺服器 09:00–12:00）刺穿亞洲盤（01:00–08:00）高點或低點、5 分鐘 K 收回區間內後，反向交易到區間另一側，扣成本後平均報酬為正；H-028 SMC／ICT 公平價值缺口（FVG）延續：M15 位移 K（實體 > 1 ATR14）留下的三根 K 缺口，價格回到缺口中點時順位移方向進場（停損在第一根 K 外、目標 2R），扣成本後平均報酬為正
- **未找到顯著優勢（不代表不存在）**：H-001 Candidate H1 edges are drift exposure, not timing skill
- **樣本不足，無法判定**：H-002 Exogenous macro data work at their native weekly horizon
- **已過度研究，需要新資料才能判定**：H-015 同一組價格／技術指標特徵的方向預測變體（Gen1-21、S4、經典規則、網路策略、LSTM、組合規則）含有可交易的進場時機優勢
- **前提失效（不等於假說被推翻）**：H-008 收盤前平倉、只做盤中多單，比一直持有多單（付過夜利息）的風險調整後報酬更好；H-017 H1 C runner 在換日前平倉、隔日重新評估，能在今日 swap 水準下改善每筆淨 R
- **依賴的證據受影響，需要重新驗證（不等於假說被推翻）**：H-018 波動預測能改善交易決策：倉位風險控制、實際回撤、辨識不值得交易的環境，且改善足以抵銷額外交易成本；H-019 對波動水準不敏感的 HAR（log-HAR 或無截距比例形式）凍結參數後不輸 EWMA；H-020 E-008／E-010 固定參數模型的退化可分解為可量測的來源（目標分布、共變量、概念、校準、資料品質），且主要來源可在前瞻資料上單獨檢驗；H-022 只做水準重新校準（每月一個尺度參數，用過去資料）的 EWMA_094 預測，在前瞻資料上優於凍結與未校準版本

## 3. 失敗的實驗與被推翻的假說

- **H-004** Gold's drift concentrates in specific sessions; intraday-only longs capture it without swap（refuted）
- **H-005** Scaling long exposure by inverse forecast volatility improves risk-adjusted drift harvesting（refuted）
- **H-009** 點差相對同時段常態異常擴大時，接下來的波動與滑價較大，是不值得進場的時刻（refuted）
- **H-011** HAR 實現波動模型對次日波動的預測優於 EWMA，且高波動狀態下的報酬分布（偏態、尾部）顯著不同（refuted）
- **H-012** 低流動時段的單根急動（> 3 倍 ATR）在 15-60 分鐘內部分回補，扣除當下實際點差後期望為正（refuted）
- **H-014** 黃金隱含波動率（CBOE GVZ）與實現波動的差（變異數風險溢酬）預測未來 5-20 日的實現波動與報酬（refuted）
- **H-026** EURUSD、USDJPY、US500、SILVER 最近 1 小時與 4 小時的報酬，加上黃金自己的，能預測 GOLD# 未來 4 小時報酬，且依預測方向交易扣成本後為正、並優於只用黃金自身報酬的模型（refuted）
- **H-027** SMC／ICT 掃流動性反轉：倫敦時段（伺服器 09:00–12:00）刺穿亞洲盤（01:00–08:00）高點或低點、5 分鐘 K 收回區間內後，反向交易到區間另一側，扣成本後平均報酬為正（refuted）
- **H-028** SMC／ICT 公平價值缺口（FVG）延續：M15 位移 K（實體 > 1 ATR14）留下的三根 K 缺口，價格回到缺口中點時順位移方向進場（停損在第一根 K 外、目標 2R），扣成本後平均報酬為正（refuted）
- 實驗 **E-001**（H-001）：timing skill beyond monthly drift (2018-2023 CI > 0 and 2024+ > 0): ['H1_C_frozen']; controls OK  
  失敗原因：`none`；學到：timing skill exists beyond drift for H1_C_frozen
- 實驗 **E-007**（H-005）：Sharpe MANAGED - CONST_EQUAL_EXPOSURE: 2018-2023 -0.061 (CI [-0.292, 0.162]), 2024+ 0.524; cost x3.0 2018-2023 -0.072; shuffled >= managed 0.65  
  失敗原因：`information`；學到：inverse-vol sizing at equal exposure: refuted
- 實驗 **E-005**（H-004）：refuted: sessions with excess over proportional drift passing all rules: none; best 2018-2022 excess t 0.75 (Sidak p over 8: 0.872)  
  失敗原因：`information`；學到：direction question: refuted; see report for cost sensitivity
- 實驗 **E-008**（H-011）：refuted: FROZEN h=1 2018-2023 QLIKE HAR/EWMA_FIT 1.1392 (DM t 2.94, p 0.9984), HAR better in 1/6 years, regimes {'low': 1.1849, 'mid': 1.1215, 'high': 0.74}; DM t lag 22 2.26; scaled-Parkinson agrees True (descriptive)  
  失敗原因：`information`；學到：HAR vs EWMA forecasting (layer 1): refuted
- 實驗 **E-010**（H-014）：refuted: general: refuted (A/R 1.1248, DM t 3.09, Sidak p 1.0, gain -12.48% ub95 -5.83%, years 2/6, lag2 A/R 1.1183, A/P 1.116); extreme: refuted (A/R 1.5593, DM t 5.4, Sidak p 1.0, gain -55.93% ub95 -38.91%, years 0/6, lag2 A/R 1.4282, A/P 1.5058); regime_up: refuted (A/R 1.1101, DM t 2.47, Sidak p 1.0, gain -11.01% ub95 -3.68%, years 2/6, lag2 A/R 1.1025, A/P 1.1069)  
  失敗原因：`information`；學到：GVZ increment over price history: {'general': 'refuted', 'extreme': 'refuted', 'regime_up': 'refuted'}
- 實驗 **E-009**（H-018）：aborted before any evaluation: the pre-run guard found GOLD# swap_mode 0 (DISABLED) where the design assumed swap in points; bars were fetched but no signal, trade or P&L was computed  
  失敗原因：`method`；學到：verify broker cost settings against real deals before preregistering costs; the runner did not catch SystemExit from a module (fixed)
- 實驗 **E-014**（H-009）：Q2 (H-009 volatility clause; replay clause untested) refuted: next-30m volatility ratio after top-decile spread z 0.9647 (CI [0.8841, 1.0471], threshold 1.2; excl. rollover 0.9655, by year {2023: 0.9479, 2024: 0.9074, 2025: 1.0753, 2026: 0.9407}, median-based 1.0159), increment beyond recent variance -0.0045 log RV (CI [-0.047, 0.0442]), anomaly share 0.163; Q1 cost model not_reliable: MAE ratio hour-of-week/global 0.9451 (CI [0.9288, 0.9635], excl. rollover 0.9288), adaptive vs same-window global 0.9549; Q3 bar SPREAD field = min of the minute's tick spreads (tick mean / bar mean 1.2126), demo fills 1162 with mean adverse -0.04 points; H-013 cost input ready: False  
  失敗原因：`information`；學到：Q1 not_reliable; Q3 field min; H-013 cost input ready False
- 實驗 **E-018**（H-012）：computation finished but the manifest failed provenance validation (raw_snapshot_retained was a string; source_files[0].retention_status missing); run finalized as aborted; no outcome inspected  
  失敗原因：`method`；學到：manifest field types must match training_run_history validator
- 實驗 **E-019**（H-012）：H-012 refuted: 590 events (low-liquidity 23/0/1, 2018-11..2022), 60-min mean net reversion with ESTIMATED cost base -0.6289 (CI [-0.9053, -0.4035]), conservative -1.1916, D-020 1.21 -0.4157, base x1.5 -0.9619; break-even multiplier scale {'status': 'root', 'm': 0.05554562092588089}; cost_dependent False  
  失敗原因：`information`；學到：low-liquidity spike reversion net of estimated cost: refuted
- 實驗 **E-022**（H-024）：experiment raised an exception  
  失敗原因：`method`；學到：see stdout.log
- 實驗 **E-031**（H-026）：H-026 refuted: FULL 6014 trades 2021-01..2026-10, net -1.611 bp CI [-2.796, -0.332]; FULL-OWN 0.278 bp CI [-1.153, 1.715]; OOS R2 FULL -0.0047 OWN -0.0008; spread x1.5 -2.093 bp  
  失敗原因：`information`；學到：cross-asset 1h/4h returns -> gold next 4h: refuted
- 實驗 **E-046**（H-027）：SMC H-027_sweep_reversal: 1312 trades, mean -2.22 bp CI [-3.99, -0.32], -1.40 bp/day, R -0.279, PF 0.77 -> refuted; no-trade 0 bp/day  
  失敗原因：`information`；學到：SMC H-027_sweep_reversal: refuted
- 實驗 **E-047**（H-028）：SMC H-028_fvg_continuation: 3610 trades, mean -1.16 bp CI [-2.3, -0.02], -2.03 bp/day, R -0.111, PF 0.90 -> refuted; no-trade 0 bp/day  
  失敗原因：`information`；學到：SMC H-028_fvg_continuation: refuted

## 4. 受資料重複使用影響的結論

- 實驗 **E-001**：refuted（證據等級 `reuse_contaminated`，登錄前已有 2 次使用重疊）：timing skill beyond monthly drift (2018-2023 CI > 0 and 2024+ > 0): ['H1_C_frozen']; controls OK
- 實驗 **E-002**：inconclusive（證據等級 `development`，登錄前已有 5 次使用重疊）：weekly-horizon verdicts: {'REAL10Y_CHG_20D': 'refuted', 'COT_MM_NET_PCT_OI': 'inconclusive'}
- 實驗 **E-006**：inconclusive（證據等級 `development`，登錄前已有 14 次使用重疊）：inconclusive: Sharpe INTRADAY_LONG vs ALWAYS_LONG (cost x1): 2018-2022 0.152 vs -0.029, 2023+ 0.999 vs 0.773; better in both windows at cost x1.5, live31 and low swap: False
- 實驗 **E-007**：refuted（證據等級 `development`，登錄前已有 18 次使用重疊）：Sharpe MANAGED - CONST_EQUAL_EXPOSURE: 2018-2023 -0.061 (CI [-0.292, 0.162]), 2024+ 0.524; cost x3.0 2018-2023 -0.072; shuffled >= managed 0.65
- 實驗 **E-005**：refuted（證據等級 `development`，登錄前已有 12 次使用重疊）：refuted: sessions with excess over proportional drift passing all rules: none; best 2018-2022 excess t 0.75 (Sidak p over 8: 0.872)
- 實驗 **E-008**：refuted（證據等級 `development`，登錄前已有 20 次使用重疊）：refuted: FROZEN h=1 2018-2023 QLIKE HAR/EWMA_FIT 1.1392 (DM t 2.94, p 0.9984), HAR better in 1/6 years, regimes {'low': 1.1849, 'mid': 1.1215, 'high': 0.74}; DM t lag 22 2.26; scaled-Parkinson agrees True (descriptive)
- 實驗 **E-010**：refuted（證據等級 `development`，登錄前已有 22 次使用重疊）：refuted: general: refuted (A/R 1.1248, DM t 3.09, Sidak p 1.0, gain -12.48% ub95 -5.83%, years 2/6, lag2 A/R 1.1183, A/P 1.116); extreme: refuted (A/R 1.5593, DM t 5.4, Sidak p 1.0, gain -55.93% ub95 -38.91%, years 0/6, lag2 A/R 1.4282, A/P 1.5058); regime_up: refuted (A/R 1.1101, DM t 2.47, Sidak p 1.0, gain -11.01% ub95 -3.68%, years 2/6, lag2 A/R 1.1025, A/P 1.1069)
- 實驗 **E-011**：inconclusive（證據等級 `development`，登錄前已有 20 次使用重疊）：descriptive diagnostic of fixed-parameter drift; see report tables (no verdict)
- 實驗 **E-009**：aborted（證據等級 `development`，登錄前已有 10 次使用重疊）：aborted before any evaluation: the pre-run guard found GOLD# swap_mode 0 (DISABLED) where the design assumed swap in points; bars were fetched but no signal, trade or P&L was computed
- 實驗 **E-012**：inconclusive（證據等級 `development`，登錄前已有 12 次使用重疊）：underpowered: 2024+ 274 trades / 33 months with trades; Sharpe EWMA_RISK 1.291 vs FIXED_RISK 1.087 (delta 0.204, 95% month-block CI [-0.29, 0.617]); vol-matched MDD -5.401% vs -4.877%, CVaR5 -91.025 vs -93.608 bp; alpha on FIXED+market {'alpha_bp': 0.625, 'nw_t': 1.41, 'betas': [0.7317, -0.0121]}; delta Sharpe spread x2 0.202, quoted swap x1.5 0.207; descriptive EWMA_TARGET vs FIXED_RISK {'delta_sharpe': 0.032, 'ci': [-0.278, 0.344]}, vs CONSTANT_NOTIONAL {'delta_sharpe': 0.111, 'ci': [-0.412, 0.621]}; hour R^2 of weight ratios {'EWMA_RISK': 0.072, 'EWMA_TARGET': 0.065, 'CONSTANT_NOTIONAL': 0.081}
- 實驗 **E-013**：supported（證據等級 `development`，登錄前已有 22 次使用重疊）：supported: VR_day P0 0.4341 P1 0.932 (delta 0.4979, CI [0.405, 0.5979]), VR_week delta 0.4577 (CI [0.2796, 0.6539]); RV level P1/P0 0.4653, VR-adjusted 0.999; change months {'spread_zero_share': '2018-10', 'h1_bars_per_day': '2018-04', 'm1_zero_return_share': '2020-03'}; findings: M1 spread field: confirmed_defect; H1 spread field: confirmed_defect; D1 spread field: confirmed_defect; session length: confirmed_collection_change; RV level shift: intraday_reversal_excess_consistent_with_quote_noise; external cross-check: undetermined
- 實驗 **E-014**：refuted（證據等級 `development`，登錄前已有 19 次使用重疊）：Q2 (H-009 volatility clause; replay clause untested) refuted: next-30m volatility ratio after top-decile spread z 0.9647 (CI [0.8841, 1.0471], threshold 1.2; excl. rollover 0.9655, by year {2023: 0.9479, 2024: 0.9074, 2025: 1.0753, 2026: 0.9407}, median-based 1.0159), increment beyond recent variance -0.0045 log RV (CI [-0.047, 0.0442]), anomaly share 0.163; Q1 cost model not_reliable: MAE ratio hour-of-week/global 0.9451 (CI [0.9288, 0.9635], excl. rollover 0.9288), adaptive vs same-window global 0.9549; Q3 bar SPREAD field = min of the minute's tick spreads (tick mean / bar mean 1.2126), demo fills 1162 with mean adverse -0.04 points; H-013 cost input ready: False
- 實驗 **E-015**：supported（證據等級 `development`，登錄前已有 14 次使用重疊）：supported: recommended entry bound C95, exit bound E95x (spikes covered {'entry': False, 'exit': False}). Forward 2025-01-01+ (242 sampled days). ENTRY: A_fixed cov 0.6829 (CI [0.5388, 0.7936], years {'2025': 0.7322, '2026': 0.6266}, rollover 0.4337, HH:00 0.6605, uncovered 0.0758, bound/cost 0.99, high-cost miss 1.0) fail: coverage,coverage_ci_lower,every_year,rollover,other_hours,hour_start,uncovered_cost_share; A_cal cov 0.7001 (CI [0.5343, 0.8155], years {'2025': 0.7395, '2026': 0.6552}, rollover 0.4503, HH:00 0.6777, uncovered 0.0738, bound/cost 0.996, high-cost miss 1.0) fail: coverage,coverage_ci_lower,every_year,rollover,other_hours,hour_start,uncovered_cost_share; A_x1.5 cov 0.9728 (CI [0.961, 0.9832], years {'2025': 0.9654, '2026': 0.9812}, rollover 0.7978, HH:00 0.9462, uncovered 0.0371, bound/cost 1.484, high-cost miss 1.0) fail: rollover,uncovered_cost_share; A_x2 cov 0.9838 (CI [0.9729, 0.9919], years {'2025': 0.9753, '2026': 0.9936}, rollover 0.8737, HH:00 0.9709, uncovered 0.0268, bound/cost 1.979, high-cost miss 0.9945) fail: not_too_loose; B95 cov 0.9547 (CI [0.9331, 0.9696], years {'2025': 0.9567, '2026': 0.9524}, rollover 0.7363, HH:00 0.9201, uncovered 0.0447, bound/cost 1.186, high-cost miss 1.0) fail: rollover,uncovered_cost_share; C95 cov 0.9573 (CI [0.9226, 0.9794], years {'2025': 0.9663, '2026': 0.947}, rollover 0.9562, HH:00 0.9317, uncovered 0.0275, bound/cost 1.272, high-cost miss 1.0) PASS; D95 cov 0.9591 (CI [0.9307, 0.9797], years {'2025': 0.9566, '2026': 0.962}, rollover 0.9513, HH:00 0.9332, uncovered 0.0261, bound/cost 1.326, high-cost miss 1.0) PASS. EXIT (+60 min): B95 cov 0.9418 (CI [0.9207, 0.956], years {'2025': 0.9496, '2026': 0.933}, rollover 0.5389, HH:00 0.9256, uncovered 0.0676, bound/cost 1.157, high-cost miss 1.0) fail: rollover,uncovered_cost_share; C95x cov 0.9527 (CI [0.917, 0.9744], years {'2025': 0.9561, '2026': 0.9488}, rollover 0.8947, HH:00 0.9345, uncovered 0.0388, bound/cost 1.223, high-cost miss 1.0) fail: uncovered_cost_share; D95x cov 0.954 (CI [0.9252, 0.9776], years {'2025': 0.9454, '2026': 0.9639}, rollover 0.8838, HH:00 0.9364, uncovered 0.0384, bound/cost 1.275, high-cost miss 1.0) fail: uncovered_cost_share; E95x cov 0.9545 (CI [0.9462, 0.9628], years {'2025': 0.9548, '2026': 0.9542}, rollover 0.9509, HH:00 0.9434, uncovered 0.0152, bound/cost 1.427, high-cost miss 0.6574) PASS. Stress coverage {'A_fixed_x1': 0.6829, 'A_fixed_x1.5': 0.9728, 'A_fixed_x2': 0.9838}. Factor tick-mean/bar: calibration 1.2237, forward by year {'2025': 1.2107, '2026': 1.1778}, stable True; rollover flag 23/0/1 holds True (0.9895 of months); demo round trips 581 profit = fill-price difference 1.0
- 實驗 **E-018**：aborted（證據等級 `development`，登錄前已有 14 次使用重疊）：computation finished but the manifest failed provenance validation (raw_snapshot_retained was a string; source_files[0].retention_status missing); run finalized as aborted; no outcome inspected
- 實驗 **E-019**：refuted（證據等級 `development`，登錄前已有 15 次使用重疊）：H-012 refuted: 590 events (low-liquidity 23/0/1, 2018-11..2022), 60-min mean net reversion with ESTIMATED cost base -0.6289 (CI [-0.9053, -0.4035]), conservative -1.1916, D-020 1.21 -0.4157, base x1.5 -0.9619; break-even multiplier scale {'status': 'root', 'm': 0.05554562092588089}; cost_dependent False
- 實驗 **E-022**：aborted（證據等級 `development`，登錄前已有 17 次使用重疊）：experiment raised an exception
- 實驗 **E-028**：inconclusive（證據等級 `development`，登錄前已有 37 次使用重疊）：H-025 inconclusive: 2044 days 2019..2026-12-12, early 01:00->16:30 sign, late 16:31->22:50; net 1.628 bp CI [-1.101, 4.351]; D 6.757 bp CI [1.183, 12.291]; 2019-22 -0.718, 2023+ 4.007; spread x1.5 1.010 bp
- 實驗 **E-025**：inconclusive（證據等級 `development`，登錄前已有 20 次使用重疊）：E-022 inconclusive: walk-forward 21 months 2025-04..2026-12-12, 5 seeds; M1 (LCB, min n) monthly R 0.001 CI [-0.729, 0.685], 394 trades/seed; M1-M0 0.689 CI [-0.875, 2.088]; M0 -0.688, M2 -2.397, B2 -168.938, B3 -28.139 R/month; selection rank corr median 0.140
- 實驗 **E-031**：refuted（證據等級 `development`，登錄前已有 40 次使用重疊）：H-026 refuted: FULL 6014 trades 2021-01..2026-10, net -1.611 bp CI [-2.796, -0.332]; FULL-OWN 0.278 bp CI [-1.153, 1.715]; OOS R2 FULL -0.0047 OWN -0.0008; spread x1.5 -2.093 bp
- 實驗 **E-039**：inconclusive（證據等級 `development`，登錄前已有 34 次使用重疊）：H-013 inconclusive: AUC 0.932 CI [0.922, 0.942] on 44468 rows (base rate 0.88); gemini low-minus-other None (n_low 0); skip gate 371 trades -0.283R/day vs baseline -0.283R/day
- 實驗 **E-040**：inconclusive（證據等級 `development`，登錄前已有 35 次使用重疊）：H-007 inconclusive: gemini replay 2026-06-01..2026-12-12, baseline 377 trades mean -0.102R, -0.275R/day; cheapest hours 172 trades mean -0.075R; delta mean 0.027R CI [-0.043, 0.117], delta per day 0.183R
- 實驗 **E-046**：refuted（證據等級 `development`，登錄前已有 55 次使用重疊）：SMC H-027_sweep_reversal: 1312 trades, mean -2.22 bp CI [-3.99, -0.32], -1.40 bp/day, R -0.279, PF 0.77 -> refuted; no-trade 0 bp/day
- 實驗 **E-047**：refuted（證據等級 `development`，登錄前已有 56 次使用重疊）：SMC H-028_fvg_continuation: 3610 trades, mean -1.16 bp CI [-2.3, -0.02], -2.03 bp/day, R -0.111, PF 0.90 -> refuted; no-trade 0 bp/day
- 實驗 **E-049**：inconclusive（證據等級 `development`，登錄前已有 58 次使用重疊）：H-029 inconclusive: cost/risk gate 0.1: base 4922 trades mean -0.156R -0.370R/day; gated 2538 mean -0.093R -0.113R/day; delta 0.063R CI [0.011, 0.114]; no-trade 0R/day

## 5. 已登錄、尚未有結果的實驗

- ~~E-003~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-004~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-016~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-017~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-020~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-021~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-023~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-024~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-026~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-027~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-029~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-030~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-032~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-033~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-034~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-035~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-036~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-037~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-038~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-041~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-042~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-043~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-044~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-045~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-048~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-050~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-051~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-052~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-053~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- ~~E-054~~ 已作廢（執行前發現設計缺陷，見決策紀錄）
- **E-055** → H-016（exploratory）：`exp_h016_forward_v1`；審查：未通過：no approving independent critic review  
  判定規則：At cost x1: Sharpe(MANAGED) - Sharpe(CONST_EQUAL_EXPOSURE) <= 0 -> refuted; > 0 with month-bootstrap 95% CI lower bound > 0 and > 0 at cost x3 -> supported; otherwise inconclusive. Regime split is report-only.
  - 審查 `mechanical` → **approve**：data reuse: evaluation windows overlap 14 earlier uses; evidence is development only

## 6. 所有實驗結果與下一個問題

- **E-001**（H-001）`refuted` / `reuse_contaminated`：timing skill beyond monthly drift (2018-2023 CI > 0 and 2024+ > 0): ['H1_C_frozen']; controls OK  
  下一個問題：is the skill stable forward (fresh data only)?  
  紀錄：`training_runs/20261111T111328Z_research_e001_exp_edge_decomposition_v1`
- **E-002**（H-002）`inconclusive` / `development`：weekly-horizon verdicts: {'REAL10Y_CHG_20D': 'refuted', 'COT_MM_NET_PCT_OI': 'inconclusive'}  
  下一個問題：if weekly horizon also fails, these exogenous families carry no usable edge for XM gold CFDs  
  紀錄：`training_runs/20261111T140822Z_research_e002_exp_information_horizon_v1`
- **E-006**（H-008）`inconclusive` / `development`：inconclusive: Sharpe INTRADAY_LONG vs ALWAYS_LONG (cost x1): 2018-2022 0.152 vs -0.029, 2023+ 0.999 vs 0.773; better in both windows at cost x1.5, live31 and low swap: False  
  下一個問題：session structure carries no usable edge at these costs; prefer H-003/H-009+ questions  
  紀錄：`training_runs/20261111T144849Z_research_e006_exp_session_structure_v2`
- **E-007**（H-005）`refuted` / `development`：Sharpe MANAGED - CONST_EQUAL_EXPOSURE: 2018-2023 -0.061 (CI [-0.292, 0.162]), 2024+ 0.524; cost x3.0 2018-2023 -0.072; shuffled >= managed 0.65  
  下一個問題：second-moment sizing alone is not an edge; test H-011 forecasting quality  
  紀錄：`training_runs/20261111T150249Z_research_e007_exp_vol_managed_v2`
- **E-005**（H-004）`refuted` / `development`：refuted: sessions with excess over proportional drift passing all rules: none; best 2018-2022 excess t 0.75 (Sidak p over 8: 0.872)  
  下一個問題：session structure carries no usable edge at these costs; prefer H-003/H-009+ questions  
  紀錄：`training_runs/20261111T150317Z_research_e005_exp_session_structure_v2`
- **E-008**（H-011）`refuted` / `development`：refuted: FROZEN h=1 2018-2023 QLIKE HAR/EWMA_FIT 1.1392 (DM t 2.94, p 0.9984), HAR better in 1/6 years, regimes {'low': 1.1849, 'mid': 1.1215, 'high': 0.74}; DM t lag 22 2.26; scaled-Parkinson agrees True (descriptive)  
  下一個問題：keep EWMA as the volatility input for H-014/H-018; test whether GVZ adds information  
  紀錄：`training_runs/20261112T020611Z_research_e008_exp_vol_forecast_v1`
- **E-010**（H-014）`refuted` / `development`：refuted: general: refuted (A/R 1.1248, DM t 3.09, Sidak p 1.0, gain -12.48% ub95 -5.83%, years 2/6, lag2 A/R 1.1183, A/P 1.116); extreme: refuted (A/R 1.5593, DM t 5.4, Sidak p 1.0, gain -55.93% ub95 -38.91%, years 0/6, lag2 A/R 1.4282, A/P 1.5058); regime_up: refuted (A/R 1.1101, DM t 2.47, Sidak p 1.0, gain -11.01% ub95 -3.68%, years 2/6, lag2 A/R 1.1025, A/P 1.1069)  
  下一個問題：H-018 with EWMA_094 stays next; a supported question names GVZ only for that question and needs forward data before any runner use  
  紀錄：`training_runs/20261112T130455Z_research_e010_exp_gvz_increment_v1`
- **E-011**（H-020）`inconclusive` / `development`：descriptive diagnostic of fixed-parameter drift; see report tables (no verdict)  
  下一個問題：pick the dominant measurable part and preregister a forward-data test for it  
  紀錄：`training_runs/20261112T135155Z_research_e011_exp_fixed_param_drift_v1`
- **E-009**（H-018）`aborted` / `development`：aborted before any evaluation: the pre-run guard found GOLD# swap_mode 0 (DISABLED) where the design assumed swap in points; bars were fetched but no signal, trade or P&L was computed  
  下一個問題：E-012: same design with the account's actual swap (0) and the quoted swap as stress  
  紀錄：`training_runs/20261112T135141Z_research_e009_exp_vol_sizing_v1`
- **E-012**（H-018）`inconclusive` / `development`：underpowered: 2024+ 274 trades / 33 months with trades; Sharpe EWMA_RISK 1.291 vs FIXED_RISK 1.087 (delta 0.204, 95% month-block CI [-0.29, 0.617]); vol-matched MDD -5.401% vs -4.877%, CVaR5 -91.025 vs -93.608 bp; alpha on FIXED+market {'alpha_bp': 0.625, 'nw_t': 1.41, 'betas': [0.7317, -0.0121]}; delta Sharpe spread x2 0.202, quoted swap x1.5 0.207; descriptive EWMA_TARGET vs FIXED_RISK {'delta_sharpe': 0.032, 'ci': [-0.278, 0.344]}, vs CONSTANT_NOTIONAL {'delta_sharpe': 0.111, 'ci': [-0.412, 0.621]}; hour R^2 of weight ratios {'EWMA_RISK': 0.072, 'EWMA_TARGET': 0.065, 'CONSTANT_NOTIONAL': 0.081}  
  下一個問題：if no sizing value: turn to questions with a different economic mechanism (H-008/H-013/H-009)  
  紀錄：`training_runs/20261112T142415Z_research_e012_exp_vol_sizing_v1`
- **E-013**（H-021）`supported` / `development`：supported: VR_day P0 0.4341 P1 0.932 (delta 0.4979, CI [0.405, 0.5979]), VR_week delta 0.4577 (CI [0.2796, 0.6539]); RV level P1/P0 0.4653, VR-adjusted 0.999; change months {'spread_zero_share': '2018-10', 'h1_bars_per_day': '2018-04', 'm1_zero_return_share': '2020-03'}; findings: M1 spread field: confirmed_defect; H1 spread field: confirmed_defect; D1 spread field: confirmed_defect; session length: confirmed_collection_change; RV level shift: intraday_reversal_excess_consistent_with_quote_noise; external cross-check: undetermined  
  下一個問題：excluding or re-weighting any period needs its own preregistration; past results stay as recorded and reruns on other periods are not confirmatory  
  紀錄：`training_runs/20261112T154049Z_research_e013_exp_data_quality_v1`
- **E-014**（H-009）`refuted` / `development`：Q2 (H-009 volatility clause; replay clause untested) refuted: next-30m volatility ratio after top-decile spread z 0.9647 (CI [0.8841, 1.0471], threshold 1.2; excl. rollover 0.9655, by year {2023: 0.9479, 2024: 0.9074, 2025: 1.0753, 2026: 0.9407}, median-based 1.0159), increment beyond recent variance -0.0045 log RV (CI [-0.047, 0.0442]), anomaly share 0.163; Q1 cost model not_reliable: MAE ratio hour-of-week/global 0.9451 (CI [0.9288, 0.9635], excl. rollover 0.9288), adaptive vs same-window global 0.9549; Q3 bar SPREAD field = min of the minute's tick spreads (tick mean / bar mean 1.2126), demo fills 1162 with mean adverse -0.04 points; H-013 cost input ready: False  
  下一個問題：H-009 replay clause (filtered entries' net R) and H-013 with the cost model recorded here  
  紀錄：`training_runs/20261116T153137Z_research_e014_exp_spread_cost_v1`
- **E-015**（H-023）`supported` / `development`：supported: recommended entry bound C95, exit bound E95x (spikes covered {'entry': False, 'exit': False}). Forward 2025-01-01+ (242 sampled days). ENTRY: A_fixed cov 0.6829 (CI [0.5388, 0.7936], years {'2025': 0.7322, '2026': 0.6266}, rollover 0.4337, HH:00 0.6605, uncovered 0.0758, bound/cost 0.99, high-cost miss 1.0) fail: coverage,coverage_ci_lower,every_year,rollover,other_hours,hour_start,uncovered_cost_share; A_cal cov 0.7001 (CI [0.5343, 0.8155], years {'2025': 0.7395, '2026': 0.6552}, rollover 0.4503, HH:00 0.6777, uncovered 0.0738, bound/cost 0.996, high-cost miss 1.0) fail: coverage,coverage_ci_lower,every_year,rollover,other_hours,hour_start,uncovered_cost_share; A_x1.5 cov 0.9728 (CI [0.961, 0.9832], years {'2025': 0.9654, '2026': 0.9812}, rollover 0.7978, HH:00 0.9462, uncovered 0.0371, bound/cost 1.484, high-cost miss 1.0) fail: rollover,uncovered_cost_share; A_x2 cov 0.9838 (CI [0.9729, 0.9919], years {'2025': 0.9753, '2026': 0.9936}, rollover 0.8737, HH:00 0.9709, uncovered 0.0268, bound/cost 1.979, high-cost miss 0.9945) fail: not_too_loose; B95 cov 0.9547 (CI [0.9331, 0.9696], years {'2025': 0.9567, '2026': 0.9524}, rollover 0.7363, HH:00 0.9201, uncovered 0.0447, bound/cost 1.186, high-cost miss 1.0) fail: rollover,uncovered_cost_share; C95 cov 0.9573 (CI [0.9226, 0.9794], years {'2025': 0.9663, '2026': 0.947}, rollover 0.9562, HH:00 0.9317, uncovered 0.0275, bound/cost 1.272, high-cost miss 1.0) PASS; D95 cov 0.9591 (CI [0.9307, 0.9797], years {'2025': 0.9566, '2026': 0.962}, rollover 0.9513, HH:00 0.9332, uncovered 0.0261, bound/cost 1.326, high-cost miss 1.0) PASS. EXIT (+60 min): B95 cov 0.9418 (CI [0.9207, 0.956], years {'2025': 0.9496, '2026': 0.933}, rollover 0.5389, HH:00 0.9256, uncovered 0.0676, bound/cost 1.157, high-cost miss 1.0) fail: rollover,uncovered_cost_share; C95x cov 0.9527 (CI [0.917, 0.9744], years {'2025': 0.9561, '2026': 0.9488}, rollover 0.8947, HH:00 0.9345, uncovered 0.0388, bound/cost 1.223, high-cost miss 1.0) fail: uncovered_cost_share; D95x cov 0.954 (CI [0.9252, 0.9776], years {'2025': 0.9454, '2026': 0.9639}, rollover 0.8838, HH:00 0.9364, uncovered 0.0384, bound/cost 1.275, high-cost miss 1.0) fail: uncovered_cost_share; E95x cov 0.9545 (CI [0.9462, 0.9628], years {'2025': 0.9548, '2026': 0.9542}, rollover 0.9509, HH:00 0.9434, uncovered 0.0152, bound/cost 1.427, high-cost miss 0.6574) PASS. Stress coverage {'A_fixed_x1': 0.6829, 'A_fixed_x1.5': 0.9728, 'A_fixed_x2': 0.9838}. Factor tick-mean/bar: calibration 1.2237, forward by year {'2025': 1.2107, '2026': 1.1778}, stable True; rollover flag 23/0/1 holds True (0.9895 of months); demo round trips 581 profit = fill-price difference 1.0  
  下一個問題：H-013 preregistration v2 with the recommended bounds, or a richer cost source if none passed  
  紀錄：`training_runs/20261117T021737Z_research_e015_exp_cost_bound_v1`
- **E-018**（H-012）`aborted` / `development`：computation finished but the manifest failed provenance validation (raw_snapshot_retained was a string; source_files[0].retention_status missing); run finalized as aborted; no outcome inspected  
  下一個問題：rerun as E-019 with the format-only fix  
  紀錄：`training_runs/20261218T084442Z_research_e018_exp_h012_v1`
- **E-019**（H-012）`refuted` / `development`：H-012 refuted: 590 events (low-liquidity 23/0/1, 2018-11..2022), 60-min mean net reversion with ESTIMATED cost base -0.6289 (CI [-0.9053, -0.4035]), conservative -1.1916, D-020 1.21 -0.4157, base x1.5 -0.9619; break-even multiplier scale {'status': 'root', 'm': 0.05554562092588089}; cost_dependent False  
  下一個問題：spike reversion at low liquidity does not cover estimated cost  
  紀錄：`training_runs/20261218T084806Z_research_e019_exp_h012_v1`
- **E-022**（H-024）`aborted` / `development`：experiment raised an exception  
  下一個問題：fix and preregister again  
  紀錄：`20261218T163058Z_research_e022_exp_v2_selection_v1`
- **E-028**（H-025）`inconclusive` / `development`：H-025 inconclusive: 2044 days 2019..2026-12-12, early 01:00->16:30 sign, late 16:31->22:50; net 1.628 bp CI [-1.101, 4.351]; D 6.757 bp CI [1.183, 12.291]; 2019-22 -0.718, 2023+ 4.007; spread x1.5 1.010 bp  
  下一個問題：evidence insufficient either way; no rule change from this result  
  紀錄：`training_runs/20261218T164641Z_research_e028_exp_intraday_momentum_v1`
- **E-025**（H-024）`inconclusive` / `development`：E-022 inconclusive: walk-forward 21 months 2025-04..2026-12-12, 5 seeds; M1 (LCB, min n) monthly R 0.001 CI [-0.729, 0.685], 394 trades/seed; M1-M0 0.689 CI [-0.875, 2.088]; M0 -0.688, M2 -2.397, B2 -168.938, B3 -28.139 R/month; selection rank corr median 0.140  
  下一個問題：selection does not rescue the v2 signal; look for information the model lacks  
  紀錄：`training_runs/20261218T163555Z_research_e025_exp_v2_selection_v1`
- **E-031**（H-026）`refuted` / `development`：H-026 refuted: FULL 6014 trades 2021-01..2026-10, net -1.611 bp CI [-2.796, -0.332]; FULL-OWN 0.278 bp CI [-1.153, 1.715]; OOS R2 FULL -0.0047 OWN -0.0008; spread x1.5 -2.093 bp  
  下一個問題：this fixed Ridge design on these cross-asset returns did not pay net of the estimated cost; other designs are not ruled out  
  紀錄：`training_runs/20261218T171534Z_research_e031_exp_cross_asset_v1`
- **E-039**（H-013）`inconclusive` / `development`：H-013 inconclusive: AUC 0.932 CI [0.922, 0.942] on 44468 rows (base rate 0.88); gemini low-minus-other None (n_low 0); skip gate 371 trades -0.283R/day vs baseline -0.283R/day  
  下一個問題：evidence insufficient either way (few trades); no rule change from this result  
  紀錄：`training_runs/20261219T113026Z_research_e039_exp_gemini_cost_gate_v1`
- **E-040**（H-007）`inconclusive` / `development`：H-007 inconclusive: gemini replay 2026-06-01..2026-12-12, baseline 377 trades mean -0.102R, -0.275R/day; cheapest hours 172 trades mean -0.075R; delta mean 0.027R CI [-0.043, 0.117], delta per day 0.183R  
  下一個問題：evidence insufficient either way (few trades); no rule change from this result  
  紀錄：`training_runs/20261219T115240Z_research_e040_exp_gemini_cost_gate_v1`
- **E-046**（H-027）`refuted` / `development`：SMC H-027_sweep_reversal: 1312 trades, mean -2.22 bp CI [-3.99, -0.32], -1.40 bp/day, R -0.279, PF 0.77 -> refuted; no-trade 0 bp/day  
  下一個問題：these fixed SMC rules do not beat no-trade net of cost  
  紀錄：`training_runs/20261219T141636Z_research_e046_exp_smc_structure_v1`
- **E-047**（H-028）`refuted` / `development`：SMC H-028_fvg_continuation: 3610 trades, mean -1.16 bp CI [-2.3, -0.02], -2.03 bp/day, R -0.111, PF 0.90 -> refuted; no-trade 0 bp/day  
  下一個問題：these fixed SMC rules do not beat no-trade net of cost  
  紀錄：`training_runs/20261219T141659Z_research_e047_exp_smc_structure_v1`
- **E-049**（H-029）`inconclusive` / `development`：H-029 inconclusive: cost/risk gate 0.1: base 4922 trades mean -0.156R -0.370R/day; gated 2538 mean -0.093R -0.113R/day; delta 0.063R CI [0.011, 0.114]; no-trade 0R/day  
  下一個問題：evidence insufficient either way; no rule change from this result  
  紀錄：`training_runs/20261219T141753Z_research_e049_exp_cost_aware_v1`

## 7. 決策紀錄

- **D-001** Stop new price-only short-horizon timing variants (new indicators, thresholds, TP/SL, model swaps on the same features)：Gen1-21, the S4 family and the 2026-11 labs (O-008) cover this space; every positive result so far looks like drift (O-004). New work must add information, change the cost structure, or test a premise
- **D-002** Only data after 2026-11-12 or newly acquired sources can be confirmatory：all GOLD# history up to 2026-11-11 was inspected; the ledger refuses confirmatory preregistrations on used windows
- **D-003** Start with E-001 and E-002：highest information gain per cost: E-001 tells whether price-only timing has any skill beyond drift; E-002 whether the closed exogenous families were closed for the wrong reason
- **D-004** 更正 E-001：排除樣本內的 H1_C 後，沒有候選在兩個區間都有正時機殘差，H-001（候選優勢只是順勢報酬）視為成立；E-002 實質利率在週線也失敗，COT 僅弱且未勝過一直做多，H-002 inconclusive；H-006 前提不成立，暫停。：實驗設計錯誤：模型候選的評估區間必須排除其訓練區間。之後的預先登記須寫明每個候選的訓練區間，並只在其後的資料評估。
- **D-005** Start E-003 (H-004) and E-004 (H-005)：D-004 left price-only timing closed; these test cost structure and second-moment sizing, neither of which predicts direction
- **D-006** 依證據強度重新分類並縮小結論範圍：H-001 改為『未找到顯著優勢』、H-002 改為『樣本不足』；D-001 的範圍縮小為『同一組價格特徵的方向預測參數／模型變體已過度研究，需要新資料』；作廢 E-003、E-004（執行前審查發現設計缺陷，從未產生結果）；H-004 只保留時段方向問題，成本問題移到 H-008：H-001：只檢驗了 3 個固定候選（TP3/SL1.5/48h），H1_C 樣本外只有 274 筆，無法偵測 < 0.15R 的時機能力；這不代表價格型策略或機器學習沒有研究價值。H-002：實質利率部分符合預先登記的推翻條件，COT 方向在兩段一致但 |t| < 1.4，資料只到 2024。D-001：更多同類變體在同一段歷史資料上無法產生獨立證據，只能用 2026-11-12 之後的資料或新資訊、新預測目標（H-011、H-013）判定。E-003 缺：成本與方向未分開、無方向曝險對照、缺換日段、無成本壓力測試與 Sharpe/Calmar/回撤；E-004 缺：與 w=1 比較的風險預算不同、無權重打亂對照、成本與 swap 只有單一假設。
- **D-007** E-005、E-006、E-007 判讀：H-004 推翻（範圍：4 個固定時段、每天 >= 約 4 bp 的方向效果）；H-005 依預先登記規則推翻（2018-2023 無改善），但 2024+ 有強烈效果，另立 H-016 用前瞻資料確認；H-008 維持 inconclusive（結論取決於 swap 水準：今日利率下盤中持有在所有點差情境都較好，swap 減半時 2018-2022 沒有優勢），另立 H-017 檢驗套用到 H1 C runner：不在看到結果後改判定規則；E-007 兩段期間相反，屬於 regime_dependence，不能用已看過的 2024+ 再確認；E-005 的推翻門檻偏寬（審查員註記），所以只排除大效果；E-006 的唯一失敗格是 2018-2022 swap x0.5，因此結論應限定在『今日 swap 水準』
- **D-008** H-011 分兩層：E-008 只檢驗統計預測能力（H-011 的預測子句）；條件報酬分布子句延後；交易決策價值另立 H-018，於 E-008 有結果後才預先登記 E-009。E-008 結果如何對應下一步：supported → E-009 用 HAR 凍結預測；refuted／not_significant → E-009 改用 EWMA，問題變成『任何波動預測是否改善決策』；無論哪個結果，H-014（GVZ）以 E-008 中表現最好的『FROZEN 2014-2017 參數』模型為基準，不得改用看過 2024+ 後選的模型：避免把『預測誤差較小』和『可以賺錢』混在同一個實驗；兩層都要能各自被推翻
- **D-009** E-008 依預先登記規則判為 refuted：凍結 2014-2017 參數的 HAR 在 2018-2023 h=1 QLIKE 顯著差於 EWMA_FIT（比值 1.139，DM t 2.94，lag 22 t 2.26，6 年中僅 1 年較好）。H-011 預測子句設為 refuted，範圍限於『此設定、凍結參數』；不代表 HAR 類模型無用，也不涵蓋條件報酬分布子句。依 D-008：E-009（H-018）改用 EWMA_094 作波動輸入，問題是『任何波動預測是否改善決策』；H-014（GVZ）以 EWMA_094 為基準。EWMA_094 是 E-008 主要窗口中最佳的 FROZEN 模型，且沒有任何擬合參數。不得改用 RECURSIVE HAR 或 2024+ 表現較好的模型。H-019 只能用前瞻資料判定：照預先登記執行，不在看到結果後改寫判定；EWMA_094 原本就是預先宣告的對照，選它不引入新的擬合；但它是依 2018-2023 結果選出，所以 E-009／H-014 在 2018-2023 的結果須標示此選擇
- **D-010** H-014 先只檢驗波動子句，問題是『資訊增量』：同一種擬合、同一批資料列下，加入 GVZ 的模型是否優於只用價格歷史（EWMA_094）的模型；不是單純追求比 EWMA 更低的誤差。分三個預先指定的問題：一般波動（h=5）、極端波動（未來 5 日超過過去 90 百分位）、狀態轉變（未來 22 日波動升到過去 22 日的 1.5 倍以上），Sidak 校正 3 次。溢酬預測報酬的子句延後。GVZ 時間規則：起點 t 只用美國日期 <= t-1 日的值（歷史發布時間無法驗證，採保守延遲），另以再晚一筆的 lag 2 作為必要條件。實驗編號 E-010；E-009 保留給 H-018。H-018 保留為下一個獨立方向：在固定交易訊號下，檢驗 EWMA_094 波動預測能否改善風險調整後報酬、最大回撤或尾部風險，核心不是預測準確度；E-010 結果不改變 H-018 的波動輸入（仍為 EWMA_094），除非某個問題 supported 且經前瞻資料確認。GVZ 與任何未驗證模型都不接入 Runner：把重新校準的效果和新資訊的效果分開；預先固定問題、期間、參數與狀態，避免事後挑選
- **D-011** E-010 依預先登記規則三題皆 refuted（general A/R 1.125 DM t 3.09；extreme 1.559 t 5.40；regime_up 1.110 t 2.47；lag 2 與對照 P 方向一致）。H-014 波動子句設為 refuted，範圍限於『GVZ 以 log 水準、lag 1、2014-2017 凍結係數加入EWMA_094 模型』；依審查意見，這表示凍結的 GVZ 模型樣本外較差，不代表 GVZ 不含資訊；報酬子句未檢驗。2024+ 的 general A/R 0.98、h22 0.92 只是描述，不得用來挽回結論。H-018 不變：下一個獨立研究方向，以 EWMA_094（無擬合參數）作波動輸入，在固定交易訊號下檢驗風險調整後報酬、最大回撤與尾部風險，編號 E-009。GVZ 的尺度不變形式（相對自身過去的變化）屬事後想法，若要研究須另立假設並只用前瞻資料判定；目前不登記：照預先登記執行；兩次失敗都指向凍結的水準校準，但這是看過結果後的歸納，不能在同一段資料上再驗證
- **D-012** 暫停尋找新的波動預測模型。E-009（H-018）：固定 H1 C 凍結訊號與出場（TP 3／SL 1.5 ATR／48h，一次一筆），只改變進場時固定的部位大小。主要比較為巢狀設計：EWMA_RISK = 固定風險倉位 × (σ_ref/σ_EWMA) vs 固定風險（固定風險本身已以 H1 ATR 調整；審查發現直接以 EWMA 取代 ATR 主要只是按進場小時重新加權，所以改成保留同一個 ATR 停損、只加入日線 EWMA 縮放）。純目標波動（EWMA_TARGET）與固定名目（CONSTANT_NOTIONAL，runner 固定手數的對應）只作描述，各自附信賴區間。不測不交易濾網，因為它會改變交易樣本。判定只用 2024+（H1 C 在 2014-2022 擬合、2023 選門檻）；2018-2023 為樣本內，只作描述。H-018 原 falsified_if 的點估計寫法由 E-009 預先登記的檢定式規則取代。E-011（H-020）為獨立的描述性診斷，不判定任何假設，不混入 E-009。若 E-009 顯示部位管理沒有額外價值，轉向不同經濟機制的問題（H-008／H-013／H-009）：訊號固定才能把部位管理的價值和方向預測分開；同一套交易、同一成本、同一槓桿上限，並以事前預算對齊與事後波動對齊兩種尺度報告
- **D-013** E-009 在任何計算前被 swap 單位檢查中止（GOLD# swap_mode 為 DISABLED），記為 aborted；Runner 修正為也能接住模組拋出的 SystemExit。E-012 沿用 E-009 已審查的設計，只改 swap：基準情境用帳戶實際 swap（0），報價 swap_long×1.5 改為壓力情境。O-016 推翻了 E-001／E-006／E-007 的 swap 成本前提：H-008（E-006 的『盤中優於持有』主要來自 swap）需以帳戶實際成本重新檢驗，狀態維持 inconclusive；H-017（換日前平倉以省 swap）的前提不成立，設為 parked。E-011 的判讀記為 O-015，可檢驗的後續方向登記為 H-021（資料品質，可用一致性比較檢驗）與 H-022（只用前瞻資料）：成本前提必須以真實成交紀錄驗證；中止發生在看到任何結果之前，所以沿用同一設計不構成事後調整。揭露：E-009 與 E-012 之間已看過 E-011 的描述結果（O-015，波動水準，沒有部位管理的損益）；trials_in_family 會把這次中止算成 H-018 家族的一次嘗試
- **D-014** H-018 設為 underpowered：E-012 既不能排除 0.2 Sharpe 量級的改善，也不能排除同量級的惡化；風險面（同波動回撤、集中度）沒有改善跡象。以 H1 C 每年約 100 筆的頻率，要把 CI 半寬從約 0.45 縮到 0.2 需要約 5 倍資料（十年以上），所以 H-018 以 H1 C 繼續累積的資訊增益很低，調降優先序；不更動任何 Runner。依使用者指示，部位管理沒有可證實的額外價值，研究轉向不同經濟機制：優先順序依 Priority Engine，其中 H-008 必須先以帳戶實際 swap（O-016）重新設計。：照預先登記執行；underpowered 不是推翻，但在可預見的資料量下也無法判定，繼續投入的價值低
- **D-015** 使用者決定的順序：H-021（歷史資料可信度）→ H-009（點差異常與可執行性）→ H-013（交易經濟優勢判斷，主要方向），並改進 Priority Engine（前提有效性、資料可用性、假說依賴、已有反證與範圍、研究多樣性、資料品質對下游的影響；失效假說自動轉入適當狀態並保留原因與證據）。E-013 是資料診斷：不訓練模型、不評估策略、不得用來重新宣稱任何過去策略具有獨立樣本外優勢。外部獨立黃金資料（Stooq／Dukascopy／Yahoo）在 2026-11-12 從本機無法取得，改以 GOLD# 的 M1／H1／D1 互相核對與 GOLD#／EURUSD／XAUEUR# 交叉匯率恆等式核對；能只靠外部資料判定的部分歸為無法判定：後續所有研究都依賴歷史資料；先確認哪些缺陷已證實、哪些是真實市場差異、哪些無法判定
- **D-016** H-021 設為 supported（範圍：2018 年前 H1 層級的價格統計受換日時段型態嚴重放大）。資料使用規則：任何以 H1（或更細）價格統計擬合、校準或估計成本的研究，預設只用 2019-01-01 之後的資料；2018 為過渡年；2019 之前的期間只能在預先登記中說明理由並把它當成獨立的資料品質條件。點差研究只能用 2018-10 之後（之前欄位缺失）。受影響的既有結論（保留原紀錄，不改寫，只註記）：E-008／E-010 的凍結模型以 2014-2017 擬合，主要學到被放大的波動水準；O-013 至 O-015 中『固定參數退化／目標分布改變／校準漂移』大部分應歸因於資料而非市場；H-019／H-022 的前提需重新審視；H1 C 的訓練期 2014-2022 包含受影響期間（其 2024+ 評估不因此失效，但模型可能學到換日瑕疵），Demo Runner 不更動，是否重新訓練由使用者決定並另行預先登記。不得以 E-013 重新宣稱任何過去策略的樣本外優勢：後續研究的資料基礎必須先可靠；把資料缺陷、收集方式改變與未判定部分分開記錄
- **D-017** Priority Engine 依賴圖（第一版）與上游標記。資料：2014-2017 H1 與 2018 H1（過渡年）標為 defective，2018-10 前的 SPREAD 欄位標為 defective，2019+ H1 與 2025+ M1 為乾淨葉節點；前提：本 demo 帳戶隔夜收 swap 標為 invalid。依賴：E-008／E-010 以 2014-2017 擬合；E-011 重建兩者的凍結參數；E-012 用 H1 C 訊號並以 2018-2023 校準；E-001 用 H1 C；model:h1_c 以 2014-2022 擬合；model:gemini 以 2025+ M1；O-013／O-014／O-015／O-017 分別以 E-008、E-008+E-010、E-011、E-012 為證據；H-019、H-020、H-022 以這些觀察為前提；H-018 以 E-012／O-017 為證據；H-008、H-017 以隔夜收 swap 為前提；H-011、H-014 的結論以 E-008、E-010 為證據。只宣告依賴，不改變任何實驗結果或已結案假說的狀態：E-013 證明上游資料出問題時，下游假說仍可能被當成有效證據；讓引擎沿依賴路徑追蹤受影響的證據並據以重排
- **D-018** 核准（使用者 2026-11-16 指示）：H-008 設為 premise_invalid（隔夜收 swap 的前提在本帳戶不成立，停止依原假設推進）；H-019、H-022 設為 needs_revalidation（前提來自受 2014-2017 資料影響的觀察；不等於被推翻）。model:h1_c 經 D-017 標為訓練資料可能受污染，2024+ 評估保留，Demo Runner 不變，是否重訓另行預先登記。引擎另建議 H-017 premise_invalid、H-018 與 H-020 needs_revalidation，屬系統建議，未在本決策核准：區分已核准的研究決策與系統自動建議；needs_revalidation 只代表證據基礎需要以 2019+ 資料重新驗證
- **D-019** 核准（使用者 2026-11-16）：H-017 設為 premise_invalid，範圍僅限已確認的本 demo 帳戶條件（swap_mode=DISABLED，O-016），不擴及其他 XM 帳戶；H-018、H-020 設為 needs_revalidation（依賴受影響資料，不是被推翻）。H-009 設為 testing（E-014）。E-001～E-007 依賴稽核：E-001、E-005、E-006 的開發期 2018-2022/2023 以 H1 計算，含過渡年 2018，宣告依賴 data:gold_h1_2018（E-001 另依賴 model:h1_c）；E-002、E-007 只用 D1，不受影響，宣告依賴 data:gold_d1_all；E-003、E-004 已作廢不宣告。H-001、H-004 的結論分別以 E-001、E-005 為證據。歷史結論與觀察一律不改寫：使用者核准系統建議；補齊依賴圖讓受 2018 過渡年影響的證據被標註
- **D-020** H-009 設為 refuted（範圍：XM GOLD# 2023-2026 以 M1 bar 點差欄位定義的同時段異常擴大，之後 30 分鐘的實現波動不高於其他時刻；依 H-009 的推翻條件『實現波動比 < 1.2』成立，回放淨 R 條款未測，tick 層級滑價未測）。H-013 成本輸入規則：E-014 依預先登記判定成本輸入未就緒（Q1 not_reliable），因此 H-013 不得使用週內小時成本模型；可用的是近 90 天的平均點差水準（各年偏差 ±6.3% 內）乘以 tick／bar 係數 1.21，另加換日時段旗標，並以成本 ×1.5、×2 壓力測試；任何更精細的成本模型需另行預先登記。依賴：H-013、H-007、H-012 以 E-014 為成本證據；H-013 data_quality 由 5 降為 4（成本輸入只能用保守水準）：研究結果自動進入排序；點差異常不預告波動，H-009 停止推進；H-013 的成本假設必須反映 bar 欄位低估與水準漂移
- **D-021** 使用者授權（2026-11-17，第五階段）：(1) Priority Engine v2 生效：生命週期、證據品質、前提、資料品質、執行資格、使用者核准分開計算；樣本不足改為不隨狀態消失的證據品質條件（修正 D-019 使 H-018 +2 的缺陷，v1 歷史凍結於 research_memory/rerank_history_engine_v1.md）；同一根因每個維度只計一次；研究執行器在任何前置條件未成立時拒絕正式執行。(2) H-013 只核准研究設計與可行性檢查（design_only），不核准正式驗證；成本輸入未通過可靠性門檻（E-014 Q1 not_reliable）列為開放的證據品質條件；正式驗證的前置條件：成本上界（E-015 supported）、新版預先登記通過審查、交易樣本足夠。H-013 原有門檻不變，若要修改需新版預先登記與核准。(3) 新增 H-023（保守成本上界），核准在審查通過後正式執行 E-015。：排名不等於執行資格；負面證據不能因狀態替換而提高優先分數；H-013 排名第一，但成本輸入尚未可靠
- **D-022** E-015 依預先登記判定 supported（推薦進場上界 C95、出場上界 E95x）。H-023 的狀態變更屬於研究結論，留待使用者核准（系統建議 supported），本決策不設定。H-013 的 cost_upper_bound 前置條件依 D-021 的 met_by 規則機械性成立；H-013 仍因核准層級 design_only、新版預先登記未審查、交易樣本不足而不可正式執行，cost_input_unreliable 條件維持開放，待使用者核准 E-015 結論後再以附證據的決策關閉。H-013 成本規則（綁定，依 E-015 規則）：進場成本 = C95；因 spikes_covered=false，回測與實盤都必須跳過即時報價高於 C95 的進場；出場成本 = E95x × 2（出場尖峰未覆蓋，2 為未驗證的壓力值）；不持倉過週末；一筆來回只計一次點差。限制：C95 在 2026-03 單月覆蓋只有 0.76，gemini 成交分鐘的覆蓋 0.91，代表成本上界在部分月份與實際交易時刻偏低，H-013 必須另報 ×1.5、×2 壓力結果；1.21 係數逐年下降（2026 1.178），不得當作固定常數延用到未來，A 規則不得作為上界：研究結果自動進入排序與前置條件；研究結論與正式核准分開
- **D-023** E-016 is withdrawn (Codex review r2: revise 5 items) and replaced by E-017 with the same hypothesis and decision order; code and draft v7 fix the five items before any H-012 result was computed.：registered code changed (hash), so the runner requires a new preregistration; E-016 stays in the ledger as history
- **D-024** E-017 is withdrawn (Codex review r3: revise 1 item, descriptive path calendar) and replaced by E-018; decision rule, sample and costs unchanged.：registered code and draft changed (hash); no H-012 result has been computed
- **D-025** 使用者核准 H-012 以 E-018 正式執行（formal），接受登記中的假設：開發期 2018-11-01..2023-01-01；2018–2022 的點差用估計成本（近期 tick 急動倍數 × 歷史 bar 點差）；swap 用今日費率的假設（O-016 顯示 demo 帳戶當時 swap 停用，S4 情境為不收 swap 的對照）；原始 M1 CSV 未耐久保存，已在 manifest 如實揭露。：使用者 2026-12-18「XM 自主研發決策與執行授權」第 4 項：正式授權 Agent 自行完成 E-018 的核准登記、實驗執行、結果分析、獨立交叉驗證及 Git Push。E-018 已通過 research_critic 機械審查與 Codex 獨立確認（approve）。
- **D-026** S4 協定 v5 的平行前推模擬（parallel_shadow_v1，9 個虛擬帳戶）已凍結並核准：凍結 2026-12-18T15:56:35Z，前推窗口為伺服器時間 2026-12-21 00:00 至 2027-06-21 00:00（26 週，由 first_monday_after 唯一決定）。窗口結束前不計算任何策略結果；期間只做資料健康監控。結果只在截止後以一次 run 加一次 evaluate 產生，屆時證據等級只有在候選完全未變更時才可標為 clean_forward，且仍是模擬證據。：使用者 2026-12-18「XM 下一階段執行授權」第 1 項：授權 Codex 對最後兩項修正做限定確認，通過後由 Agent 凍結、建立核准檔、確認無真實下單能力、依協定計算起點、啟動模擬並建立健康檢查。限定確認 PASS（research_evidence/s4_protocol_v5/codex_review_confirm.md，commit 9c2d35f）。凍結清單 12 個模組不含 order_send/order_check；selftest 通過；guard 實測：2026-12-20 23:59 以前的開發窗口放行，跨過 2026-12-21 的窗口拒絕。
- **D-027** 核准 H-024 以 E-020 正式執行（formal）：v2 參數選擇方法的逐月前推比較，開發期證據。：使用者 2026-12-18「XM 下一階段執行授權」第 3 項：不要直接放棄 v2，優先改善參數選擇方法（最低有效樣本數、時間區段穩健性、多種子、選擇不確定性、與簡單基準公平比較），並在事前登記後自主執行必要的研究訓練；已看過的資料只能用於開發診斷，不得使用新 S4 資料。
- **D-028** 撤回 E-020：機械審查指出缺少 spec.cost_accounting（BLOCK）。E-020 未執行、未看任何結果；以 E-021 重新登記，只補上成本計算說明。：帳本 id 不可重用；修正前置欄位需要新的預先登記（同 E-018→E-019 的做法）。
- **D-029** 核准 D-022 的點差記帳與標籤公式（只限點差部分）：gemini 多單回放的點差成本 = 進場 C95；不分方向的標籤成本 = max(C95, E95x×2)；上界缺失時為『不可評估』，不補 0 或常數。滑價、佣金另計；E95x×2 是未驗證的壓力值，取最大值是標籤的設計選擇，不是已證明的完整上界。一旦用此公式產生結果，改公式需重新登記，舊結果保留。：H013_DECISIONS_FOR_USER.md 決策 1：Claude 與 Codex（T-012）各自獨立建議核准（Codex 加上只限點差的限定）。一筆來回只付一次點差已由手算與測試 test_cost_contract_is_one_spread_and_matches_by_hand 驗證；E-015 581 個來回的損益 100% 等於成交價差。依使用者 2026-12-18 的兩次授權，研究決策由 Agent 自主完成，不再列為人工待辦。
- **D-030** H-023 設為 supported（限定範圍）：E-015 推薦的進場上界 C95、出場上界 E95x。限制：證據等級 development（登錄前 14 次使用重疊）；尖峰未覆蓋（spikes_covered 進出場皆 false）；2026-03 單月覆蓋 0.76、gemini 成交分鐘 0.91；tick／bar 係數逐年下降（2026 年 1.178），不得當固定常數沿用。cost_input_unreliable 只在『E-015 原定義下已有合格的替代上界』範圍內解除；每日抽樣、排定出場、實際成交三項資格仍是各自的阻擋條件。後續研究須報告 ×1.5 與 ×2 壓力。：H013_DECISIONS_FOR_USER.md 決策 4：Claude 與 Codex 各自建議限定範圍核准；E-015 依預先登記所有門檻通過（C95 覆蓋 0.957，CI 0.923–0.979；E95x 0.955）。依使用者 2026-12-18 授權由 Agent 自主決定。
- **D-031** H-013 擱置（維持 open／design_only，不是推翻）：方案 1 能判定的 AUC 子題資訊量低，經濟條款兩個方案都檢定力不足（約需 10,684 筆，可歸屬約 68 筆）。重新啟動條件：有執行語義一致的證據支持『留下來的交易』成本後為正期望，並事前界定濾網的經濟效果與損失的交易頻率。O-028『不能再調時機』的措辭不延伸到排除所有條件式濾網。：H013_DECISIONS_FOR_USER.md 決策 3：Claude 建議暫緩、Codex 獨立建議擱置並註明不是推翻；E-021 等 v2 研究與新訊號探索的資訊價值較高。依使用者 2026-12-18 授權由 Agent 自主決定。
- **D-032** 撤回 E-021：Codex 獨立審查判 revise（跨月執行不連續、模型未保存、讀取邊界與依賴鎖定不足、月份 bootstrap 相依性）。E-021 未執行、未看任何結果；程式修正後以 E-022 重新登記。：帳本 id 不可重用；修正會改變判定輸入與程式，需要新的預先登記（同 E-018→E-019、E-020→E-021）。
- **D-033** 核准 H-025 以 E-023 正式執行（formal）：日內動能單一規則，開發期證據。：使用者 2026-12-18「XM 下一階段執行授權」第 4 項：H-012 已依事前規則否定，繼續探索其他具經濟價值的交易訊號，允許重新設計模型、Reward、特徵、交易決策與部位管理，不必局限於現有方法；第 5 項：研究、訓練、測試依既有授權自行完成。
- **D-034** 撤回 E-023：機械審查 BLOCK（缺 cost_multipliers 的 2x 壓力、cost_note 未說明 swap、metrics 缺 net_mean）。E-023 未執行、未看任何結果；以 E-024 重新登記，只補上這三項。：帳本 id 不可重用；修正前置欄位需要新的預先登記（同 E-020→E-021）。
- **D-035** E-022 已在載入資料時中止（aborted，run 20261218T163058Z_research_e022_exp_v2_selection_v1，未產生任何結果）：新加的讀取檢查比預先登記的語意更嚴，拒絕了 v2 高週期檔中 2026-12-16 00:00 的一根形成中 bar。E-022 保留 aborted 結果（不撤回）；修正檢查後以 E-025 重新登記。：帳本 id 不可重用；E-022 已有 aborted 結果，修正程式需要新的預先登記。
- **D-036** 撤回 E-024：Codex 獨立審查 revise（訊號與進場可能共用同一根 bar、CSV 雜湊未在讀前核對且未檢查分鐘唯一、缺出場 bar 的日子事後排除、CSV 未耐久保存、D 與 inconclusive 的措辭過度）。E-024 未執行、未看任何結果；修正後以 E-026 重新登記。：帳本 id 不可重用；程式與判定的執行語意改變，需要新的預先登記。
- **D-037** 撤回 E-026：Codex 第 2 輪 revise（提早收盤日的出場由事後缺 bar 推導、進場後仍會排除無出場 bar 的日子、保存範圍不足以重算跳過日）。E-026 未執行、未看任何結果；修正後以 E-027 重新登記。：帳本 id 不可重用；出場與樣本納入規則改變，需要新的預先登記。
- **D-038** 撤回 E-027：Codex 第 3 輪 revise（已進場交易可能因非有限值被靜默刪除、對照未配對主統計日、整天無 bar 的平日沒有紀錄、swap 敘述矛盾）。E-027 未執行、未看任何結果；修正後以 E-028 重新登記。同一任務的三輪審查已用完：E-028 只請 Codex 限定確認這四項修正，不擴大範圍，此超出 AGENTS.md 第 31 節三輪原則的情形記錄於此。：帳本 id 不可重用；四項都是不改變假設與判定的機械修正，限定確認比放棄已投入的事前設計更符合研究授權，並保留完整審查紀錄。
- **D-039** 核准 H-026 以 E-029 正式執行（formal）：跨資產資訊研究，開發期證據。：使用者 2026-12-18「XM 下一階段執行授權」第 4、5 項：探索其他具經濟價值的交易訊號，允許重新設計模型與特徵；研究、訓練依既有授權自行完成。
- **D-040** 撤回 E-029：Codex 第 1 輪 revise（持倉期 bar 存在性屬事後篩選、跨資產既有使用與多重比較揭露錯誤、年化與頻率口徑、缺逐月績效、抓取終點未防護、成本校準證據不足）。E-029 未執行、未看任何結果；修正後以 E-030 重新登記。H-026 的 novelty 敘述「第一次使用其他市場的價格資訊」有誤，更正為：跨資產資訊在本專案已有其他嘗試（cross_asset_combo_v1、ratio_lab_v1、Gen21 的 XAG），本次是這個固定設計的第一次測試。：帳本 id 不可重用；程式與判定的執行語意改變，需要新的預先登記；假設事件不可修改，所以在這裡更正。
- **D-041** 撤回 E-030：Codex 第 2 輪 revise（M1 點差取未來 5 分鐘內第一根而非精確分鐘、未核對新抓 H1 與既有 M1 同源同時鐘、OWN 月度 ×1.5 壓力漏算且缺月不列、報告與模型 metadata 殘留 H1 ×1.30／無 swap／固定 t+5 的舊語意）。E-030 未執行、未看任何報酬。更正 E-030 的 time_note：其他四個商品的價格在本專案已有其他跨資產研究使用，不是「沒有用過」。以 E-031 重新登記；這是 H-026 的第 3 輪（最後一輪）審查。：帳本 id 不可重用；成本定義與中止條件改變，需要新的預先登記。登記前只做了不含報酬的同源核對探測：10,127 組配對，最大差 0，H1 分鐘無 M1 的 100 次。
- **D-042** 依已審查的結果更新假設狀態：H-024（E-025，Codex agree，O-055）inconclusive；H-025（E-028，Codex agree，O-056）inconclusive；H-026（E-031，Codex agree，O-057）refuted（範圍限於該固定設計）。三者都是 development 證據。依使用者指示不為取得正面結果而反覆修改這些假設；H-024／H-025 若要取得獨立證據，只能凍結後在新資料上進行，須另行登記。：結果事件不會自動更新假設狀態；三個結果都已由另一個 Agent 獨立審查。
- **D-043** 依使用者 2026-12-19「XM 下一階段：交易機會品質與成本感知決策」第 1 項（優先推進 H-007 與 H-013，依既有研究治理完成預先登記、獨立審查及實驗），把 H-007、H-013 的核准層級設為 formal。H-013 的成本輸入條件以 E-015／D-022 結案（成本規則照 D-022 綁定執行）。H-013 其餘兩個前置條件（prereg_v2_reviewed、trade_sample）不在此結案，待 E-033 通過機械與獨立審查後另以決策記錄。：使用者明確授權；核准不代表任何結論。
- **D-044** 撤回 E-032、E-033：Codex 第 1 輪 revise（壓力結果用錯 R、P2 等待與占用、時段依進場分鐘、E-033 推翻規則變更未揭露）。兩者未執行、未看任何報酬；修正後以 E-034（H-007）、E-035（H-013）重新登記。：帳本 id 不可重用；程式與判定文字改變，需要新的預先登記。
- **D-045** 撤回 E-034、E-035：Codex 第 2 輪 revise（缺口時決策／進場時間與 P2 截止不一致、P2 未進場基準交易統計不完整）。兩者未執行、未看任何報酬；修正後以 E-036（H-007）、E-037（H-013）重新登記，這是第 3 輪（最後一輪）審查。：帳本 id 不可重用；進場語意改變，需要新的預先登記。
- **D-046** 撤回 E-036（未執行），以 E-038 重新登記 H-007：程式不變，只把 P2 門檻文字對齊程式（固定決策小時）。審查已用滿 3 輪，這次只是文字對齊程式、P2 不參與判定，另請 Codex 做一次有限確認，超出原因記錄於此。H-013 前置條件依 Codex 第 3 輪意見結案，範圍如下：prereg_v2_reviewed——接受 E-037 取代舊草案（H013_PREREG_DRAFT_V2.md）的範圍：問題 B（決策時點預測）以 E-037 執行，問題 A（事後診斷）不另做；可交易性標籤成本由舊草案的 max(C95, E95x×2) 改為進場 C95（gemini 只做多，bid 路徑不付出場點差）；交易條款沿用 gemini 實際出場規則（60 分鐘標籤長於 gemini 中位持倉）；推翻條件改用信賴區間（已在 E-037 揭露）。這不是完整實作舊草案。trade_sample——結案只代表接受預先登記的歷史回放（2026-06..12，模型樣本外但已看過）作為替代；樣本仍不足以辨識 0.05R 的差，E-037 已預先宣告檢定力不足，不顯著不得解讀為沒有差異；不代表 H-013 supported，也不准許替換正式模型或改變 gemini。：Codex 第 3 輪：E-037 approve，並明示前置條件可在寫明範圍的前提下結案；E-036 只差 P2 文字。
- **D-047** 撤回 E-037（已執行但未 finalize、無 result）與 E-038（未執行）：兩者共用的 exp_gemini_cost_gate_v1.py 為修正 manifest provenance 而改變雜湊。以 E-039（H-013）與 E-040（H-007）重新登記，分析、規格、判定規則完全不變。：O-058：E-037 的計算有效但歸檔驗證失敗。修正只動 load_replay 記錄的終端／帳戶伺服器／抓取時間／回傳列數，以及 finish() 的 manifest 欄位與 replay_m1.csv.gz 的實際 sha256；不改任何計算。E-037 結果已看過，E-039 不是盲測：預先宣告重跑的指標必須與 O-058 的失敗 run 完全相同（終端與時間欄位除外），不同時報告差異並另請審查，不得擇優。審查輪數已超過 3 輪（D-046 已記錄），本次只請 Codex 確認差異僅限 provenance。
- **D-048** H-007 設為 inconclusive（E-040、O-060），H-013 設為 inconclusive（E-039、O-058、O-059），補設 H-012 為 refuted（E-019 已判 refuted、O-049 Codex 交叉驗證，當時漏了狀態決定）。依使用者指示，不對 H-007／H-013 已看過的回放再調整門檻或時段。：H-007：便宜時段規則的平均 R 差在 CI 內跨 0 與 0.03；改善主要來自已看過期間的交易集合，不是同筆交易的成本降低，而且仍劣於不交易。H-013：波動排序能力存在（逐月 AUC 0.80–0.98），但 gemini 的進場時點全部被預測為可交易，固定門檻在本期沒有形成可檢定的分組，交易優勢未被檢驗。兩者共同的開發期描述：gemini 在 2026-06..12 回放，各成本模型下每日淨 R 都為負（bar SPREAD −0.235、tick + 0.085 −0.275、C95 −0.283），不交易較好。這是已看過期間的描述；S4 v5 已凍結的 Gemini 帳戶淨損益檢定（2026-12-21 起）才是前推證據，在那之前不另做檢定、不調整模型。
- **D-049** 核准 H-027、H-028 以 E-041、E-042 正式執行（formal）：SMC／ICT 兩條固定規則，開發期證據。：使用者 2026-12-19「新增 SMC／ICT 研究方向」：P2 市場結構研究，要求實際執行並交付結果；研究與實驗依 2026-12-18 授權自主完成。D-001 的範圍（同一組價格特徵的方向預測變體）已縮小（D-006）；這兩條是以市場結構事件為條件的新規則，從未計算過，仍只是開發期證據，並以 Bonferroni 處理兩條規則的多重比較。
- **D-050** 撤回 E-041、E-042（Codex 預先登記審查 revise 7 項），程式修正後以 E-043（H-027）、E-044（H-028）重新登記；判定規則只增加『多空兩側都 > 0』一項，較嚴格。：E-043／E-044 依 Codex 對 E-041／E-042 的審查修正（research_evidence/agent_tasks/H-027_H-028_E041_E042_codex_critic.md）：限價盤中成交當根只計停損、不計目標；開盤越過停損（含首根）以開盤出場；H-027 不再以未來 20:00 bar 是否存在篩選，提早收盤日以當日最後一根收盤出場；鏡像改為依原策略成交清單配對、買賣價正確轉換、不占用的反事實診斷；FVG 以 M15 收盤時間掛單、以實際失效時間占用；0.085 不隨點差壓力放大；supported 另需多空兩側平均都 > 0。E-041／E-042 未執行即撤回，沒有看過任何報酬。
- **D-051** 核准 H-029 以 E-045 正式執行（formal）：成本比門檻，開發期證據。：使用者 2026-12-19 第 P1 項（成本感知模型及新交易優勢探索），研究依 2026-12-18 授權自主完成。
- **D-052** 撤回 E-043、E-044、E-045（Codex 第 2 輪 revise），以 E-046（H-027）、E-047（H-028）、E-048（H-029）重新登記；判定規則不變。：依 Codex 第 2 輪（research_evidence/agent_tasks/H-027_H-028_H-029_E043_E045_codex_critic.md）修正：H-027 不再回填當日最後一根收盤，一律在 20:00 或之後第一個可取得報價的開盤出場（提早收盤日即下一交易時段，計 swap；資料在逾時前結束則中止，不回填）；H-028 逐筆保存鏡像配對 h028_mirror_pairs.csv（含事件時間 t）；H-029 補淨 R Spearman 的週區塊 CI，壓力 ×1.5／×2 一律只報告，方向曝險說明更正。E-043～E-045 未執行即撤回，沒有看過任何報酬。
- **D-053** 撤回 E-048，以 E-049 重新登記 H-029：只補上多空分列的報告輸出，判定規則與門檻不變。審查已用滿 3 輪，這次只是補上已承諾的報告欄位，另請 Codex 做一次有限確認，超出原因記錄於此。：Codex 第 3 輪：E-046、E-047 approve；E-048 只差多空分列輸出。
- **D-054** H-027、H-028 設為 refuted（E-046、E-047、O-061，範圍限這兩個固定定義與登記成本）；H-029 設為 inconclusive（E-049、O-062：門檻少虧，但未勝過不交易）。：依登記判定，經 Codex 結果審查 agree。不對這三條規則在同一份資料上再調參。H-027 的『延續方向』是事後觀察，若要研究，只能另立假設，並以從未用來計算這條規則的資料或前瞻資料檢驗。
- **D-055** 核准 H-030 以 E-050 正式執行（formal）：事後假設，以 2014-01..2018-10 的獨立資料品質條件檢驗；開發期證據。：使用者 2026-12-19：完成一項研究後自主選擇下一項。D-016 允許 2019 年前的期間在預先登記中說明理由，並當成獨立的資料品質條件使用：這段資料從未用來計算這條規則；倫敦時段（伺服器 09–20 時）遠離受影響的換日時段，但 M1 品質仍未獨立驗證。
- **D-056** 撤回 E-050（Codex revise 5 項），以 E-051 重新登記 H-030。：同 E-051 claim_scope 附註；未計算任何報酬。另記：E-046（H-027）使用的寬鬆事件定義（只要求收盤回到被刺穿邊界之內、接受不完整 5 分鐘塊），在 2019–2026 的 1,324 個事件中，收盤落在區間外與事件塊不完整的都是 0 筆，不影響 H-027 的判定（較早的不完整塊可能讓少數日子的事件提前或延後，未計數）。
- **D-057** 撤回 E-051（Codex 第 2 輪 revise 4 項），以 E-052 重新登記 H-030（第 3 輪）。更正 D-056：H-027 寬鬆定義的計數（事件收盤在區間外 0、事件塊不完整 0）只說明目前計數未證明判定受影響，不能推出『不影響判定』，因為較早的不完整塊可能改變事件時間、尚未計數。：Codex 第 2 輪：OHLC 排除使用事件後資訊、5 分鐘塊只檢查筆數、缺兩段每日筆數、缺亞洲窗口缺分鐘統計；均已修正，未計算任何報酬。
- **D-058** 撤回 E-052（Codex 第 3 輪 revise 2 項，都只影響報告），以 E-053 重新登記 H-030（第 4 輪審查）。超過 AGENTS.md 每項任務最多 3 輪審查的上限，在此記錄：第 4 輪只做限定範圍確認（兩項修正與雜湊），不再接受新的範圍外意見；若仍未通過，H-030 改列 inconclusive 並停止。：兩項都是報告欄位：亞洲窗口起始缺口少算 1 分鐘、零交易分段缺分母與 null 指標。判定規則、事件定義、成本都沒有改。未計算任何 H-030 報酬。
- **D-059** 依 D-058 預先寫下的停止條件：第 4 輪仍未通過，撤回 E-053，H-030 設為 inconclusive 並停止，未執行檢驗。：未通過的項目只影響零交易時的報告欄位（目前計數 701 筆，實際不會走到這條路徑），但 D-058 的停止條件是在看到第 4 輪結果之前寫下的，不為自己的規則開例外。H-030 從未計算任何報酬，2014–2018 資料對這條規則仍是未使用狀態；日後若重新登記，需新的假設編號，並以完整審查流程（重新計算審查輪數）處理。
- **D-060** H-016 的前瞻確認登記為 E-054（exploratory）。帳本的 confirmatory 檢查把 E-003～E-005 寫到 2099 的開放式評估窗口視為已使用，所以任何未來窗口都無法登記為 confirmatory；不為此放寬檢查。E-054 的結果將記為開發級證據。：開放式窗口代表的是意圖，不是實際讀取的資料（那些實驗在 2026-11 執行，只讀到當時）。正確的修法是把舊窗口截在實際執行日，但這會改變研究閘門，需另立任務並經獨立審查；在那之前採保守標示。窗口起點改為 2026-12-21，因為 GOLD# 價格已在 E-039 讀到 2026-12-15。
- **D-061** 撤回 E-054（機械審查 revise：data_windows.uses 應為清單），以 E-055 重新登記，內容相同。：格式錯誤，未執行，也不能執行（窗口 2027-12-21 才結束）。

## 8. 資料區間使用帳（越多次越不能當獨立驗證）

| 區間 | 使用者 |
|---|---|
| 2012-01-01 → 2026-11-12 | pre-ledger research |
| 2018-01-01 → 2024-01-01 | E-001 |
| 2024-01-01 → 2026-11-12 | E-001 |
| 2016-01-01 → 2023-01-01 | E-002 |
| 2023-01-01 → 2025-01-01 | E-002 |
| 2018-01-01 → 2023-01-01 | E-003 |
| 2023-01-01 → 2099-01-01 | E-003 |
| 2018-01-01 → 2024-01-01 | E-004 |
| 2024-01-01 → 2099-01-01 | E-004 |
| 2018-01-01 → 2023-01-01 | E-005 |
| 2023-01-01 → 2099-01-01 | E-005 |
| 2018-01-01 → 2023-01-01 | E-006 |
| 2023-01-01 → 2099-01-01 | E-006 |
| 2018-01-01 → 2024-01-01 | E-007 |
| 2024-01-01 → 2099-01-01 | E-007 |
| 2018-01-01 → 2024-01-01 | E-008 |
| 2024-01-01 → 2099-01-01 | E-008 |
| 2018-01-01 → 2024-01-01 | E-010 |
| 2024-01-01 → 2099-01-01 | E-010 |
| 2024-01-01 → 2099-01-01 | E-009 |
| 2018-01-01 → 2099-01-01 | E-011 |
| 2024-01-01 → 2099-01-01 | E-012 |
| 2014-01-01 → 2099-01-01 | E-013 |
| 2023-01-01 → 2099-01-01 | E-014 |
| 2025-01-01 → 2099-01-01 | E-015 |
| 2018-11-01 → 2023-01-01 | E-016 |
| 2018-11-01 → 2023-01-01 | E-017 |
| 2018-11-01 → 2023-01-01 | E-018 |
| 2018-11-01 → 2023-01-01 | E-019 |
| 2025-04-01 → 2026-12-12 | E-020 |
| 2025-04-01 → 2026-12-12 | E-021 |
| 2025-04-01 → 2026-12-12 | E-022 |
| 2019-01-01 → 2026-12-12 | E-023 |
| 2019-01-01 → 2026-12-12 | E-024 |
| 2025-04-01 → 2026-12-12 | E-025 |
| 2019-01-01 → 2026-12-12 | E-026 |
| 2019-01-01 → 2026-12-12 | E-027 |
| 2019-01-01 → 2026-12-12 | E-028 |
| 2021-01-01 → 2026-10-31 | E-029 |
| 2021-01-01 → 2026-10-31 | E-030 |
| 2021-01-01 → 2026-10-31 | E-031 |
| 2026-06-01 → 2026-12-12 | E-032 |
| 2025-01-01 → 2026-12-12 | E-033 |
| 2026-06-01 → 2026-12-12 | E-034 |
| 2025-01-01 → 2026-12-12 | E-035 |
| 2026-06-01 → 2026-12-12 | E-036 |
| 2025-01-01 → 2026-12-12 | E-037 |
| 2026-06-01 → 2026-12-12 | E-038 |
| 2025-01-01 → 2026-12-12 | E-039 |
| 2026-06-01 → 2026-12-12 | E-040 |
| 2019-01-01 → 2026-12-12 | E-041 |
| 2019-01-01 → 2026-12-12 | E-042 |
| 2019-01-01 → 2026-12-12 | E-043 |
| 2019-01-01 → 2026-12-12 | E-044 |
| 2019-01-01 → 2026-12-12 | E-045 |
| 2019-01-01 → 2026-12-12 | E-046 |
| 2019-01-01 → 2026-12-12 | E-047 |
| 2019-01-01 → 2026-12-12 | E-048 |
| 2019-01-01 → 2026-12-12 | E-049 |
| 2014-01-02 → 2018-11-01 | E-050 |
| 2014-01-02 → 2018-11-01 | E-051 |
| 2014-01-02 → 2018-11-01 | E-052 |
| 2014-01-02 → 2018-11-01 | E-053 |
| 2026-12-21 → 2027-12-21 | E-054 |
| 2026-12-21 → 2027-12-21 | E-055 |

## 9. 研究空間覆蓋與自動產生的候選問題

探索次數（歷史研究＋帳本中已標註的假說）。0 代表從未研究過。

| 資訊來源 | 取得狀態 | 漲跌方向 | 未來波動 | 報酬分布／尾部 | 值不值得交易 | 成本與執行 | 市況轉換 |
|---|---|---|---|---|---|---|---|
| 價格 K 線 | in_hand | 35 | 7 | 1 | 3 | 4 | 3 |
| Tick／點差動態 | in_hand (MT5 ticks, months of history) | 2 | 1 | 0 | 1 | 3 | 0 |
| 經濟事件實際值／預期值 | export_needed (ExportUsdCalendarValues) | 3 | 1 | 0 | 1 | 0 | 0 |
| 利率／總經 | in_hand (to 2024-12) | 3 | 0 | 0 | 0 | 0 | 0 |
| COT 部位 | in_hand (to 2024-12) | 2 | 0 | 0 | 0 | 0 | 0 |
| 跨市場（美元、白銀、指數） | in_hand | 2 | 0 | 0 | 0 | 0 | 0 |
| 隱含波動率（CBOE GVZ） | new_source (FRED GVZCLS, free) | 1 | 2 | 0 | 0 | 0 | 0 |
| 新聞文字 | new_source (no feed yet) | 0 | 0 | 0 | 0 | 0 | 0 |

**自動產生的候選研究問題**（尚未成為假說；要成為假說需補上機制、推翻條件，並通過審查）：

- COT 部位 是否含有預測 GOLD# **未來波動** 的資訊？（資料：in_hand (to 2024-12)）
- COT 部位 是否含有預測 GOLD# **報酬分布／尾部** 的資訊？（資料：in_hand (to 2024-12)）
- 跨市場（美元、白銀、指數） 是否含有預測 GOLD# **未來波動** 的資訊？（資料：in_hand）
- 跨市場（美元、白銀、指數） 是否含有預測 GOLD# **報酬分布／尾部** 的資訊？（資料：in_hand）
- 利率／總經 是否含有預測 GOLD# **未來波動** 的資訊？（資料：in_hand (to 2024-12)）
- 利率／總經 是否含有預測 GOLD# **報酬分布／尾部** 的資訊？（資料：in_hand (to 2024-12)）
- Tick／點差動態 是否含有預測 GOLD# **報酬分布／尾部** 的資訊？（資料：in_hand (MT5 ticks, months of history)）
- Tick／點差動態 是否含有預測 GOLD# **市況轉換** 的資訊？（資料：in_hand (MT5 ticks, months of history)）
