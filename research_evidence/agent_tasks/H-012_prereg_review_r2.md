本輪仍需修正 **5 項**。機械審查通過，但合成資料核對找到它未涵蓋的錯誤；尚不可正式執行。

本次唯讀，未執行 `run`、未讀取兩個禁區、未執行指定禁止的 availability audit，也未修改檔案。

1. **前輪 6 項修正狀態**

   | 前輪問題 | 本輪核對 |
   |---|---|
   | 判定先四捨五入 | **已修正**。bootstrap 保留完整精度，判定直接使用；顯示才取四位。[exp_h012_v1.py:88](/D:/XM/數據/exp_h012_v1.py:88)、[exp_h012_v1.py:177](/D:/XM/數據/exp_h012_v1.py:177)、[exp_h012_v1.py:220](/D:/XM/數據/exp_h012_v1.py:220) |
   | bootstrap 使用進場日 | **已修正**。`DAY` 改為事件 `TIME_DT` 的伺服器日期。[exp_h012_v1.py:70](/D:/XM/數據/exp_h012_v1.py:70) |
   | 有效樣本、合法 outcome、空群組 | **部分修正**。+60 已同時檢查出場與應付點差；樣本不足使用合法 `inconclusive`。但跨尺度樣本與空樣本 S3 仍有錯，見必要修正①。[exp_h012_v1.py:139](/D:/XM/數據/exp_h012_v1.py:139) |
   | S3 無根仍回報邊界值 | **非空樣本已修正**，新增兩種無根狀態；空樣本仍誤報根。[exp_h012_v1.py:101](/D:/XM/數據/exp_h012_v1.py:101) |
   | manifest 範圍、列數、時區 | **部分修正**。已拆 loaded／warmup／evaluation／tail，`test_rows` 改為評估期列數；但 `_utc` 仍填伺服器時間，登記範圍也未涵蓋實際暖機讀取，見④。[exp_h012_v1.py:231](/D:/XM/數據/exp_h012_v1.py:231) |
   | 正式登記物件與審查 | **部分完成**。E-016 與 mechanical approve 已存在；獨立 approve、範圍修訂與 formal 決策尚未齊備。[ledger.jsonl:143](/D:/XM/數據/research_memory/ledger.jsonl:143)、[ledger.jsonl:144](/D:/XM/數據/research_memory/ledger.jsonl:144) |

2. **swap：公式符合凍結假設，但不能視為實際帳戶收費證據**

   - 換算正確：`−74.84 × 0.01 ÷ 4449.02 × 10000 = −1.682168 bp`；做空為 `+0.399863 bp`。在參考價下，每晚分別為 **−0.7484、+0.1779 美元／盎司**。來源數字相符。[T-026 result.json:6](/D:/XM/數據/forward_reports/20261217_t026_daily_trend_state/result.json:6)、[exp_h012_v1.py:29](/D:/XM/數據/exp_h012_v1.py:29)
   - 日期差計跨越伺服器 00:00；跨入週四再加兩晚，合計三晚。有效持有最長四小時，因此只需處理一次換日。做多負 carry、做空正 carry；保守情境做多乘二、做空歸零，未見重複加扣。[exp_h012_v1.py:67](/D:/XM/數據/exp_h012_v1.py:67)、[exp_h012_v1.py:74](/D:/XM/數據/exp_h012_v1.py:74)、[exp_h012_v1.py:149](/D:/XM/數據/exp_h012_v1.py:149)
   - S3 固定 swap、只縮放點差合理，但它是**點差倍數翻轉點**；`m=0` 仍含 0.085 與 swap，不能稱為全部零成本。[exp_h012_v1.py:103](/D:/XM/數據/exp_h012_v1.py:103)
   - 反面證據：既有 O-016 記錄該 demo 帳戶 `swap_mode=DISABLED`，9 筆跨日部位 swap 均為零。這是舊紀錄，不能推定目前設定，但必須揭露：本次基準是「假設報價 swap 生效」的估計情境；S4 才是不收 swap 的對照。[ledger.jsonl:83](/D:/XM/數據/research_memory/ledger.jsonl:83)

3. **path_metrics 與 drift_control**

   `drift_control` 的符號正確：`DIR × (價格變動 − drift)`，與事件相同採精確 t+1 進場、搜尋出場及 180 分鐘延遲上限。它使用整個開發期估計漂移，僅作事後描述控制，不是當時可用的預測；目前未參與 outcome，未見因此造成判定前視。[exp_h012_v1.py:173](/D:/XM/數據/exp_h012_v1.py:173)、[exp_h012_v1.py:194](/D:/XM/數據/exp_h012_v1.py:194)

   60 分鐘去重配合「第一個可用出場 bar」可避免持有重疊；但路徑指標的記帳日期與日曆處理有錯，見②。MaxDD 目前也僅是逐事件已結算結果的回撤，不含持有期間浮虧。

4. **E-016 物件與結果洩漏**

   - 三個 `code_files` SHA-256 **全部符合目前檔案**；`SPEC_DEFAULT` 各欄位與帳本 **零差異**。
   - `decision_rule` 的四段順序與程式一致，目前同族群 trials 數為 **1**。五種情境的 `cost_dependent` 與程式一致；這項變更已在結果出現前凍結。[ledger.jsonl:143](/D:/XM/數據/research_memory/ledger.jsonl:143)、[exp_h012_v1.py:177](/D:/XM/數據/exp_h012_v1.py:177)
   - `claim_scope` 正確限定估計成本、開發證據及事件研究；但 `data_windows`／`boundary_exception` 仍不完整，見④。
   - T-024 程式的開發期分支只計事件、點差、可用性與成本移轉診斷，沒有事件後價差或損益公式。[h012_cost_calibration_v1.py:299](/D:/XM/數據/h012_cost_calibration_v1.py:299)
   - 核對兩份 T-024 JSON，未見回補、淨值或損益輸出；新版記錄 **692 個低流動事件、591 個可搜尋 +60 出場事件**。因此 `feasibility_probe` 對 **T-024 的具體描述成立**；「任何人都沒算過」則超出這些檔案能證明的範圍。2018–2022 已受其他研究檢視的限制仍須保留。

5. **必要修正，共 5 項**

   ① **閉合樣本與空樣本處理。**  
   +60 有效樣本並不保證 +15／+30 成本有效，`boot_ci().dropna()` 仍會各自刪列。合成核對：`effective_events=1`，各尺度 n 為 **0／1／1**，違反草稿「所有尺度同一組有效樣本」。空樣本另產生 **52 次 `Mean of empty slice`**，S3 誤報 `root≈4.44e−15`。應明定跨尺度缺值規則，空樣本回報不可估計。[exp_h012_v1.py:89](/D:/XM/數據/exp_h012_v1.py:89)、[exp_h012_v1.py:104](/D:/XM/數據/exp_h012_v1.py:104)、[H012_PREREG_DRAFT_V1.md:70](/D:/XM/數據/H012_PREREG_DRAFT_V1.md:70)

   ② **修正路徑日曆與記帳時間。**  
   `bdate_range` 會丟掉週六伺服器分鐘的損益；合成輸入週五 `+10`、週六 `−100`、週一 `+20`，總額 **−70**，Sharpe 卻為 **+33.6749**。此外，目前把整筆未來損益記在進場日，跨日交易歸日錯誤；期間也只涵蓋首末事件，未涵蓋完整評估窗。應保留實際出場時間、預先固定交易日歸屬與完整日曆，明確標示已實現回撤。[exp_h012_v1.py:121](/D:/XM/數據/exp_h012_v1.py:121)、[exp_h012_v1.py:171](/D:/XM/數據/exp_h012_v1.py:171)

   ③ **補真正相對基準 ×2 的點差壓力，或明訂核准例外。**  
   機械檢查只看絕對倍數 `max≥2`；`3.88≥2` 不代表基準成本乘二。保守／基準的進場、+15、+30、+60 比值只有 **1.338／1.294／1.626／1.883**；S2 是 1.5。這尚未滿足 critic 宣稱的「assumed spread ≥2x」。[research_critic_v1.py:50](/D:/XM/數據/research_critic_v1.py:50)、[exp_h012_v1.py:149](/D:/XM/數據/exp_h012_v1.py:149)、[ledger.jsonl:143](/D:/XM/數據/research_memory/ledger.jsonl:143)

   ④ **使資料範圍與保存宣告符合實際行為。**  
   loader 讀入整份 CSV，再只裁上界；事件判定與去重因此從 2014 年開始，並非登記的 `2018-10-31`。應限制實際暖機範圍，或完整登記並說明例外；近期成本校準來源也應列入來源窗。`*_utc` 應填真正 UTC，另保留 server-time 欄位；原始快照目前只有本機路徑，尚無符合政策的耐久保存位置。[exp_h012_v1.py:33](/D:/XM/數據/exp_h012_v1.py:33)、[exp_h012_v1.py:233](/D:/XM/數據/exp_h012_v1.py:233)、[exp_h012_v1.py:246](/D:/XM/數據/exp_h012_v1.py:246)、[ledger.jsonl:143](/D:/XM/數據/research_memory/ledger.jsonl:143)

   ⑤ **補齊正式決策與執行前紀錄。**  
   實測 `readiness(H-012)` 回傳 **`ready=true, approval=unrecorded`**，因為程式容許缺授權沿用 legacy flow。仍須取得並記錄 `set_approval: {"H-012":"formal"}`，明確涵蓋起點與估計成本範圍；修正後重新凍結雜湊、取得 mechanical 與獨立 approve。草稿仍稱「沒有寫進帳本」，亦應更正。[research_planner_v1.py:213](/D:/XM/數據/research_planner_v1.py:213)、[H012_PREREG_DRAFT_V1.md:3](/D:/XM/數據/H012_PREREG_DRAFT_V1.md:3)  
   目前 review gate 為 **`no approving independent critic review`**，Git 為 **ahead 52**；執行前還需使用者授權 push 並確認遠端包含執行 commit。修改已登記程式時，依 runner 規則須另作新登記，保留 E-016 歷史。[research_run_v1.py:144](/D:/XM/數據/research_run_v1.py:144)

指定驗證：`exp_h012_v1.py selftest` → **selftest OK**；`research_critic_v1.py E-016` → **approve**；`research_memory_v1.py verify` → **OK**。上述反例均僅使用合成資料。

E-016 結論：revise（5 項）

