[codex] Starting Codex task thread.
[codex] Thread ready (01a282e7-8921-70b0-9ad6-a91df56c7471).
[codex] Turn started (01a282e7-8ad7-75e2-bf5d-bcd7ade17da2).
[codex] Assistant message captured: 我會先讀任務佇列與相關帳本，再追查績效／標籤程式、首次提交及研究引用鏈。全程唯讀，不連 MT5，也不讀取指定保護資料的內容；證據不足的項目會標為「尚未查證」。
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Content AGENT_...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Content AGENT_... (exit 0)
[codex] Assistant message captured: 我會套用 ponytail 技能，聚焦可追溯的程式與引用證據。T-011 已由 Codex 認領為唯讀盤點；本次先完成正式模型與帳本引用的核心路徑，再列出其他產生績效或標籤的程式及待查項目。
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$OutputEncoding = ...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$OutputEncoding = ... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n 'O-027|O-029...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n 'O-027|O-029... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im... (exit 0)
[codex] Assistant message captured: 已確認原訓練回測沒有 O-029 的同列再進場問題；舊重播的偏差方向也會依規則改變，不能一律判為高估。另外發現兩條需追查的路徑：M1 strategy lab 在當根 open 進場時使...
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n 'strategy_la...
[codex] Command failed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n 'strategy_la... (exit 1)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im...
[codex] Command failed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@' from pathlib im... (exit 1)
[codex] Assistant message captured: 依賴追查排除了剛才的 ATR 疑點：ATR 包含在整組 shift 的特徵中，不能列為前視缺陷。較明確的邊界問題是：strategy lab 選門檻時未要求 validation 交易在...
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n 'def |shift\...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n 'def |shift\... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD... (exit 0)
[codex] Assistant message captured: 五個合成機制檢查已通過，確認了 gap 穿越停損仍按停損價成交、跳過未結束部位後計入後續交易、validation 結果跨入 test，以及 RL 新開倉 reward 計入進場前漲跌等...
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD...
[codex] Command failed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD... (exit 1)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD... (exit 0)
[codex] Running command: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD...
[codex] Command completed: "C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command '$env:PYTHONIOENCOD... (exit 0)
[codex] Assistant message captured: 本次完成 **T-011 第一批核心盤點**，涵蓋正式模型來源、帳本引用的重播／H1 評估，以及 RL reward 路徑；**尚未完成全庫逐支稽核**。沒有改檔、連 MT5、訓練或讀取...
[codex] Turn completed.
本次完成 **T-011 第一批核心盤點**，涵蓋正式模型來源、帳本引用的重播／H1 評估，以及 RL reward 路徑；**尚未完成全庫逐支稽核**。沒有改檔、連 MT5、訓練或讀取指定保護資料，也沒有再委派。以下供 Claude 審查，尚非雙方確認結論。

關鍵判定：

- O-029 的提前釋放部位問題確實存在，但 **O-032 已證明偏差方向不固定**。
- 原正式模型回測沒有同列出場後再進場問題；O-027 的時間對齊、timeout、成本壓力問題成立。
- 新確認的機制問題包括：validation 出場可能跨入 test 後才選門檻、跳過未結束部位後計入後續交易、gap 穿越停損仍按停損價成交，以及 RL 新開倉 reward 計入進場前價格變動。
- **機制有問題，不代表每份使用它的歷史研究都已確認失效。**

**程式盤點表**

日期均為 **2026 年、台灣時間**，取自：

`git log --follow --diff-filter=A --format="%h %aI" -- <程式>`

這是目前 Git 歷史可追到的首次加入時間，**不是執行或部署日期**。例如正式模型報告記載 08-25 執行，來源程式首次入庫卻是 08-30。

表中「無」代表本次檢查範圍內未發現問題；「未」代表尚未查證。同行的 `:行號` 指該列程式；引用其他程式時另列名稱。共用機制為：

- **B**：`barrier_classifier_strategy.py`
- **S**：`strategy_lab_v1.py`
- **R**：`shadow_replay_v1.py`
- **D**：`drl_trading_v2.py`

| 程式／用途 | 首次 commit／日期 | (a) 特徵與決策時間 | (b) 進場價 | (c) 部位釋放 | (d) 同棒 TP/SL | (e) timeout | (f) HTF 收盤 | (g) 缺 bar／休市 | (h) label／reward 因果 |
|---|---|---|---|---|---|---|---|---|---|
| `barrier_classifier_strategy.py`：標籤、共用回測 | `0e6423d`／05-18 | 未：由呼叫端供應特徵 | 當列價格，通常 close；成本另扣，:306–309、496–503 | 無：進出場分屬 if／else，:496、570 | 問：HIGH/LOW 可選；未傳即 close-only；傳入則 SL 優先，:579–595 | 問：列數，:571、607 | 未：不自行建構 HTF | 問：intrabar 按門檻成交，未反映穿價 gap，:583–595 | clean-window 標籤合法使用未來，但不是 first-touch，:44–60；切分須由呼叫端 purge |
| `barrier_final_train.py`：舊正式分類器訓練 | `0e6423d`／05-18 | 繼承 D 的 shift，:57–62 | 問：close-only 評估，:90–102 | 無：繼承 B | 問：未傳 HIGH/LOW，:93–102 | 問：繼承 B 列數 | 繼承 D；實盤一致性未證明 | 問：繼承 B | 末端刪除 horizon，:60–61；所有切分邊界未全面查證 |
| `gold_recent_walk_forward.py`：正式模型特徵來源 | `8f15e4a`／08-30 | 問：全部特徵 shift；與實盤餵值不同，:144–145 | 評估用當列 close，:196–206 | 繼承 B | 繼承 B 的可選 intrabar | 繼承 B 列數 | 已 shift 再 backward merge；安全但額外延遲，:134–145 | 未檢查連續分鐘；按可用列處理，:147–150 | 事後建標籤、刪尾 horizon，:146–147；未見直接餵 label 作特徵 |
| `gold_short_rule_research.py`：long／short 共用評估入口 | `8f15e4a`／08-30 | 未：依 frame 來源 | 問：當列 close，:48–58 | 無：繼承 B | 問：未傳 HIGH/LOW，:48–58 | 問：繼承 B | 未：依 frame | 問：沒有時間戳 timeout，:48–58 | 未：本函式不處理訓練切分 |
| `gold_long_recent_walk_forward.py`：目前正式模型選模 | `8f15e4a`／08-30 | 問：繼承整組 shift，O-027／O-030 | 問：使用上述 close-only 入口，:192、216 | 無：繼承 B | 問：close-only | 問：列數 | 問：訓練／實盤邊界不一致 | 問：缺口延長持有 | train 尾端 purge 240 列，:158、162；本腳本未見用 test 選門檻 |
| `strategy_grid_search.py`：規則參數搜尋 | `0e6423d`／05-18 | 未：機率由外部提供 | 當列價格，:150–166 | 無：if／else 分開，:163–171 | 問：只看當列價格，:173–180 | 問：列數且 `>`，:172、181 | 未 | 問：沒有時間戳或 gap fill | 未：模型機率的訓練／評估身分須追呼叫端 |
| `drl_trading_v2.py`：專家標籤、RL 環境 | `0e6423d`／05-18 | 問：obs 包含當列 close 計算的浮盈，:224–240；成交也用該 close | 當列 close；平倉固定扣 spread，:251–279 | 無：沒有同一步平倉再開倉，:270–299 | 問：close-only，:316–327 | 問：列數，:302、322 | shift 後 merge，:133–138；未見使用當根未收盤 HTF | 問：以列推進，未處理真實經過時間 | **問**：TARGET reward、RL 尾端未 purge、進場前漲跌 reward，詳下文 |
| `drl_train_candidate.py`：PPO 選模及績效 | `0e6423d`／05-18 | 問：當列 close 浮盈進 obs，:86–104 | 當列 close；成本另扣，:42–45、104 | 無：:101–115 | 問：close-only，:117–125 | 問：列數，:116、121 | 繼承 D | 問：沒有經過分鐘判斷 | 問：RL 訓練區尾端未 purge；validation 績效選 checkpoint，:242–245、261–275 |
| `drl_backtest.py`：既有 PPO 評估 | `0e6423d`／05-18 | 問：當列 close 浮盈進 obs，:174–189 | 當列 close，:193–200 | 無：:193–211 | 問：close-only，:213–220 | 問：列數，:212、219 | shift 後 merge，:130–135 | 問：沒有日曆時間 timeout | 評估不讀 TARGET；載入模型是否受訓練邊界污染仍未查證，:152–157 |
| `strategy_lab_v1.py`：M1 策略、共用 first-touch | `c78f0c1`／11-11 | 特徵繼承 shift；**ATR 也已 shift，無當根 ATR 洩漏** | 當列 open；long 加該棒 SPREAD，:42–48 | 問：略過 `r=NaN` 的先前部位，:75–79；已成熟交易則下一棒才可進場 | 無：SL 優先，:57–64 | 列數，timeout 用最後持有棒 close，:50–69 | 繼承特徵建構器 | 問：gap 穿 SL 仍回傳 −1R，:62；SPREAD 可用時間亦有問題 | 問：先全段算 r，再用 validation r 選門檻，未限制出場早於 test，:95、107–115 |
| `h1_lab_v1.py`，含 frozen 程式副本：H1 C | `c78f0c1`／11-11 | 無：特徵與 ATR shift，:49–77；cross 缺口另待查 | 繼承 S open／spread | 繼承 S | 無：繼承 S SL 優先 | **48 根 H1**，不是 48 日曆小時；:40–45 | 前根 HTF 再 backward merge、最後 shift，:60–77 | 問：繼承 S gap fill；跨市場非同步另未查證 | 問：呼叫 S 的未 purge validation 選門檻，:141–143 |
| `combo_lab_v1.py`：規則組合／stacking | `c78f0c1`／11-11 | 部分查證：日線 shift，:30；其餘未 | 繼承 S | 繼承 S | 繼承 S | 列數，:76 | 繼承 H1 lab | 問：繼承 S | 問：stacked 分支呼叫 S.run_strategy，:86 |
| `lstm_h1_v1.py`：LSTM 比較 | `c78f0c1`／11-11 | 部分查證：OHLC shift，:32；完整模型擬合待查 | 繼承 S，:121 | 繼承 S | 繼承 S | 列數 | 繼承 H1 lab | 問：繼承 S | 問：validation r 選門檻、未檢查出場成熟邊界，:88–99 |
| `shadow_replay_v1.py`：目前 Gemini 重播 | `c78f0c1`／11-11 | 無：依收盤時間截斷，:42–59、115 | 下一列 open＋該棒 spread＋額外成本，:157–161 | **問：預設仍為舊語義**；嚴格旗標才占用 TP/SL 出場棒，:136、150、173 | 無：SL／Unknown 優先，:72–76 | 分鐘；第一根達 deadline 的 open，:68–71 | 依 close time 限制，:47–56；月線邊界未完整查證 | SL gap 採不利 open，:74；但缺 bar 時決策時間與下一列成交時間未對齊，:149、157 | 問：舊模式用棒內結果提前釋放；嚴格模式排除此機制 |
| `replay_gemini_v1_config.py`：v1 重播 | `43c85ff`／12-16 | 使用 ClosedBars，:45–59 | 下一列 open＋spread，:73–81 | **問：預設 False**，:41、66、86 | 繼承 R | 繼承 R；timeout 開盤釋放 | 繼承 R | 問：同 R 的缺 bar／spread 時點限制 | 問：舊旗標路徑；嚴格重跑數字見 O-032 |
| `gemini_random_baseline_v1.py`：T-005 隨機基準 | `afdcb6d`／12-17 | 繼承 R | 繼承 R，:39–43 | 無：TP/SL 出場棒占用、timeout 例外，:54–61 | 繼承 R | 繼承 R 分鐘 | 繼承 R | 繼承 R 限制 | 無：預算出場結果，但部位釋放受時間阻擋；拒絕未成熟結果，:44–45、54–61 |
| `h1_forward_check_v1.py`：H1 C 前推模擬 | `c78f0c1`／11-11 | 載入 frozen 程式、刪未收盤 H1，:61–89 | 繼承 S | 問：`open_position` 有偵測，但 headline model 仍先取 trade() 全部結果，:102–117 | 繼承 S | 48 根 H1 | 繼承 frozen H1 lab | 問：繼承 S | 問：未成熟首筆後的交易可能仍留在 model 統計，:102、114–117 |
| `h1_forward_random_baseline_v1.py`：T-001 | `9a76500`／12-17 | 繼承 frozen H1 lab | 繼承 S | 無：主要 entry set 要求完整持有窗，:59–63 | 繼承 S | 固定根數，:60 | 繼承 frozen H1 lab | 問：仍繼承 S gap／spread 模型 | 無：主要集合先確認 r 全有限，:61–63；不代表 tick 執行已驗證 |
| `research_eval_v1.py`：E-001 等共用評估 | `e455ca2`／11-11 | 未：訊號由呼叫端提供 | 繼承 S，:22–25 | 問：繼承 S；隨機對照另見下文 | 繼承 S | 列數；swap 按 after 計，:25 | 未 | 問：繼承 S | 月均報酬是**事後描述**，:53–58；不能當事前可交易資訊；隨機組未套部位限制，:60–63 |
| `gold_gemini_core_gate_v1.py`：正式 OOF gate | `e672079`／09-02 | train maturity 有明確檢查，:346–347；完整特徵身分待查 | 完整價格語義未查證 | 無：必須晚於 exit_time，:523–525 | 完整標籤路徑未查證 | 未 | 未 | 未 | 未見此 execute 提前用未結束交易調整下一筆；完整 gate 尚未完成稽核 |
| `gold_gemini_execution_semantics_v1.py`：S0–S5 對照 | `b108615`／09-03 | 完整 cohort 時間映射未查證 | S5 open 模式；完整 open_trade 待查 | 無：S5 timeout 先處理，TP/SL 在進場檢查後處理，:765–819 | 無：S5 SL 優先，:814–819 | S5 分鐘；舊模式列數，:766–768、842、862 | 未 | 問：S5 穿 SL gap 仍按門檻，:818 | S5 沒有 R 舊模式的同棒提前再進場；其餘待查 |
| `gold_gemini_execution_aligned_label_v1.py`：C1 標籤 | `b9b3dc9`／09-03 | 完整特徵 cutoff 待查 | open 錨定，spread 另扣，:338、375、403–407 | 執行委派 S5，:776 起 | 無：SL 優先，:381–397 | 分鐘，:368–375 | 未 | 問：SL 固定 −sl，未按穿價 open，:388 | 無：訓練同時要求 legacy／C1 maturity 早於 score，:570–583；未來 label 本身合法 |
| `gold_s4_v4_label_definitions.py`：S4 v4 label／分割 | `e7e3cac`／10-04 | 無：檢查 feature cutoff ≤ train time，:44–53 | 不產生成交價；上游未查證 | 不適用；上游未查證 | 上游未查證 | 上游未查證 | 上游未查證 | 上游未查證 | 無：label-only；fit/calibration maturity 有限制，:13–29、44–65；不能因此替上游背書 |

`frozen/h1_C_long_v1` 的兩支程式與目前根目錄副本，本次確認 **bytes 相同**。另確認 S5、C1 及 E-001 的 `training_script.py` 與所查根目錄來源相同；其他歷史快照尚未逐支比對。

**需要 Claude 優先覆核的具體發現**

1. **validation 交易出場跨入 test，卻用來選門檻。**  
   [strategy_lab_v1.py:95](D:/XM/數據/strategy_lab_v1.py:95) 先對整段建立 r，之後只按進場時間切 validation，沒有要求 `exit_time < test_start`。H1 C、combo stacked、LSTM 有相同路徑。這會破壞 test 邊界的獨立性；是否實際改變某次選中門檻，尚未查證。

2. **未結束的先前交易被跳過，後續已結束交易仍可入帳。**  
   [strategy_lab_v1.py:76](D:/XM/數據/strategy_lab_v1.py:76) 先用 `isfinite(r)` 篩交易，相當於事先知道哪些交易會在資料尾端結束。  
   `h1_forward_check_v1.py` 已補診斷欄位，但尚未從 headline 統計排除這些後續交易。T-001 的主要 entry set 有完整持有窗，因此不能直接套用這項指控。

3. **gap 穿越 SL 的成交價過於有利。**  
   [strategy_lab_v1.py:62](D:/XM/數據/strategy_lab_v1.py:62) 固定回傳 −1R；合成例子 entry=100、SL=98、下一棒 open=90，仍算 −1R，按 open 成交則是 −5R。S5／C1 也有固定 SL 門檻的近似。  
   E-012 的 immutable snapshot 已明文承認這個限制，**不是本次新增發現**。

4. **RL reward 有兩項不同問題。**  
   [drl_trading_v2.py:268](D:/XM/數據/drl_trading_v2.py:268) 用未來 TARGET 塑造 reward，**作為訓練目標本身不等於推論洩漏**。真正的邊界問題是 RL 訓練切片尾端未按 `LABEL_LOOKAHEAD=90` purge，可能讀入 validation／test 的結果。  
   另外 :301–313 在剛進場後便計入 `curr_price-prev_price`，獎勵了進場前已發生的漲跌。合成檢查在相同 entry=110 下，只改前一列價格，reward 就增加 10。

5. **bar SPREAD 不是開盤當下已知點差。**  
   [RESEARCH_MEMORY.md:35](D:/XM/數據/RESEARCH_MEMORY.md:35) 的 O-020 已記錄該欄位近似分鐘內最小點差。R／S 等在該棒 open 用它成交，甚至用於進場成本 gate，存在時間可用性問題。O-028 加入額外成本降低成本低估，**並未證明重建了開盤 tick spread 或拒單集合**。

6. **`research_eval_v1` 的月配對隨機對照不是同一套執行器。**  
   模型用 `trade()` 一次一單；[research_eval_v1.py:63](D:/XM/數據/research_eval_v1.py:63) 的 random draws 直接抽 r，沒有重跑部位占用。這限制「優於可執行隨機策略」的解讀；不使事後月均漂移分解自動失效。

**受影響研究清單**

「已確認失效」限定於列出的證據主張，不表示整份研究、模型檔或所有數字都無效。

| 研究／結論 | 分類 | 理由及證據 |
|---|---|---|
| 舊目前規則重播：237 筆、+0.039R 作為可執行策略績效 | **已確認失效** | 使用提前釋放語義；O-029 已記錄具體交易反例與嚴格重跑。見 `RESEARCH_MEMORY.md:53`。不能保留舊數字作執行對齊證據。 |
| 舊 v1 重播：after_v1 309 筆、+0.007R | **已確認失效** | 舊語義不符合所宣稱的部位時間；O-032 已以嚴格重跑替代。嚴格結果反而較高，故不能稱舊結果為上界。見 `RESEARCH_MEMORY.md:59`。 |
| 「舊語義必然高估」 | **已確認失效** | O-032 的反例已推翻；偏差方向依規則及後續路徑而定。 |
| 正式模型原始 288 組選模、15 筆 test、成本壓力驗收 | **可能受影響** | 使用整組 shift、close-only、列數 timeout；成本參數從 5 改 10，實際只多 5 點。O-027 已確認機制，尚無逐筆重建證明選中參數或結論翻轉。 |
| 把原報告稱為「相對基準再加 10 點」的成本證據 | **已確認失效** | 字面成本增量不符：基準 35 點、測試 40 點。`gold_long_recent_walk_forward.py:218`、`barrier_final_train.py:41`。 |
| H1 C 開發期門檻選擇及 +0.161R 摘要 | **可能受影響** | validation 結果可能跨入 2024 test；另受 gap fill、bar spread 限制。`h1_lab_v1.py:143` → S.run_strategy；`STRATEGY_RESEARCH_2026_11.md:91`。 |
| M1 S1–S4、combo stacked、LSTM 的門檻與模型比較 | **可能受影響** | 共用未限制 validation 出場成熟時間的選門檻路徑。尚未確認最後持有窗是否真的改變排名。 |
| H1 C 前推 O-023／O-024 的 headline 績效 | **可能受影響** | `h1_forward_check` 仍可能把未結束部位之後的交易計入 headline；實際 `trades_after_open_position` 是否非零，尚未查證。 |
| T-001／O-025 的 43 筆、p=0.0675 | **確認不受影響：限 O-029 與未成熟部位跳過機制** | 使用一次一單的 S.trade，主要進場集合有完整 48 根後續窗且確認 r 有限，`h1_forward_random_baseline_v1.py:59–63`。gap／spread 模型仍未驗證，不能擴張成全面無問題。 |
| E-001 原「H1_C 在 2018–2023 有 OOS 時機能力」 | **已確認失效** | 評估期與擬合／門檻期重疊；O-009 已更正。原報告 :11 的 +0.4415R 不是該模型 OOS。 |
| E-001 更正後 2024+ 時機比較 | **可能受影響** | 使用 S 的 gap／spread 模型，以及未套部位占用的月配對隨機組；不因此撤銷「證據不足」的限縮結論。`training_runs/20261111T111328Z_research_e001_exp_edge_decomposition_v1/report.md:12`。 |
| E-012／O-017／D-014 部位大小研究 | **可能受影響** | `exp_vol_sizing_v1.py:67–74` 使用 S；gap fill 限制原快照已揭露。不能假設「各 arm 同樣受影響」便保證 Sharpe 差值不變；也沒有證據推翻 underpowered。 |
| PPO／commander／candidate 的既有績效及 checkpoint 選擇 | **尚未查證** | 已確認目前原始碼有 RL 邊界與 reward 缺陷，但尚未把各模型、執行版本、歷史輸出逐一綁定。不能僅因檔案存在便宣告所有 RL 結果失效。 |
| O-028／O-030／O-031 | **確認不受影響：限 O-029 舊釋放機制** | 使用嚴格執行器；FastExecutor :54–61 有占用阻擋。仍受 bar spread、缺口、tick 執行近似限制，未獲全面背書。 |
| O-032 嚴格 v1 結果 | **確認不受影響：限舊釋放機制** | 已修正並保留 timeout 例外；本次未重算原數字。成本與執行集合差異仍是原結論限制。 |
| 09-02 core gate、09-03 robustness／S0–S5／C1 | **尚未查證整體結論** | 已證明部分部位釋放及 maturity 機制安全；S5／C1 仍有 gap fill 近似。不能因使用 legacy 對照就把診斷結論判無效。報告也已明載 development／research_only。 |
| 09-14 ranking、episode expansion、09-15 secondary、09-19 S4 confirmation | **尚未查證** | 找到正式登錄與報告，但尚未完成所有事件選擇、執行 helper、immutable dependency 的逐支追溯。 |
| S4 v2／v3／v4、trade economics | **尚未查證本次因果影響** | v2 報告已記錄 event-chain validator FAIL；v3／v4／economics 是負期望／未改善。不能據此再推論全部受 O-029 影響。 |
| E-005／E-006／E-007／E-008／E-010／E-013 | **確認不受影響：限 S.first_touch 傳播指控** | 雖匯入 `research_eval_v1`，所查呼叫用的是 `daily_stats`／統計函式；**匯入模組不等於使用有問題的交易引擎**。各自完整因果性仍待查。 |
| E-014／E-015 成本研究 | **確認不受影響：限 O-029 機制** | 是點差／成本覆蓋研究，未沿用 R 的部位釋放；不代表所有成本預測邊界已稽核。 |
| 12-02 Gemini 2,080 組參數搜尋 | **尚未查證整體結果** | `gemini_param_sweep_v1.py:147–154` 已要求出場棒之後才結算，不能套用 O-029；但來源 OOF、episode 差異、成本及歷史版本尚未完成追溯。來源與 run 目前未被 Git 追蹤。 |

**剩餘待查清單**

本次以檔案與 AST 盤點掃過 **437 支 Python 原始碼**，排除環境目錄、`training_runs` 快照及 `presentation` 複本；這不是 437 支都完成稽核。優先待查：

| 範圍 | 已定位入口／待查重點 |
|---|---|
| barrier 舊研究與各類 sweep | `barrier_research_suite.py:190,257,308`、`barrier_*_sweep.py`、meta overlay／regime／risk 系列；逐支確認是否傳 HIGH/LOW、是否 purge、是否用真 OOF |
| long／short 最佳化 | `gold_long_model_optimization.py:52,134`、`gold_long_rule_optimization.py:250`、ensemble／full-history／short-recent／iterative threshold |
| Generation 8–21 | 已定位 Gen11 `:82,133`、Gen13 `:93,137,433`、Gen19 `:571`；需追完整 label→event→ranking→execution→validator |
| 正式 S4 證據鏈 | ranking、anchored episode、secondary、confirmation、improvement v1–v4、economics 及各 support/helper 的執行快照 |
| 其他策略 lab | `rules_lab_v1.py:125`、`ratio_lab_v1.py:30`、`trend_daily_v1.py:65`、`cross_asset_combo_v1.py:92`；包含跨市場非同步、休市填值與歷史成本使用 |
| 其他 label／reward | `trade_quality_filter.py:69`、expected-R／event-rank、`codex.py:267`、information-study、H-013 工具 |
| 貴金屬研究 | `precious_metals_axis_research/` 下共用模型、cost-aware、walk-forward、stress、alternate-target 等全部績效入口 |
| 舊檔與歷史複本 | `_archive_20260514/legacy_scripts/return_regressor_strategy.py`、`presentation/_rl_audit/reference/`、`git_blobs/`；區分原始程式、拷貝與當年實際執行版本 |
| 首次 commit 補齊 | 上述尚未完成項目須逐路徑補 `--follow --diff-filter=A`；不能以同家族日期代替每支證據 |

實際驗證：以 AST 抽取指定函式／類別，執行 **5 個合成機制檢查，全部通過**；沒有匯入專案交易模組、擬合模型或執行歷史策略評估。

本批尚未量化各缺陷對歷史交易與候選排名的影響，也未經 Claude 獨立審查；因此保留上述「可能受影響／尚未查證」，不將舊研究一概判為無效。
