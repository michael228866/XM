**主要影響在實盤時間分組與風控狀態；指定的 replay 研究數字大多不受影響。** C 類表示需要重算才能維持原解讀，不代表已證明結論反轉。

下表簡稱：

- `V3`＝`forward_reports/20261029_forward_edge_diagnosis_v3`
- `V4`＝`forward_reports/20261029_forward_data_quality_v4`
- `ledger`＝`research_memory/ledger.jsonl`

| 項目 | 證據（檔案:行號） | 分類 | 理由 |
|---|---|:---:|---|
| T-009／O-032：v1 嚴格重播績效 | `ledger:130`；`replay_gemini_v1_config.py:53–83` | A | 進出場、持倉占用均使用 bar 的伺服器時鐘；成交紀錄的 UTC 錯標不改變這組模擬交易。 |
| T-009 逐筆配對、O-002 的 16 筆配對 | `shadow_replay_v1.py:184–196,210–220`；`ledger:3` | A | 實際損益先按 **position_id** 連到 signal，再按共同的 **bar_time** 配 replay；沒有拿 deal UTC 時間做鄰近配對，因此不會因這個偏移而錯配。 |
| T-010／O-031：214 筆成本拆解 | `ledger:129`；`AGENT_TASKS.md:458–484` | A | 使用既有 replay 的 R、點差與 SL 距離；交易日群集也是 replay 的伺服器日。成本加回結果不受 deal 錯標影響。 |
| T-031、T-032／O-048：波動分組 | `AGENT_TASKS.md:1620–1669`；`ledger:155` | A | 樣本來自 T-010／T-009，按 SL 距離分組，期間按 bar_time 切分。原「描述性／無法判定」結論保留。 |
| T-033／O-045：風控消融數值 | `sizing_risk_ablation_v1.py:58–149,229–233`；`gemini_sizing_weight_v1.py:28–35`；`ledger:148` | A | barrier 模擬及 Gemini replay 都在各自一致的 bar 時鐘內計算；既定伺服器日的 Sharpe、部位比較不因成交錯標而改變。 |
| T-034／O-046：RG 前提檢定 | `guard_premise_xsys_v1.py:20–34,57–65`；`ledger:153` | A | 用模擬的 entry／exit 判斷哪些交易已結束，再取近 30 筆；沒有讀取延遲同步的實盤成交。「無法判定」仍成立。 |
| T-038：流動性與毛 R | `liq_gross_edge_v1.py:65–80`；`AGENT_TASKS.md:2041–2068` | A | 使用 replay 的 spread、SL、R、bar 小時與週群集；時鐘內部一致。既有成本加回耦合限制仍存在。 |
| T-035／T-036、T-017 的既定模擬結果 | `ledger:138,154`；`AGENT_TASKS.md:1930–1949` | A | 使用 replay 權重、R 與模擬手數，不依賴 deal 的真實 UTC。不能因此擴張成正式風控已被驗證。 |
| O-026／T-006 的停機配對 | `research_evidence/agent_tasks/T-006_codex_round1.md:44–47,88–93,139–141` | A | 已用正常 signal 列推得 UTC+2／+3，再對齊 runtime event_time；已處理兩種時鐘，並非直接混比。 |
| V3：UTC 時段績效 | `V3/source/forward_edge_diagnosis_v3.py:412–415`；`V3/report.md:363–365` | **C** | 直接以假 UTC 的進場小時分桶。離線核對 89 筆中 **36 筆改變 8 小時分桶**；須重算 sessions、session_months 及時段優劣解讀。 |
| V3／V2：每日、月份與每日頻率分布 | `V3/source/forward_test_report_v2.py:287–309,395–400`；`V3/source/forward_edge_diagnosis_v3.py:413,448–449` | **C** | 89 筆中 **19 筆出場換日、3 筆換月**。須重算 daily、monthly、最差日、零成交日與每日筆數分布；全窗平均 trades/day 不因此必然改變。 |
| V3：UTC cohort 的週 bootstrap 與全窗財務彙總 | `V3/source/forward_edge_diagnosis_v3.py:112–159`；`V3/report.md:278–282` | B | 本次核對沒有出場跨 ISO 週，也沒有跨原觀測窗邊界；同一批交易的週群集、損益、PF、勝率可保留，UTC 標籤須更正。 |
| V3：持倉時間、分數帶、成本加扣診斷 | `V3/source/forward_test_report_v2.py:193–216,314–324`；`V3/report.md:380–395` | B | 分數連結靠明確 ID；既有交易無跨 DST 的持倉，進出場共同偏移會相消。財務描述保留，但不能沿用「UTC 已確認」的時間解讀。 |
| V4：「UTC 時間驗收 89/126 通過」 | `V4/source/forward_data_quality_v4.py:154,164,194`；`V4/report.md:35` | **C** | 驗收只因 time_basis 是 UTC 就通過，未驗證來源時鐘。須重新驗收 UTC 真實性，以及 manifest／signal／fill 的先後順序；89 筆原通過不能直接保留。 |
| V4：整體 NOT_READY、帳務差額 0 | `V4/report.md:3,16–26,33–42` | B | 帳戶、版本、初始風險與 broker match 原本就未通過；時鐘修正不會使其 READY。ID 對帳的金額差額也不因改時間而改變。 |
| incumbent robustness 封存報告 | `gold_gemini_incumbent_robustness_v1.py:754–780`；`training_runs/20260903T005405Z_gemini_incumbent_robustness_v1/report.md:42` | B | 程式確實把 deal_dt 與真實 UTC 的模型產生時間混比；但核對封存成交的 3 筆平倉，修正後都仍在邊界之後，成員與績效不變。此函式後續重用仍須修正。 |
| E-014／O-020：Q1、Q2 與 bar SPREAD 語義 | `exp_spread_cost_v1.py:25–26,362–374,397–403,335–349`；`ledger:108–109` | B | 核心分析使用明定的伺服器小時及 bar／tick，並排除當日不完整 bar；成交尾端漏單不參與 Q1、Q2 判定。Q1 已為 not_reliable，所以整體未就緒也不變。 |
| E-014／O-020：成交滑價與報價分布 | `exp_spread_cost_v1.py:356,374–388`；`ledger:109` | **C** | `end=now_utc` 造成查詢尾端不足。須補查原截止時刻前漏掉的成交，再重算 1,162 筆、滑價均值／比例與 spread 分位數；目前不能證明只漏少數或不改結論。 |
| E-015／O-021：C95、E95x 主判定 | `exp_cost_bound_v1.py:297–317`；`ledger:117–118` | B | bound 選擇直接取決於 bar／tick 覆蓋率與 factor stability；成交診斷是另外輸出，漏單不會直接改變原 supported 判定。 |
| E-015／O-021：成交診斷與成交分鐘覆蓋率 | `exp_cost_bound_v1.py:285–293,347–374` | **C** | 須補查尾端成交，重算 round trips、滑價與 demo_deal_minutes。deal／tick 同時鐘避免了逐筆時差錯配，但不能補救查詢缺樣本。 |
| 實盤每日損益／每日虧損鎖的有效性 | `gemini.py:871–898,1256–1276`；`AGENT_TASKS.md:70,1835` | **C** | 日窗使用本機 naive datetime，且終點落後伺服器鐘面。須按明定日界重建完整成交與逐次 guard 決策；每日入場上限目前為 None，因此該上限沒有實際阻擋效果。 |
| 實盤冷卻及虧損後風險上限 | `gemini.py:431–434,508,574–587` | **C** | 損失延後同步，再與錯標 exit_time 比較。須重建成交何時首次可見、冷卻何時生效及被擋訊號；不能直接把 replay 的 15 分鐘冷卻視為實盤等價。 |
| T-033／T-034 對正式 RG 的等價解讀 | `AGENT_TASKS.md:1835`；`gemini.py:431–434,558,590–595`；`guard_premise_xsys_v1.py:28–34` | **C** | 門檻相同，但正式 RG 只看延遲入帳的近 30 筆；診斷用當時已結束的模擬交易。須重算每個決策點可見的成交集合、PF、降倉與後續路徑。 |
| 實盤 timeout 與 replay 的持倉等價性 | `gemini.py:995–996`；`shadow_replay_v1.py:137–169` | **C** | 真實 epoch 減去伺服器 position.time，持有秒數少 2–3 小時。須重建未先碰 TP／SL 的持倉實際到期時間，再檢查交易占用、出場及後續訊號。 |
| O-037／S4 的 UTC 日界與時段解讀 | `ledger:135`；`LOOKAHEAD_AUDIT_TRACKER.md:41,70`；`gold_gemini_execution_semantics_v1.py:418,721–725` | **C** | 此處不是單純內部一致的 bar 模擬：把伺服器時間當 actual UTC，再轉台灣日界。需重算日損閘門、UTC 時段及相關候選比較；本次未讀受保護資料。 |
| 其餘不依賴成交時間的 bar 研究、程式缺陷與治理紀錄 | `ledger:24,48–52,61–100,125,131–142,157,161` | A | 就本次「deal 錯標／成交查詢漏尾端」而言，沒有直接傳導到其原有計算或治理事實；這不等於另行認證外部資料對齊、歷史時區或研究方法皆正確。 |

本次僅讀檔與做封存時間歸屬核對，未連線 MT5、未重跑策略、未修改紀錄。E-014／E-015 的 manifest 均記載未保留原始快照，因此目前無法從封存資料確認究竟漏了幾筆成交。

結論：依表列結論單位，**C 類共 10 項**；優先重算實盤日界／時段、風控可見成交與 timeout，再補核成交成本診斷。
