# XM 強化學習完整研究歷程與證據

> Git 保存版：本文件由 `D:\XM\presentation` 的完整報告複製而來，只調整來源連結。Git 已追蹤的來源連至儲存庫；小型未追蹤程式、Excel 與曲線另附於 `_rl_audit/reference/`。依專案政策留在本機的行情、模型與 runtime 資料保留原始路徑文字，其 SHA／統計／metadata 見內文及考古 JSON；本次沒有將它們匯入 Git，也不將本機路徑稱為遠端備份。


調查日期：2026-12-03（Asia/Taipei）。調查根目錄：`D:\XM`；唯一發現的研究 Git 儲存庫：`D:\XM\數據`。本文件作為公司內部技術分享的考據底稿，保留失敗、反覆修改及尚無答案的部分。

**最重要的新發現：本機封存資料顯示，PPO 的研究與訓練至少已在 2026-05-12 發生；5 月 18 日只是首次納入現存 Git 歷史。** 找到 13 個 PPO ZIP 副本，內容去重後為 9 組權重／檢查點，對應 8 組不同的 `start_time` 訓練工作階段，其中含一次續訓。可重建的新增環境步數合計為 **7,528,448**。這是保存物的可辨識數量，**不是一生總實驗次數**。

本次也找回 8 份 PPO 資金曲線圖片、4 種不同圖片內容。其中特定退化備份與續訓備份的曲線持平；同一組主模型權重則有不同結果圖片。這些材料留下平倉行為、續訓退化與反覆調整的線索；程式也顯示獎勵與實際盈虧並非同一目標，而模型、專家、退出條件的完整綁定紀錄不足。哪些問題當時確實發生、哪些是本次才看出的靜態風險，下文分別標示。

## 1. 證據規則、調查範圍與限制

### 1.1 三種判斷標籤

- **已確認事實**：目前可讀原始碼、模型 ZIP 的 JSON／文字、權重檔的靜態結構、圖片內容、CSV 實際逐列統計、Git 物件或明確寫出的歷史報告直接支持。
- **合理推論**：由相鄰時間、備份名稱、程式功能或參數變化重建的技術目的。不能當作本人當時說過的話，也不替本人編造感受。
- **缺少證據／待確認**：缺原始版本、訓練 stdout、逐筆結果、配對 manifest、硬體紀錄或主觀決策紀錄。未找到不等於從未發生。

本人提到「2025 年開始取得 Excel 行情資料、使用機器學習，反覆調適後才做強化學習」屬於**本人回憶**。可用檔案支持 2025 年末已留有行情 CSV 與分析程式；目前仍不能把 RL 起始日寫成 2025 年，也不能把現有兩份交易 Excel 當作當年的原始行情 Excel。

### 1.2 本次實際做了什麼

1. 遞迴列舉全部目錄與檔案的路徑、大小、建立與修改時間；未追隨目錄符號連結。清單時間取本機 +08:00。列舉到 **45,189 個檔案、4,646 個目錄**；包含虛擬環境、Git 目錄與前次簡報產物的檔案中繼資料。
2. 第三方環境（`.venv`、`node_modules`、`.research_tools` 等）與所有 `presentation/` 產生物不當作獨立研究來源。對其餘可讀文字檔進行內容搜尋：首輪讀取 **4,537 份文字檔**；首輪 12 MB 限制之外的 **17 份大型 JSON、共 1,020,329,909 bytes**另以串流掃描 RL 關鍵詞。模型 JSON 再讀其結構，避免只憑檔名判定。
3. 開啟全部研究範圍內 ZIP 的目錄；對 SB3 模型讀 `data`、`system_info.txt`、ZIP 時間、內層 `policy.pth` 的 pickle opcode 和 tensor 形狀，**沒有反序列化權重、沒有呼叫 PPO.load、沒有執行 reducer**。324 份 NPZ 只讀陣列標頭／形狀，不載入 object array，也不把預測矩陣算成 RL 訓練。
4. 對行情格式 CSV 逐列統計，不只是讀檔名或 pandas 預覽；檔案 SHA-256 去重。另直接解析兩份 Excel 的 OOXML 工作表與文件屬性。
5. 檢查 **206 個分支／標籤可達 commit、4,218 個歷史物件路徑**，讀取 **474 個不同 Python／Notebook 歷史 blob**，再擴及 **1,131 個文字程式／文件 blob**；檢查刪檔歷史、reflog 與 `git fsck --full --no-reflogs --unreachable`。另以 BOM 正確解碼補查 48 份 UTF-16 文字與 42 個 Git UTF-16 blob，並查全部 121 份研究 log（含 47 份空檔），未額外找到 PPO 訓練輸出或 GPU 型號。
6. 額外列出 5 個不可達 commit、41 個不可達 tree、229 個不可達 blob，還原其可知路徑；小型 blob 讀內容，大型非 RL CSV／結果 JSON 保留大小與路徑清單，未將所有大型不可達結果逐項解讀。不可達物件目前未發現額外 RL 訓練版本；有關函式庫名稱的唯一命中是禁止匯入清單。
7. 使用本機已有的 CPython 3.10，**只讀 marshal code object、dis 靜態反組譯並與 compile 產生的 code object 比對**，未 exec、eval 或 import 研究程式。恢復 5 月 13 日 `.pyc` 的邏輯證據，詳見第 7 節。

本次未啟動 MT5、runner、訓練或回測；未修改研究程式、模型、行情、Python 環境；未 commit／push。工作只新增在 `presentation/`。後續統計中的圖形視讀與時間差計算不是重新執行策略。

### 1.3 日期不可混用

| 日期種類 | 可以證明什麼 | 不可以證明什麼 |
|---|---|---|
| 行情列內的 2014／2025／2026 | 行情涵蓋時段 | 研究從那年開始 |
| 檔案建立／修改時間 | 這台電腦檔案系統留下的時間 | 首次研究時間、純訓練工時；複製／同步會影響 |
| 備份資料夾名稱 | 作者當時採用的分類與命名 | 精確執行起迄、因果或成功與否 |
| 模型 `start_time` | SB3 保存的 learn 工作階段開始時間（Unix ns） | 特徵工程／專家訓練開始、GPU 活躍時間 |
| ZIP entry 時間 | 序列化存檔時間（兩秒解析度，未記時區） | 獨立可信的 UTC 訓練結束時間 |
| Git author／committer 時間 | 某個版本進入該次提交 | 檔案首次寫作或模型首次訓練時間 |
| 本人回憶 | 本人主觀經歷與動機 | 未有檔案佐證的精確訓練日期與績效 |

ZIP 的 5 月時間與本機 +08:00 mtime 一致至約 0–2 秒；下文將其當作**本機時間的合理重建**，保留未記時區限制。`start_time` 可獨立轉 UTC／+08:00。存檔時間減開始時間只稱「保存時間差」，不冒稱純 GPU／CPU 訓練耗時。


## 2. 最早何時開始：把 2025 年的起點與 RL 的起點分開

### 階段 A｜2025 年末：行情整理與規則分析的可見起點

**當時想解決什麼問題**：把黃金行情變成可以計算、找訊號與測試的資料。更早的 Excel 取得與機器學習過程，目前依本人回憶保留。

**原本方法**：根目錄 `爬蟲.py` 明確指定 `GOLD_MICRO.csv`，用 pandas 讀資料，整理時間欄與價格欄，計算技術指標及訊號。程式名稱叫「爬蟲」，但這裡的實際輸入是本機 CSV，不是已證實存在的網路抓取服務。

**為什麼不夠／技術障礙**：目前 CSV 是 UTF-16、無標題列；現存程式預設 `pd.read_csv(filename)` 並嘗試命名欄位。這是可見的格式相容性風險，不能據此倒推當年一定報錯。規則指標與參數本身也尚未提供一個可以學習連續交易決策的環境。

**如何嘗試／結果**：留下 100,000 筆行情，實際首末時間為 `2025.09.17 12:00`–`2025.12.30 17:27`；檔案為 13,579,318 bytes，mtime `2025-12-30 23:27:37+08:00`。分析程式 mtime `2025-12-30 23:24:35+08:00`。這支持「2025 年末已有資料分析工作」，不能證明那時已訓練 RL。

**為何進下一階段**：後續資料顯示繼續做規則回測、參數掃描、監督式學習。從規則轉向 ML 的本人決策、第一次 Excel 與原始訓練腳本仍待補充。

證據：[爬蟲.py](_rl_audit/reference/529978daae96_%E7%88%AC%E8%9F%B2.py)，L1–L35；`GOLD_MICRO.csv` 無 header，資料列 1–100,000；本次逐列統計見附錄行情表與 `_rl_audit/market_inventory.json`。

### 階段 B｜2026 年 3–5 月上旬：規則、參數搜尋與監督式模型並行

**問題／原本方法**：根目錄 `回測.py` 是規則策略；`chatgpt.py` 是行情、參數組合與結果彙整工具。檔名含 ChatGPT 不代表它是 RL。`Trading_Records.xlsx` 與 `V8_Trading_Records.xlsx` 是交易紀錄工作簿，不是目前可確認的原始行情 Excel。

**實際留下的結果**：第一份 Excel 的 Sheet1 共 47 列（含標題，46 筆紀錄），第一筆 `2026-03-09 09:14:14`、最後一筆 `2026-03-25 21:03:21`，欄位為時間、商品、Action、Lots、Price、SL、TP、Comment、Profit。V8 工作簿共 16 列（含標題，15 筆），詳見第 12 節；文件屬性與本機修改時間是 2026 年 3–4 月，不能改寫成 2025 年行情來源。

5 月 7 日保存的四個 `.pkl`，以 pickle opcode 靜態檢查都出現 `sklearn.ensemble._forest.RandomForestClassifier` 與 `DecisionTreeClassifier`；不是 PPO、DQN，也不是因為檔名寫 hybrid 就成了 RL。原始訓練資料對應、切分、訓練起迄與準確率無完整配對，不能只憑模型檔補造結果。

5 月 11–12 日另有 XGBoost 舊模型 `gemini_v41_10y.json`、`model_dir_v45.json`、`model_sniper_v45.json`、`sniper_v5_dir.json`、`sniper_v5_win.json`，以及 `backtest_v4.py`。後者實際載入方向／sniper 模型機率並模擬交易。這些是轉入 RL 前後同時保留的監督式研究線。

**為什麼原方法不夠**：預測上漲、下跌或交易成功機率，不等於已決定等待、進場、持有與平倉。這一點可由後續環境明確增加持倉狀態及動作選擇看出，屬於技術上的合理推論；沒有找到本人當時寫下「因為 X 所以轉 RL」的原始文字。

**如何修改／結果／下一階段**：並非把 ML 丟掉；早期 RL 架構直接延用 XGBoost＋LightGBM 當專家，再加 PPO 指揮層。是否因為監督式回測某個具體數字不佳才轉向，仍缺證據。

證據：[回測.py](_rl_audit/reference/0f19c84b564f_%E5%9B%9E%E6%B8%AC.py)，L1–L70；[chatgpt.py](_rl_audit/reference/c20d8d6fe567_chatgpt.py)，L1–L60；[數據/_archive_20260514/legacy_scripts/backtest_v4.py](_rl_audit/reference/88190c3e27d2_backtest_v4.py)，L1–L24、L190–L260；四個 RF 檔案的大小、雜湊、類型與時間列於第 12 節；Excel 直接解析結果見 `_rl_audit/extra_artifacts.json`。

### 階段 C｜2026-05-12 22:23：第一份可見 RL 環境原型

**問題**：讓系統不只輸出方向，而能以持倉和資金狀態做決策。

**原本方法**：`drl_trading_v1.py` 的 `GoldTradingEnv`，Observation 為 `features + 3`，動作是四種：0 觀望／持有、1 開多、2 開空、3 全平；只有平倉時給 `reward = pnl`，餘額加 `pnl * 100`，假設一手。

**不夠與技術障礙**：獎勵稀疏，觀望沒有負獎勵；沒有點差／佣金、停損或最長持有；結束資料時沒有明確結清持倉。空單 observation 也沿用 `(close-entry)/entry`，不是隨持倉方向轉號的浮動報酬。這些是目前原型可見的設計限制，**不是已有訓練日誌證實的故障**。

**修改嘗試**：同一檔案定義 XGBoost／LightGBM 專家，最後提示要把專家預測餵進 Env，再開始 PPO GPU 訓練。

**最終結果**：檔案本身僅為架構展示；沒有實際 `PPO(...)` 建構、`model.learn(...)` 或資料裝載主流程。因此可以確認「已寫 RL 原型」，不能說「這個 v1 腳本已成功訓練」。mtime `2026-05-12 22:23:16+08:00` 是檔案系統時間。

**進下一階段**：當晚模型已變成 9 維 Observation 的專家整合 PPO，顯示另有完成整合的中間程式版本；該早期實際訓練原始碼沒有完整保存。

證據：[數據/_archive_20260514/legacy_scripts/drl_trading_v1.py](_rl_audit/reference/eed5a1210179_drl_trading_v1.py)，L12–L49（狀態／動作）；[數據/_archive_20260514/legacy_scripts/drl_trading_v1.py](_rl_audit/reference/eed5a1210179_drl_trading_v1.py)，L51–L81（reward／結束）；[數據/_archive_20260514/legacy_scripts/drl_trading_v1.py](_rl_audit/reference/eed5a1210179_drl_trading_v1.py)，L87–L104（專家與原型聲明）。此檔位於 `.gitignore` 的 `_archive_*/`，沒有被 5 月 18 日 Git 初始快照保存。

### 階段 D｜2026-05-12 23:23–23:32：最早已保存的 PPO 訓練 T01

**問題／原本方法**：把專家輸出與交易狀態接入 Actor-Critic PPO。R01 模型內部明確記錄 9 維 Box、4 動作、`num_timesteps=1,003,520`、`_n_updates=2450`。不是只有 import。

**與原型的差異**：R01 的 Observation 邊界為 `[0,1]`，而 v1 是無限邊界、維度取決於 features。不能將 R01 直接宣稱為 v1 原碼訓練出的模型；中間整合版本缺失。9 維的精確語義由稍後 v2 可推測為 6 個專家機率＋3 個帳戶狀態，但 R01 本身沒有保存每個欄位名稱，所以該對應是合理推論。

**障礙／結果**：沒有找到這一版的有效訓練 log、交易明細或配對曲線。模型 `system_info` 寫 GPU Enabled True，但 `policy.pth` 的 tensor storage 標記為 `cpu`；只可確定**保存時權重在 CPU**，不能說整段肯定用 CPU 訓練，也不能把 CUDA 可用寫成已用 GPU。

**後續嘗試**：翌日上午仍保留四動作，但 Observation Box 改成無限邊界，並換了 PyTorch／NumPy 版本與 CUDA storage。可確認版本有變，不能補造原始安裝錯誤或升級動機。

證據：R01 ZIP 的 `data` 欄位、`system_info.txt`、內層 `policy.pth` opcode；檔案完整路徑與 SHA 見第 4 節。`start_time` 轉換為 `2026-05-12 23:23:41.433+08:00`，ZIP 存檔 `23:32:08`。這是目前最早保存的訓練工作階段，不是人類研究最初萌芽時間。


## 3. 5 月 13 日密集迭代：失敗、續訓、獎勵與候選流程

### 階段 E｜09:20–09:47：四動作、無限邊界，以及「failed_close」備份

**問題**：備份名稱 `backup_failed_close_20260513_095553` 表明作者把某次狀態歸為 failed_close。這是當時留下的命名證據，但不是 stack trace，也不能從名稱自行指定「平倉程式哪一行錯」。

**原方法／改動**：R02 仍是 9 維、4 動作；Box 已由 R01 的 0–1 改成 ±inf；學習率 0.0002、entropy 0.01、rollout 4096、batch 128 等與 R01 一致。PyTorch 改為 2.11.0+cu128、NumPy 2.2.6，tensor storage 為 `cuda:0`。

**障礙**：平倉失敗的具體表現（不選 close、選錯動作、沒有結算或回測接錯 action）沒有動作分布或逐筆 log 可以裁定。尤其現在的三動作回測，不能直接拿來詮釋 R01／R02 的四動作結果。

**嘗試解決／最終結果**：下一個保存模型 R03 已改成 3 動作，顯示平倉操作與等待動作整併。合理推論是簡化決策介面，降低需要學會獨立第四個 close 動作的困難；缺少本人原話與中間碼，不能說已證明根因或修好全部問題。

**下一階段**：用三動作模型繼續研究。R02 仍完成了 1,003,520 步保存，不能把 failed_close 誤寫成訓練程序未跑完。

### 階段 F｜09:57–10:25：三動作主模型 T03

**問題／方法**：R03 的 action-space 由 4 改為 3，Observation 保持 9 維。晚間保存的 v2 定義：空倉 action 0 是等待、有倉 action 0 是平倉；action 1／2 是開多／開空，有同方向倉則繼續持有，反向動作只是扣分，不直接反手。

**為什麼仍不夠**：動作數變少不代表動作次數、周轉或交易經濟已改善。R03 的 10:25 模型在 11:59 的備份被再保留，該資料夾裡專家模型卻是 11:10 存的，和 09:57 原配專家不同。這個**可確認的時間不一致**顯示「資料夾中三個模型並存」不保證是一組原始配對。

**結果**：`backup_pre_balanced_target...` 內的曲線 C02 視讀約在 7,500–13,000 間波動，最後高於起點；但沒有輸出 CSV 或配對 manifest，無法精確重算 ROI／交易數，或指定就是 R03 原配專家的測試。

**下一階段**：嘗試在同一模型基礎續訓。技術目的可推論為讓政策多學一些；不能補造當時選擇續訓的個人理由。

### 階段 G｜11:10–11:37：增加約 100 萬步後，備份被標成 regressed

**原本方法**：R04 的 `_num_timesteps_at_start=1,003,520`、`num_timesteps=2,007,040`、`_n_updates=4900`、目標 `_total_timesteps=2,003,520`。這直接證明是**保留步數計數的續訓工作階段 T04**，新增 1,003,520 步，不是獨立從零訓練 2,007,040 步。

**障礙／實際結果**：`backup_regressed_20260513_114535` 附的 C03 圖片全程與 10,000 基準重合。這是續訓之後留下「資金曲線退化／失去原先波動」的實際保存證據；備份名稱也明確標為 regressed。

但**不能確認零交易**：曲線畫的是已實現餘額，不是逐時市值；零交易、未結清、獲利虧損互抵、輸出拿錯檔等都尚未排除。沒有 action-count stdout 或逐筆表，無法裁定。也沒有平均 reward／KL／entropy／value loss 曲線，不能說已證明 PPO 數值不收斂。

**如何嘗試解決**：保留舊模型與退化模型，接著資料夾出現 `pre_balanced_target`、`pre_supervised_reward`，最後 v2 也有 class-balanced expert weights、idle／錯過訊號處罰及 TARGET shaping。

**為何進下一階段**：從「只多跑步數」轉成調整學習訊號，是與保存痕跡相容的合理推論。沒有逐次 source diff，不能說所有 reward 項是在 11:59 同時加入，或哪個係數直接治好退化。

### 階段 H｜12:01–12:27：balanced-target 之後的 T05，再次出現持平曲線

**問題／原方法不足**：續訓退化後，重新訓練 R05，計數回到 0→1,003,520；權重與 R03／R04 均不同。這次不是「同一檔案又複製一次」。

**嘗試**：`backup_pre_supervised_reward_20260513_123711` 保存 R05；前面資料夾叫 pre_balanced_target。晚間 v2 專家訓練用各類別逆頻率 sample_weight，且 RL reward 參照 TARGET。名稱與程式合起來支持「研究過類別平衡與帶監督訊號的獎勵」；各自精確導入時間與當時係數缺原碼。

**結果**：12:34 保存的資金曲線 C03 與 11:45 退化圖**位元完全相同**。能確認保存結果沒有顯示收益變化，不能宣稱 balanced target 已改善。

**下一階段**：再訓練並試 supervised reward。注意 pre_supervised_reward 是**修改前備份**的語意，不代表 R05 必然已採用後來的 supervised reward。

### 階段 I｜12:39–13:06：R06 主模型、supervised shaping 與漂亮曲線的限制

**問題／方法**：重新產生主模型 R06，仍是 9 維、3 動作、約 100 萬步。主目錄 `gold_ppo_commander.zip` 與 `backup_pre_takeprofit`、`backup_best_sl02`、`backup_pre_candidate` 的模型 SHA 完全相同。

**嘗試與結果**：13:14 的 C04 先從約 10,000 掉到約 3,000 多，再跳到約 20,000；14:15 的 C01 則大部分時段接近／稍低於 10,000，最後跳到約 18,500。兩張是不同圖片，但備份所附 PPO 權重一模一樣。這足以否定「有新高收益曲線，就代表 PPO 權重一定改好了」的解讀。

**技術障礙**：回測程式只畫 realized balance，持倉浮虧不進資金線。後段跳升可能是少數平倉的集中收益；缺交易序列，不能直接宣布勝率、穩定性或可執行性。模型配對的出場條件、專家、資料／時間切分版本沒有當次 manifest，無法唯一歸因。

**後續修改**：`pre_takeprofit`、`best_sl02` 顯示曾在停利／停損條件上反覆調整；晚間 v2 存下 `STOP_LOSS_PRICE=-0.2`、`TAKE_PROFIT_PRICE=None`、最長 240 bar。**不能從這份較晚的原碼，倒填 13:06 模型的全部 reward／exit 設定**。

**下一階段**：嘗試直接以 SL 0.2 條件重訓，並發展獨立候選／驗證流程。

### 階段 J｜14:18–14:45：sl02train 重新訓練 T07 後再度退化

**原方法／修改**：R07 從零訓練到 1,003,520，參數與主模型相同，但權重不同；備份名 `backup_regressed_sl02train_20260513_145258` 同時留下「sl02train」及「regressed」。

**結果與障礙**：14:52 的資金圖與前兩份持平 C03 圖 SHA 相同，仍是整段 10,000。沒有逐筆明細與該次原碼，不能把「停損訓練造成零交易」當作已驗證的因果；可確認的是這個嘗試留下的回測圖沒有顯示改善。

**如何處理**：後來 `backup_pre_candidate` 又保存 R06 主模型，而非這個 R07 退化模型；依時間與 hash 合理推論有保留／回用先前主模型。是否由人工還原、具體哪條命令完成，沒有操作記錄。

**下一階段**：不再只覆蓋 commander，改用 candidate 檔名、驗證 callback 與明確晉級條件。這是研究流程上的改進，不能直接等同策略獲利改善。

### 階段 K｜18:52–19:19：獨立候選、早期最佳檢查點與禁止自動晉級

**問題**：需要比較新舊模型，同時避免每次訓練都覆寫主模型；需要排除幾乎不交易的政策。

**原本方法不足**：之前多次存相同檔名，模型、專家與曲線很容易脫鉤；最終訓練步數也不代表最佳驗證結果。

**修改**：候選程式建立獨立時間戳名稱；資料時間序列分成專家前 70%、RL 70–80%、validation 80–85%、test 最後 15%；每 100,000 step 做 validation，保存 score 最佳候選。學習率由 0.0002 降為 0.0001，entropy 由 0.01 增為 0.02，目標步數由 1,000,000 改為 500,000。

**原因的證據程度**：減小更新幅度、增加探索，是與數值變動相符的合理推論；程式沒有留下「因為某個 KL／entropy 指標所以調參」的文字紀錄。`simulate_policy` 卻有明確註解：「Penalize no-trade policies and heavy drawdown」；score 為 PnL + 0.5×負值最大回撤 − 交易不足 3 次的 3000 懲罰。這是**有直接程式意圖證據的低交易處理**。

**結果**：18:53:26 與 18:56:36 兩組專家檔存在；只有後者找到 PPO 成品。R08 最佳候選在 300,000 步存檔，R09 最終在 503,808 步存檔，兩者 `start_time` 相同但 policy hash 不同，是 T08 的兩個檢查點。最佳檢查點不是最終檢查點，**可合理推論繼續訓練未刷新 callback 的最佳分數**；沒有分數 log，不能寫下降多少、哪個期間更差，或後來一定過擬合。

**技術障礙與限制**：四份 candidate stdout／stderr 檔都是 0 bytes，不能把它們當成功或失敗的執行證據。18:53 專家沒有配對 PPO 可能是中斷、重啟或僅完成專家階段；原因待確認。`AUTO_PROMOTE=False`，候選留在分開檔案，沒有找到正式晉級或 demo 用 PPO 的證據。

**最後／為何進下一階段**：改善了候選保存和評分，但未找回候選 validation／test 的數字報告；主目錄仍是 R06。當晚後續又保存 return regressor 與 barrier classifier，顯示研究線回到較明確可解釋的監督式目標；不能說有紀錄宣布「PPO 完全放棄」。

證據：[數據/drl_train_candidate.py](../drl_train_candidate.py)，L29–L39（切分／閘門）；[數據/drl_train_candidate.py](../drl_train_candidate.py)，L146–L176（score／統計）；[數據/drl_train_candidate.py](../drl_train_candidate.py)，L207–L229（callback）；[數據/drl_train_candidate.py](../drl_train_candidate.py)，L232–L322（資料、訓練、比較與晉級）；5 月 13 日舊 `.pyc` 的對應函式與目前相同，只有 `format_stats` 後來改過，見第 7 節。


## 4. 全部已發現 PPO 模型、訓練工作階段與投入

以下 R 編號按保存的 start_time、step 排序；不是作者原本版本名。每個模型都以完整 SHA-256 識別。


| 模型 | 工作階段 | 開始 +08 | ZIP 存檔重建 +08 | 累計環境步數 | 本次開始計數 | _n_updates | 動作 | lr | entropy | 保存 storage | 保存時間差 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | T01 | 05-12 23:23:41 | 05-12 23:32:08 | 1,003,520 | 0 | 2,450 | 4 | 0.0002 | 0.01 | cpu | 8.44 分 |
| R02 | T02 | 05-13 09:20:08 | 05-13 09:47:08 | 1,003,520 | 0 | 2,450 | 4 | 0.0002 | 0.01 | cuda:0 | 26.99 分 |
| R03 | T03 | 05-13 09:57:53 | 05-13 10:25:08 | 1,003,520 | 0 | 2,450 | 3 | 0.0002 | 0.01 | cuda:0 | 27.25 分 |
| R04 | T04 | 05-13 11:10:41 | 05-13 11:37:52 | 2,007,040 | 1,003,520 | 4,900 | 3 | 0.0002 | 0.01 | cuda:0 | 27.17 分 |
| R05 | T05 | 05-13 12:01:03 | 05-13 12:27:50 | 1,003,520 | 0 | 2,450 | 3 | 0.0002 | 0.01 | cuda:0 | 26.78 分 |
| R06 | T06 | 05-13 12:39:07 | 05-13 13:06:58 | 1,003,520 | 0 | 2,450 | 3 | 0.0002 | 0.01 | cuda:0 | 27.84 分 |
| R07 | T07 | 05-13 14:18:09 | 05-13 14:45:26 | 1,003,520 | 0 | 2,450 | 3 | 0.0002 | 0.01 | cuda:0 | 27.28 分 |
| R08 | T08 | 05-13 18:58:16 | 05-13 19:11:16 | 300,000 | 0 | 730 | 3 | 0.0001 | 0.02 | cuda:0 | 13.00 分 |
| R09 | T08 | 05-13 18:58:16 | 05-13 19:19:32 | 503,808 | 0 | 1,230 | 3 | 0.0001 | 0.02 | cuda:0 | 21.27 分 |


### 4.1 模型身分與所有副本路徑


#### R01｜T01

- ZIP SHA-256：`c6e5a4e91ea1ce0b02831624d0a94002018d44be33dbbe036d6002dbc7582906`
- 內層 policy.pth SHA-256：`71dfa8e191b7b8404c3acc4e1714eacb102643ed20abceb62043caa9231bac28`
- 大小：144,709 bytes。
- 所有發現位置：
  - `數據/_archive_20260514/backups/backup_20260513_091815/gold_ppo_commander.zip`；mtime `2026-05-12T23:32:08.809692+08:00`


#### R02｜T02

- ZIP SHA-256：`da3e7c4f6421a9011cb92e4d09ba64d832194e6af58db5bc0a94ad27abf55abd`
- 內層 policy.pth SHA-256：`2316af6efd792e42ba21cdd9e7f92e6ef6d0933dc20276db3cd59158f345cf6f`
- 大小：146,316 bytes。
- 所有發現位置：
  - `數據/_archive_20260514/backups/backup_failed_close_20260513_095553/gold_ppo_commander.zip`；mtime `2026-05-13T09:47:08.681988+08:00`


#### R03｜T03

- ZIP SHA-256：`06eedf634d48525037cc11c30e5fb66b1e0dd7105a5c08adc3e199156495ec7c`
- 內層 policy.pth SHA-256：`27ae7954f0ea31e7c69f373225d73d87beee43cbfd6acf5c5aa0dd648a89e844`
- 大小：145,548 bytes。
- 所有發現位置：
  - `數據/_archive_20260514/backups/backup_continue_20260513_110846/gold_ppo_commander.zip`；mtime `2026-05-13T10:25:08.410215+08:00`
  - `數據/_archive_20260514/backups/backup_pre_balanced_target_20260513_115908/gold_ppo_commander.zip`；mtime `2026-05-13T10:25:08.410215+08:00`


#### R04｜T04

- ZIP SHA-256：`e1db6c5e454a909317b2e596df5afd11a330d2ed0ab78c3bc93e72db3d521b99`
- 內層 policy.pth SHA-256：`050b17a5ff881048c5641586aca76f8a9088b3d2708d498ac1ed5ebba1571c6d`
- 大小：145,794 bytes。
- 所有發現位置：
  - `數據/_archive_20260514/backups/backup_regressed_20260513_114535/gold_ppo_commander.zip`；mtime `2026-05-13T11:37:52.626126+08:00`


#### R05｜T05

- ZIP SHA-256：`9b190c7ea9386902cc54b336ee47a0143a0695cf9e2368380d9db733bcc229e1`
- 內層 policy.pth SHA-256：`4e173c9b7b3b72ee6ff43e21bf7ebfe8c16586067cafeb145a53f222ebc0453a`
- 大小：145,548 bytes。
- 所有發現位置：
  - `數據/_archive_20260514/backups/backup_pre_supervised_reward_20260513_123711/gold_ppo_commander.zip`；mtime `2026-05-13T12:27:50.791445+08:00`


#### R06｜T06

- ZIP SHA-256：`1b528fa7666a7995a99273a1284c894987cd8164ad9f342f36e0a7cc0c6c3852`
- 內層 policy.pth SHA-256：`82f64bd010110c6ec1ef14262a5dfabcb3df171cd0ed972cdb754605ae756648`
- 大小：145,548 bytes。
- 所有發現位置：
  - [數據/gold_ppo_commander.zip](../gold_ppo_commander.zip)；mtime `2026-05-13T13:06:58.193787+08:00`
  - `數據/_archive_20260514/backups/backup_best_sl02_20260513_141604/gold_ppo_commander.zip`；mtime `2026-05-13T13:06:58.193787+08:00`
  - `數據/_archive_20260514/backups/backup_pre_candidate_20260513_185152/gold_ppo_commander.zip`；mtime `2026-05-13T13:06:58.193787+08:00`
  - `數據/_archive_20260514/backups/backup_pre_takeprofit_20260513_131511/gold_ppo_commander.zip`；mtime `2026-05-13T13:06:58.193787+08:00`


#### R07｜T07

- ZIP SHA-256：`21321c3f9fcfa5ce3540abb9741499871cfa32411ae4edd64574b8ec961689ef`
- 內層 policy.pth SHA-256：`a1e86ce5e5a382e6e034c130bf1f6f5e8d5d85761a1681956d2a150ef24d0c77`
- 大小：145,548 bytes。
- 所有發現位置：
  - `數據/_archive_20260514/backups/backup_regressed_sl02train_20260513_145258/gold_ppo_commander.zip`；mtime `2026-05-13T14:45:26.041193+08:00`


#### R08｜T08

- ZIP SHA-256：`a14d1f04e48e69f47c3f2264e548914f5f06cf8eb4ce060574ce6409abb67698`
- 內層 policy.pth SHA-256：`748809bb7e57cdaafa5eea1ae702f6cd46e89938aa39a0c1032e96f03222babc`
- 大小：145,531 bytes。
- 所有發現位置：
  - `數據/_archive_20260514/candidate_models/gold_ppo_candidate_best_20260513_185636.zip`；mtime `2026-05-13T19:11:17.509664+08:00`


#### R09｜T08

- ZIP SHA-256：`4417c6cd1f038cc83db8be59972d52397bcd82323dfdf744b18c98a482001735`
- 內層 policy.pth SHA-256：`41f5ae125e65e392a57cd4170cdafd74f80944e6646469e1eccfae448092ff7b`
- 大小：145,545 bytes。
- 所有發現位置：
  - `數據/_archive_20260514/candidate_models/gold_ppo_candidate_20260513_185636.zip`；mtime `2026-05-13T19:19:32.239498+08:00`


### 4.2 如何算訓練次數與步數

- **13 個檔案副本 ≠ 13 次訓練**。R06 有四個副本，R03 有兩個；按 ZIP 與 policy hash 都只剩 9 組。
- **9 組權重 ≠ 9 次獨立訓練**。R08／R09 共用同一 `start_time`，屬同次 T08 的最佳與最終模型。
- 可辨識 **8 個 learn 工作階段**：7 個從計數 0 開始的階段，另 1 個保留既有步數的續訓階段。這是 artifact 的工作階段計數；不能排除模型被另行載入後重設步數、失敗未存檔、被刪除的更多嘗試。
- T01–T07 每次新增 1,003,520 步，T08 最終新增 503,808 步，合計 **7,528,448 步**。R04 不能再額外加前一階段 1,003,520，R08 的 300,000 也不能再加進 T08。
- 1,003,520 = 245×4096；503,808 = 123×4096。超過設定的整數目標與 rollout 批次一致，不是已證實的 bug。
- `_n_updates=2450` 與 245 輪 rollout×10 個 optimizer epoch 相符；它不是 2450 次完整實驗。`n_epochs=10` 也不是把全部原始行情重訓十遍。
- 所有模型 `_episode_num=0`，沒有可用的逐 episode 紀錄；**不可由這個欄位推論完全沒有交易、完全沒有 episode reset 或訓練未收斂**。
- 最佳候選保存發生在 callback 的 300,000 環境步，`_n_updates=730`；callback 可以在 rollout 收集途中保存，因此 step 計數不等於該刻政策剛好已更新過 300,000 筆資料。

### 4.3 共通超參數與架構

9 組模型均記錄：`n_envs=1`、`n_steps=4096`、`batch_size=128`、`n_epochs=10`、`gamma=0.99`、`gae_lambda=0.95`、`vf_coef=0.5`、`max_grad_norm=0.5`、`normalize_advantage=True`、`seed=None`、`tensorboard_log=None`。沒有自訂 `policy_kwargs`。學習率與 entropy 的差異見上表；其餘不因備份名不同就假定改過。

由內層權重的靜態 tensor shape 確認：actor 為 `9→64→64→4`（R01／R02）或 `9→64→64→3`（R03–R09）；critic 為 `9→64→64→1`。可確認是 MLP Actor-Critic，沒有 LSTM／CNN／Transformer 或更深網路的權重痕跡。每份權重層名、shape、pickle offset 留在 `_rl_audit/policy_shapes.json`。激活函式沒有由 tensor shape 證明；不要僅靠函式庫預設就當作自訂架構史。

**尚未找到的資料**：每次 PPO 訓練的完整 console log、reward trajectory、KL／clip fraction／value loss／entropy 實測曲線、每個 checkpoint 的驗證分數，以及被覆蓋前的全部環境原碼。這些缺口阻止了逐次調參原因的完全復原。

### 4.4 CPU／GPU 與訓練耗時能說到哪裡

R01：PyTorch `2.5.1+cu121`、NumPy `1.26.4`；其餘 R02–R09：PyTorch `2.11.0+cu128`、NumPy `2.2.6`。全部模型的環境文字記 Python `3.10.0`、Stable-Baselines3 `2.8.0`、Gymnasium `1.2.3`、GPU Enabled True。OS 字串為 `Windows-10-10.0.26200-SP0`；這是模型保存的系統字串，不據此否定 Windows 11 環境。

R02–R09 的 tensor storage 明確是 `cuda:0`，支持保存時模型參數位於 GPU；R01 保存於 CPU。模型文字沒有記 GPU 品牌／型號、VRAM、CPU 型號／核心數、功率、成本、利用率或完整 wall-time timer。因此沒有依據聲稱使用某張 RTX、投入幾個 GPU 小時，或估算硬體花費。

上表保存時間差取 `ZIP 存檔時間 - start_time`，從約 8.44 分到約 28 分；包含可能暫停、callback／保存延遲，且 ZIP 未記時區。它比「看資料夾名稱相減」可靠，但仍**不是純運算耗時**，也不含前置資料工程與專家訓練。候選最佳與最終的時間差共用起點，不能相加計算總投入。

現存 `check_gpu()` 會先測 CUDA 可用，再做 32×32 tensor 測試，RuntimeError 或不可用時退回 CPU。這證明設計了 fallback；沒有保存錯誤輸出，就不能說當年真的發生 CUDA OOM／驅動不相容。主回測則明寫 `device="cpu"`，這是回測配置，不是 PPO 訓練都用 CPU 的證據。`LOKY_MAX_CPU_COUNT=os.cpu_count()` 也只是一個上限設定，沒有留下歷史核心數。

證據：[數據/drl_trading_v2.py](../drl_trading_v2.py)，L333–L354；[數據/drl_backtest.py](../drl_backtest.py)，L150–L157；每個模型 ZIP 的 `data`、`system_info.txt` 及內層權重 opcode。完整精簡 metadata 列在附錄，不需要重做訓練即可核對。


## 5. Observation、動作、Reward 的歷代變化

### 5.1 可確認的狀態與動作版本

| 層次／版本 | 狀態 | 動作 | 有什麼證據／缺口 |
|---|---|---|---|
| v1 原型 | 原始 features 向量＋position、未按方向轉號浮動報酬、balance ratio；維度 `len(features)+3`；Box ±inf | 4：wait/hold、long、short、close | 有完整原碼；沒有該原碼的直接訓練成品配對 |
| R01，5/12 晚 | Box shape 9；邊界 0–1 | Discrete(4) | ZIP 直接支持；九個欄位語義無原始 schema，不能照抄晚期 v2 當已證實 |
| R02，5/13 早 | Box shape 9；邊界 ±inf | Discrete(4) | ZIP 直接支持；確切 env 中間版缺失 |
| R03–R09 | Box shape 9；邊界 ±inf | Discrete(3) | ZIP 支持形狀；晚期 v2 有完整語義，不能將其全部常數倒填早期模型 |
| 晚期 v2／5/13 候選 | 6 個專家機率＋3 個交易狀態 | 0：空倉等待、有倉平倉；1：多；2：空；反向動作不反手 | 現存原碼＋當日 `.pyc` 比對一致；候選 artifact 的 lr／entropy／space 與此一致 |

v2 的 9 個輸入依序是：XGBoost 的 no-trade／buy／sell 三機率、LightGBM 相同三機率，再加 `position/2`、`(close-entry)/(entry+1e-6)`（有倉時）、`min(balance/10000,2)`。PPO **沒有直接接收 31 個原始行情特徵**；31 特徵先由兩個監督式專家處理成六個機率。

專家輸入是 11 個基礎特徵：RSI、ATR、MACD histogram、BB width、BIAS20、candle body ratio、ROC5、ATR 相對長均值、hour sin／cos、day-of-week，加上 20 個非 M1 週期的 trend（根目錄實際有 21 週期）。專家模型 JSON／LightGBM header 的 feature 名稱提供另一條核對路徑。

狀態沒有 hold-time、浮動 equity、spread 動態值、近期成交／回撤；但 reward 和 forced-exit 會用持有時間。這是**事後靜態分析出的狀態資訊不完整**，會讓相同 observation 對應不同持倉時間的後續結果；不是已保存 log 證明的訓練失敗原因。

### 5.2 Reward 演進：能直接證明的兩端，中間版不得補造

v1 的 reward：只有 action 3 平倉時給原始價格差 `pnl`，餘額乘 100；破產另扣 100。沒有成本，等待零分，無浮盈逐步 reward。

晚期 v2 的 reward 則同時包含：

| 條件 | 晚期 v2 寫法／係數 | 技術上想處理什麼 | 歷史解讀限制 |
|---|---|---|---|
| 空倉等待 | `-0.001` | 避免永遠等待 | 有直接程式；無法指定首次加入時間 |
| 錯過高機率訊號 | 信心 ≥0.40 且多空 edge ≥0.03 時，再扣 `0.20×confidence` | 給予跟隨專家交易的誘因 | 沒有保存 ablation，不能證明有效 |
| TARGET 指向交易卻等待 | `-0.08` | 用事後標籤塑形 | TARGET 是未來 90 bar 標籤；訓練目標可用未來結果，部署不可把它當 observation |
| 開倉 | `-0.002`；TARGET=0 時再扣一次 | 小額抑制無意義開倉 | 相對固定交易成本 30 的尺度不同 |
| 跟隨／違反專家 | `+0.15×confidence`／`-0.08×confidence` | 強化正確訊號方向 | 屬 shaping，不等於可實現收益 |
| 跟隨／違反 TARGET | `+0.12`／`-0.12` | 輔助方向學習 | 更像帶監督標籤的 reward，非純 PnL 最佳化 |
| 已持倉卻選反向 | `-0.03` | 懲罰無效動作 | 不會自動反手 |
| 持倉逐步價格變化 | 多空帶方向的前一根到當根價格差×1.0 | 把稀疏報酬變稠密 | 入場當根也可能領取入場前那根變動的 reward |
| 持有時間 | `-0.001×hold_ticks^0.7` | 抑制過久持倉 | observation 未提供 hold_ticks |
| 自願平倉 | `(pnl×100-30)/10` | 結算扣固定點差後的交易收益 | 與逐步 price-change 同時存在，經濟尺度不完全一致 |
| 強制平倉 | 上式再 `-1` | 停損、逾時或設定的停利 | 最大 240 bar、價格差 <−0.2；晚期 TP=None |
| 結束 | 到資料末尾或 balance≤7000 | 限制 episode | balance 不含浮動損益；末尾未明確結清開倉 |

**Reward 失衡的證據分兩層**：一是多個非 PnL 項與 PnL 分別乘 1、10、100 的程式事實；二是它是否真的導致 reward hacking／過度交易，缺少 reward 分解與動作日誌，仍不能確認。不可把風險寫成已發生的實驗結果。

### 5.3 為什麼改獎勵、超參數、架構：逐項能說到的程度

1. 四動作改三動作：兩代模型直接證明；failed_close 備份與動作語義提供「簡化平倉學習」的合理推論，缺原始決策說明。
2. 0–1 Box 改 ±inf：模型直接證明；可容納負浮動報酬或未完全歸一化狀態，但當時是否因 Box 檢查錯誤而改，未找到證據。
3. 增加 idle／missed-signal／entry shaping：晚期原碼直接證明；用意與抑制不動作一致，具體導入次序與每次效果未知。
4. balanced-target：inverse-frequency weights 在原碼，pre_balanced_target 在備份名；可證曾有相關研究痕跡，缺修改前後 class distribution 與控制實驗。
5. supervised reward：TARGET shaping 與 pre_supervised_reward 都存在；精確係數何時生效、是否就是主模型成功原因，無法確認。
6. take-profit／SL 0.2：備份名、同權重異曲線及晚期常數互相支持研究過 exit 條件；沒有每張曲線的完整配置，不補造每一輪 TP／SL 數字。
7. 續訓：模型計數直接證明做過；結果留下 regressed 與 flat curve；不能把「訓練更久」寫成已改善。
8. candidate lr 減半、entropy 加倍：原碼與候選 ZIP 同時證明；「較小更新、更多探索」為技術解讀，沒有 KL／loss 實測作原始調參依據。
9. MLP 隱藏層：所有保存 PPO 都是同樣 64／64；沒有證據支持改過深度、寬度、RNN 或換成連續動作控制。改的是 action head 4→3。

證據：[數據/drl_trading_v2.py](../drl_trading_v2.py)，L15–L41、[數據/drl_trading_v2.py](../drl_trading_v2.py)，L209–L331；[數據/drl_train_candidate.py](../drl_train_candidate.py)，L262–L275；第 4 節模型內部欄位。完整關鍵原碼附在文末，行號從原檔計算。


## 6. 資料流程、切分與回測：把「模型學到」與「驗證過」分開

### 6.1 實際輸入與輸出鏈

```text
D:\XM\數據 根目錄 GOLD#_*.csv（21 週期）
  └─ load_and_prepare_data()
      ├─ M1 技術指標＋其他週期 trend、shift、merge_asof
      ├─ TARGET：未來 90 根 close 首次超過 ±4×ATR 的方向
      └─ expert 區間 → XGBoost／LightGBM
           ├─ gold_mtf_xgb.json + gold_mtf_lgb.txt
           └─ 六個 class probabilities + 三個交易狀態
                └─ GoldDRLEnv → PPO
                     ├─ gold_ppo_commander.zip
                     └─ candidate／candidate_best ZIP（各自專家）
                          └─ drl_backtest.py／simulate_policy
                               └─ stdout 統計＋drl_backtest_result.png
```

這條鏈是靜態程式追蹤；本次沒有呼叫它。v2 路徑是絕對 `D:\XM\數據`、只讀該層檔名；`數據集/` 的 GAUCNH、SILVER、XAUEUR、XPDUSD、XPTUSD **不會由這份 PPO loader 遞迴讀進去**。模型保存相對當時 working directory；不能光看今日目錄就保證原執行 cwd，主目錄與封存物相互吻合但缺 run manifest。

### 6.2 資料規模與切分意圖

根目錄 M1 實際 **4,204,595 筆**；21 週期共用同一市場的不同聚合，不可相加冒充 21 份獨立樣本。PPO observation 是 9 維，不是 21 個時間週期各一個獨立環境。

主訓練：expert 前 70%（移除最後 90 筆作為 label lookahead purge），RL 70–85%，最後 15% 預留測試。候選：expert 同前，RL 70–80%，validation 80–85%，test 85–100%。比例採**工程後 dataframe 筆數**，不是直接按原始 CSV 行號或固定日曆年。

沒有保存 `Expert rows: ... RL rows: ...` 的實際 stdout，也沒有每次訓練的資料 SHA、清理後 row count、開始／結束日期。**本文件只確認原始行情筆數，不把 raw×比例的估算寫成已確認的訓練資料筆數**。若要精確恢復每次 effective sample，需要當時資料、程式與輸出 manifest；本次遵守限制，不執行資料工程／特徵產生或回測來補造歷史輸出。

### 6.3 可見的因果防護與尚存問題

- 非 M1 trend 先 shift(1)，全部 features 再 shift(1)，`merge_asof` 按時間向後對齊；這是防止直接使用尚未完成高週期資料的設計。是否所有市場 timestamp 都是 bar-open、是否跨缺口或原始資料品質足夠，另需來源驗證。
- TARGET 用未來 90 根 close 判方向，專家訓練前緣清掉 90 根；這不等於所有 RL／validation／test 邊界都已 purge。RL 切分尾端 reward 可以引用區間外未來行情生成的 TARGET，需明確界定其研究含義；沒有看到對每個切分邊界的完整 purge。
- TARGET 初始化 0，尾段缺完整未來 90 根仍可能留成 0，`dropna(TARGET)` 不會排掉這類不完整標籤。這是靜態可見的尾端標籤風險。
- `current_step` 從 0 每次 reset，單環境 `DummyVecEnv`；未見隨機抽段、walk-forward 多折驗證或跨市場 RL 測試。不能把 100 萬步等同 100 萬筆從沒看過的新資料。
- 訓練依 balance≤7000 提前終止；主回測則沒有同樣的破產終止邏輯。env 在資料末端不強制平倉，主回測／候選評估會在最後一價結清。這會使訓練目標與外部評估有落差。
- reward 的持倉逐步變化用 current−previous，開倉當步會納入入場前已發生變動；這是獎勵歸屬問題，並非已證實看到未來的 observation。
- balance curve 是已實現餘額，不是含浮動盈虧的 equity；主回測的最大回撤也從 balance_history 計算，可能漏掉持倉期內風險。
- 固定 `30` 點、價格乘 `100`，沒有 MT5 即時 bid／ask、動態 spread、滑價、手數／合約切換。這些 PPO 圖片不能與後來 Demo 對帳或 production gate 直接互換。
- 主回測與候選評估有自己的交易模擬迴圈；不是把相同 env 的 reward 原封不動拿來評估。兩套程式退出順序與條件應配對檢查。

以上是本次**事後靜態審查**，不是回填「當時一定遇到」的歷史故障。沒有訓練 log／交易表就不宣稱它們造成了哪張圖。

### 6.4 為什麼高報酬圖片還不能算驗證

主測試是固定最後 15% 一段資料；多個以結果命名的備份與 exit 嘗試反覆出現在同一天，存在把同一 test 用於開發的風險，沒有預先鎖定紀錄能排除。曲線末段收益集中，且相同權重對應不同圖，缺少完整配對。這些是驗證不足的具體原因；不能武斷斷言已證明過擬合，更不能宣布通過樣本外穩定獲利。

證據：[數據/drl_trading_v2.py](../drl_trading_v2.py)，L92–L157、[數據/drl_trading_v2.py](../drl_trading_v2.py)，L356–L405；[數據/drl_backtest.py](../drl_backtest.py)，L147–L285；[數據/drl_train_candidate.py](../drl_train_candidate.py)，L65–L176、[數據/drl_train_candidate.py](../drl_train_candidate.py)，L236–L247。


## 7. 舊版 Python、已刪檔與不可達 Git：歷史還原結果


### 7.1 5 月 13 日 `.pyc` 補回了什麼

`.pyc` 是編譯過的程式，不是訓練 log。讀取 code object 也不代表曾執行過該函式。這次使用已有 Python 3.10 做靜態比較，結果如下：


| 封存 bytecode | header 來源 bytes | 與目前來源的函式／常數／opcode 比對 | 可以支持的結論 |
| --- | --- | --- | --- |
| `數據/_archive_20260514/cache/__pycache__/drl_trading_v2.cpython-310.pyc` | 13,931 | 未發現差異 | 5/13 留存的 v2 邏輯與現存碼一致；不代表上午每個模型都用此版本 |
| `數據/_archive_20260514/cache/__pycache__/drl_backtest.cpython-310.pyc` | 9,753 | 未發現差異 | 5/13 晚間回測邏輯可由現存碼核對 |
| `數據/_archive_20260514/cache/__pycache__/drl_train_candidate.cpython-310.pyc` | 10,339；現存 10,986 | 只有 format_stats 的 consts／names／opcode 改變 | 資料切分、PPO 參數、score、callback、AUTO_PROMOTE 邏輯與現存碼一致；後來擴充統計顯示 |


封存 `.pyc` 的本機產生時間為 2026-05-13 20:14:05 左右。header 包含來源 Unix mtime 與檔案大小；這不是首次寫碼日期。根目錄另有 5/17 的候選 `.pyc` 與 9/3 的 Python 3.11 cache，不能把 cache 時間當成又做一次 RL 訓練。靜態反組譯與比對結果分別保存在 `_rl_audit/*_20260513_disassembly.txt`、`pyc310_analysis.json`、`pyc_headers.json`。

比對刻意不宣稱所有 byte-for-byte metadata 一致；主要核對函式樹的 opcode、names 與非 code 常數，並保留原始 line metadata 供追查。沒有執行任何研究 code object。


### 7.2 可達 Git 與實際刪除的檔案

三份根目錄 RL 程式與主 PPO 模型在現存 Git 中的歷史，只有初始快照 commit：

`0e6423dc4436ce091f5ef33628b43e76c84d0591`，author／committer 均為 `2026-05-18T21:05:04+08:00`，訊息 `Initial meta-regime trading system snapshot`。

這是已存多種研究線的共同快照，不是 RL 首次研究日。v1、舊模型、備份與圖在 `_archive_20260514`，被 `.gitignore` 第 27 行 `_archive_*/` 排除；因此只查 Git 或 README 必然漏掉它們。

`git log --all --diff-filter=D` 的已提交刪除紀錄只有 `gold_s4_entry_edge_decomposition_v1_approval.json`（commit `f291768950cd93cc01e9da4aa3b67a022284ec9c`，2026-10-07 22:50:25+08:00）；不是被刪的 RL 版本。歷史中重複出現的 `training_runs/.../source/drl_trading_v2.py` 和候選程式，hash 與根目錄相同，是研究保存副本。不能用這些檔案數量推算 9／10 月又做了 PPO。

歷史 Python 命中的其他檔案，是 `BANNED_MODULES` 裡禁止 stable_baselines3／gymnasium 的認證工具，不是額外 RL 實驗。完整 blob OID、路徑與行號見 `_rl_audit/git_python_rl.json`，原始內容抽出於 `_rl_audit/git_blobs/`。


### 7.3 Reflog、不可達 commit 與 dangling 內容

沒有 checkout、reset、stash pop 或把舊物件還原到研究目錄。只列讀不可達 tree 與 blob。五個不可達 commit 如下；日期全部晚於 5 月，沒有提前 RL 起點的證據。


| Commit 與時間／訊息 |
| --- |
| 20cf0c0769bac35c6ee6d4685b1d8bd5c40056a0 2026-11-17T18:31:16+08:00 2026-11-17T18:31:16+08:00 WIP on main: 39a2fa6 research D-022：E-015 判讀（H-023 supported 待使用者核准；進場 C95、出場 E95x×2、即時報價閘門），O-021；研究結論待核准列為執行阻擋 |
| 13da88554fd5a5541358eccf6e9c3e9430cc73ec 2026-09-14T00:12:21+08:00 2026-09-14T00:12:21+08:00 Archive CFTC GOLD COT direct-feature failure |
| 8a61b28d6849cf8e2131c5f3815a3753862a29c2 2026-09-03T23:51:14+08:00 2026-09-03T23:51:14+08:00 Archive macro event timing data-readiness failure |
| 7c6c75b5b07e6815fd4474e3f703f92280c747a8 2026-11-17T18:31:16+08:00 2026-11-17T18:31:16+08:00 index on main: 39a2fa6 research D-022：E-015 判讀（H-023 supported 待使用者核准；進場 C95、出場 E95x×2、即時報價閘門），O-021；研究結論待核准列為執行阻擋 |
| 823de1709cee0775d32c73b1dabc9cfe1ecb2289 2026-08-31T00:42:10+08:00 2026-08-31T00:42:10+08:00 Add walk-forward validation skill |


229 個不可達 blob 的可知路徑、大小、內容命中／略過原因已列於 `_rl_audit/unreachable_detail.json`。12 MB 以下文字與 ZIP 檢查未找出額外 RL 版本；唯一函式庫命中仍是認證的禁止匯入清單。大物件主要為多商品歷史 CSV 和結果 JSON，未逐筆解讀所有不可達結果，不能把搜尋未命中說成證明所有遺失版本都不存在。Git garbage collection 已刪掉的物件、外接磁碟、其他電腦、GitHub 遠端已刪 branch、雲端對話與專案外路徑均不在可驗範圍。


## 8. 後續為什麼改方向：沒有證據支持「從此只做 RL」

### 階段 L｜2026-05-13 19:58–22:52：候選訓練後，當晚又做報酬回歸與 barrier 分類

**問題**：讓學習目標更貼近可解釋的交易結果與風險；這是從程式方法重建的技術方向，沒有找到本人正式宣布停止 PPO 的文字。

**原本方法**：PPO 同時要學專家訊號、時機、持倉與平倉，reward 混合多個 shaping。候選流程雖完善，當時留下的績效證據仍不完整。

**如何嘗試**：`return_regressor_strategy.py` 直接以 `CLOSE.shift(-240)-CLOSE` 為 FUTURE_RETURN，用 XGBRegressor 回歸；以預測值 threshold 決定方向，再掃 stop loss、take profit、max hold、cooldown、cross-entry。這不是強化學習：沒有 RL policy 更新，使用的 reward 字樣是回測損益。它沿用 v2 的特徵 loader、候選的 `format_stats` 與 grid-search 的 `summarize`，可以追到前一階段的程式依賴。

**實際結果**：原碼 mtime `2026-05-13 19:58:41+08:00`；封存 `gold_return_xgb.json` mtime `20:00:15+08:00`，3,919,225 bytes。可以確認保存了報酬回歸模型，但未找到可配對完整驗證數字，不能說優於 PPO。

**下一個嘗試**：同晚 `gold_barrier_xgb.json` mtime `22:52:02+08:00`，5,339,487 bytes；barrier 方法依未來區間是否達 TP、是否觸 SL 建分類目標。現存程式有較後來的 first-touch 與風險報酬擴充，因此不能把目前所有函式說成 5/13 第一版就有。舊 barrier 成品的存在與程式主輸入／輸出互相支持監督式路線持續演進。

**為什麼進下一階段**：將「是否有足夠勝出空間」與「怎麼管理部位」分拆，更便於用明確出場條件、樣本切分與成本分析。這是架構演進的合理推論，非已證明找到穩定優勢。

證據：[數據/_archive_20260514/legacy_scripts/return_regressor_strategy.py](_rl_audit/reference/f69fc40bea10_return_regressor_strategy.py)，L10–L26、[數據/_archive_20260514/legacy_scripts/return_regressor_strategy.py](_rl_audit/reference/f69fc40bea10_return_regressor_strategy.py)，L144–L187、[數據/_archive_20260514/legacy_scripts/return_regressor_strategy.py](_rl_audit/reference/f69fc40bea10_return_regressor_strategy.py)，L219–L269；[數據/barrier_classifier_strategy.py](../barrier_classifier_strategy.py)，L11–L60；模型本機時間與大小見模型清單。

### 階段 M｜2026-05-14–05-18：barrier 主模型＋meta overlay＋MT5 runner

**問題／原方法**：在 barrier 訊號外增加 meta quality／regime 的倉位調整，並接上實際執行原型。PPO 並沒有成為唯一執行核心。

**修改**：`VERSION_LOG.md` 的 5/18 紀錄明載以 `gold_barrier_final_xgb.json` 加 `gold_meta_regime_xgb.json`／overlay 做部位 sizing，`gemini.py` 載入它們。這是監督式分類器＋meta／風控規則的混合策略，不是 PPO＋MT5 的證據。

**結果與限制**：當時文件保留 baseline 與 overlay 回測數字，但它們不是 PPO 結果，也不是 live 驗證。這次不重跑、不拿其高報酬替 PPO 背書。5/18 Git 快照同時納入 RL 程式、監督式策略與 runner，顯示各條線交錯。

**為何進下一階段**：後續真正有 Git 演進與帳本流程的主軸，是模型選擇、forward、成本與版本追溯。沒有找到 PPO 在 MT5 Demo 下單的專屬 policy hash／magic／model lineage；根目錄兩份早期 Excel 的日期早於這批 PPO，也不能當 PPO 成交紀錄。

證據：[數據/VERSION_LOG.md](../VERSION_LOG.md)，L3–L20、L30–L79；初始 commit `0e6423d...`。`gemini.py` 的初始版本可用 `git show 0e6423d:gemini.py` 唯讀取出；現行檔後來已換模型，不能拿現在的常數取代 5 月初版。

### 階段 N｜2026-06–09：監督式 walk-forward、方向專家與驗證治理

**問題／不夠**：初始版本與好看的單段回測不足以支持可持續交易，需要拆清時間、成本、交易筆數、不同市場狀態及原始模型來源。

**嘗試**：6/6 commit `152b05a9e68dbd649ed4b8350d2e2813c5fc9341` 更新 Gemini 交易紀錄；8 月研究 recent、dedicated-long、regime experts、expected-R、event rank 等 XGBoost 路線。這些檔案即使寫 reward／expert，也不會因此變成 RL。

**具體結果**：`gold_long_recent_walk_forward.json` 保存產生時間 `2026-08-25T06:49:39.192110+00:00`，validation 57,752 rows、test 83,911 rows；validation 20 trades、test 15 trades；`promotion_pass=false`。報告寫 promotion FAIL，不能把它日後作為 operational baseline 改說成已通過研究晉級。這是後續監督式研究的結果，不計入 PPO 訓練次數。

**後續修改**：8/30 `8f15e4a36c496291090d25f64f7cf2f981c251d4` 保存相關研究；9/1 `d741caf461f344e998e8b82c824932dc6ff51c9d` 建立目前 dedicated-long 路線與研究歷史工具。9 月大量 `training_runs` 收錄的是新資訊、執行語義、樣本與來源認證，其中保存的 PPO source 副本 hash 未變，不證明又開啟 RL 新訓練。

**進下一階段的原因**：後來重點從「換演算法」移向成本、資料、有效樣本與驗證方法。這個方向在後期研究文件有明確文字支持，不應回填成 5 月每次改 PPO 的本人主觀原因。

證據：`數據/gold_long_recent_walk_forward.json`，L1–L16、其中 selected、promotion_pass 欄位；[數據/gold_long_recent_walk_forward.md](../gold_long_recent_walk_forward.md)，L1–L13；對應 Git commit。若只看到同名 `training_runs/source/drl_trading_v2.py`，應回到當次 `training_script.py` 與 manifest 判斷真正執行內容。

### 階段 O｜2026-11：從換模型，轉向成本、機制、對照與研究記憶

**問題**：`STRATEGY_RESEARCH_2026_11.md` 明言，尚未找到各時期穩定賺錢的只用黃金價格短線策略；前段舊結論在文件開頭保留更正，不能混用不同日期的成本假設。

**方法與障礙**：研究含 M1 XGBoost、H1 C、規則組合、成本核對、波動和總經事件；另有 `lstm_h1_v1.py`。該 LSTM 使用 `BCEWithLogitsLoss` 訓練分類，沒有 policy gradient／RL env，因此是監督式 RNN 比較，不是「PPO 換成 LSTM 強化學習」。

**修改**：11/12 架構審計指出同資料反覆試驗、未拆 drift／timing、成本與時間尺度等盲點；後續研究記憶帳本管理假說、觀察、資料缺陷與人工執行邊界。這是有日期的文件事實。

**結果／限制**：後期審計某些用語例如「從來沒有預測報酬分布」與早期 return regressor 並不等同；本次找到的早期封存物顯示曾回歸單一 240-bar future price difference。應說後期審計針對當時主框架的盲點，不能把概括語句當作否定全部歷史旁線。這也是需要跨原碼、模型和文件考古的原因。

**下一階段**：現有證據較支持「研究框架和驗證問題還需解決」，而非「某個 RL 演算法已經證明取勝」。本報告不建議直接恢復訓練或替任何模型晉級。

證據：[數據/STRATEGY_RESEARCH_2026_11.md](../STRATEGY_RESEARCH_2026_11.md)，L1–L16；[數據/RESEARCH_ARCHITECTURE_AUDIT_V1.md](../RESEARCH_ARCHITECTURE_AUDIT_V1.md)，L9–L30；[數據/lstm_h1_v1.py](../lstm_h1_v1.py)，L41–L74；[數據/RESEARCH_MEMORY.md](../RESEARCH_MEMORY.md)，L210–L230。後期文件的交易數／成本屬其特定資料宇宙，不冒充 PPO 實驗數據。


## 9. 全部 RL 演算法調查：有使用、有提及與無證據必須分開


| 項目 | 調查結果 | 判讀 |
| --- | --- | --- |
| PPO | 原型、主訓練、候選、9 組模型權重均有直接證據 | 目前唯一確認實際保存訓練成品的 RL 演算法 |
| Actor-Critic | ZIP policy_class=stable_baselines3.common.policies.ActorCriticPolicy，actor／critic tensor 可驗 | PPO 使用的政策架構，不另計成另一個獨立演算法實驗 |
| A2C | SB3 policy_class 內附共用 docstring 提到 A2C | 只是函式庫描述，沒有 A2C 訓練程式／模型；不能當研究過 |
| DQN／Double DQN／QRDQN／DDPG／TD3／SAC／TRPO／A3C／REINFORCE／ARS／TQC | 現存研究內容、延伸 Git 文字及保存模型未找到可確認的使用證據 | 缺證據，不宣稱從未在其他地方研究；不拿安裝函式庫的程式當本人實驗 |
| RecurrentPPO／MaskablePPO／RLlib／FinRL／ElegantRL／Q-learning | 未找到專案實作／訓練成品證據 | 搜尋 token 清單與範圍保留於調查腳本；自訂別名或專案外資料仍可能遺漏 |
| XGBoost／LightGBM 專家＋PPO | v2 及成品支持 | 混合架構的兩個專家本身是監督式學習 |
| RandomForest／XGBRegressor／barrier／meta overlay／H1 LSTM | 有監督式程式或模型證據 | 不是額外 RL；reward、hybrid、expert、LSTM 等字眼本身不足以判定 RL |


搜尋納入忽略資料夾的遞迴檔案清單、舊 archive、474 個 Git Python blob 與 1131 個延伸文字 blob。前次簡報／portable bundle 整份轉載很多 RL 字眼，因此明確排除其衍生內容作為獨立證據。安裝套件包含其他 RL 類別、模型 docstring 提及其他算法，都不會被算進實驗史。


## 10. 失敗與障礙證據帳本

這一節是公司技術分享最應保留的部分。每個「有風險」不自動升格為「確實發生」；每個「有備份名」也不自動升格為「根因已確定」。


| 問題 | 實際證據 | 當時的嘗試／後續痕跡 | 最後能下的結論 | 仍缺什麼 |
| --- | --- | --- | --- | --- |
| 平倉失敗 | backup_failed_close 名稱；R02 四動作；R03 三動作 | 4→3，晚期 0 同時負責 wait／close | 曾將一個版本標為 failed_close；具體失敗形式未確認 | 當時 stdout、action counts、四動作 env 中間原碼 |
| 續訓後退化 | R04 從 1,003,520→2,007,040；regressed 資料夾 C03 持平 | 保留舊版，接續 balanced-target／supervised reward 試驗 | 保存結果顯示退化痕跡；多跑步數未有改善證明 | 續訓前後同專家／同退出規則的完整評估 |
| 不交易／長期 idle | 三份相同 C03 持平圖；候選註解 no-trade 與不足 3 筆懲罰 | idle、missed signal、entry bonus、validation 3000 懲罰 | 有直接處理低交易的設計，圖支持資金不變；尚不能證明全部零交易 | 逐筆交易、action distribution、未平倉狀態 |
| 特定 SL 重訓退化 | regressed_sl02train 的 R07 不同權重，C03 仍持平 | 後來 pre_candidate 備份保存回 R06 | 保留／回用舊模型的推論合理；SL 與退化因果未驗證 | 重訓當次 env 與 ablation |
| 過度交易 | 未找到 PPO 成交數／動作數實測記錄 | 開倉成本、持倉扣分等碼存在 | 不能說確曾過度交易；等待懲罰可能增加周轉只是風險 | 總交易數、持有分布、成本占比 |
| reward 失衡／hacking | 原碼混合事後 target、專家加分、價格變化、縮放 PnL | 稀疏 reward 變成多項 shaping | 可確認目標混合，不足以判定已發生 reward hacking | 每項 reward 分解、動作與實際淨 PnL 對照 |
| 過擬合／選模偏誤 | 同一末段 test 周邊有多次備份；最佳 checkpoint 早於最終 | 建立獨立 validation、best model、禁止自動晉級 | 測試反覆使用風險；不能量化／確認過擬合程度 | 預先鎖定 untouched test、全 checkpoint 分數、不同種子結果 |
| 訓練不收斂 | 無 TensorBoard，無 loss／KL 逐步輸出可驗 | 調小 lr、加大 entropy 的候選 | 不能宣稱數值不收斂，也不能由成功存檔宣稱收斂 | loss、entropy、KL、梯度／NaN log |
| 漂亮曲線掩蓋風險 | C04 大幅下滑後跳升；C01／C04 對應同一 PPO hash | 嘗試不同退出條件與保留 best_sl02 | 單圖、最終收益無法歸因或證明穩定；balance 漏浮盈虧 | mark-to-market equity、逐筆與當次策略配置 |
| 模型與專家配對漂移 | R03 的複本搭配不同 mtime／hash 專家；v2 續訓前重訓專家 | 候選開始用同一 RUN_ID 命名專家與 PPO | 資料夾存在不保證匹配；觀察分布漂移是靜態風險 | 每次 run 的三模型 hash manifest |
| GPU／依賴障礙 | 模型環境 Torch／NumPy 變動，CPU→CUDA 保存；程式 fallback | CUDA 實測後 fallback CPU | 能證環境與保存裝置變動；沒有 OOM／驅動錯誤的實測證據 | 歷史 nvidia-smi、stderr、GPU 型號與資源計時 |
| 資料／標籤／模擬落差 | TARGET 尾端與切分、終端結算、浮盈虧、固定 spread 的原碼 | shift 與 expert 90-bar purge；另立 simulate_policy | 有部分因果防護，仍有明確待驗風險 | 當次清理後資料 manifest、邊界樣本與執行語義認證 |


### 10.1 四種原始資金曲線的直接觀察

以下約數來自目視座標，**不是重新跑回測、不是精確數據擷取**。曲線 x 軸寫 Time (Minutes)，實作使用 row index，跨週末／停市不等於等間距日曆分鐘。


#### C01｜3 份相同圖片

大多數區間接近或略低於 10,000，約 53 萬步附近下滑後，跳至約 18,500 並持平。只能確認圖形形狀與大致水準；不能據此填精確 ROI。

SHA-256：`6f364ad856b7b2b132dccc7ffab53f281b54b6251536e46cb2e033fafc73c918`；大小 29,045 bytes。

- [數據/_archive_20260514/backups/backup_best_sl02_20260513_141604/drl_backtest_result.png](_rl_audit/reference/6f364ad856b7_drl_backtest_result.png)；mtime `2026-05-13T14:15:36.429281+08:00`
- [數據/_archive_20260514/backups/backup_pre_candidate_20260513_185152/drl_backtest_result.png](_rl_audit/reference/6f364ad856b7_drl_backtest_result.png)；mtime `2026-05-13T15:00:22.472502+08:00`
- [數據/_archive_20260514/outputs/drl_backtest_result.png](_rl_audit/reference/6f364ad856b7_drl_backtest_result.png)；mtime `2026-05-13T20:13:52.328629+08:00`

![C01 原始曲線](_rl_audit/reference/6f364ad856b7_drl_backtest_result.png)


#### C02｜1 份相同圖片

先近乎持平，約 24 萬／55 萬附近明顯下跌，後恢復；末段約 13,000。專家與 PPO 配對不完整。

SHA-256：`11ce7d4bcdd12b377130fe3191585b1afcd7e8c436d20379f92005462f7a0429`；大小 31,608 bytes。

- [數據/_archive_20260514/backups/backup_pre_balanced_target_20260513_115908/drl_backtest_result.png](_rl_audit/reference/11ce7d4bcdd1_drl_backtest_result.png)；mtime `2026-05-13T11:52:45.919272+08:00`

![C02 原始曲線](_rl_audit/reference/11ce7d4bcdd1_drl_backtest_result.png)


#### C03｜3 份相同圖片

藍色資金線與紅色 10,000 baseline 全程重合。三份內容相同但 mtime 不同；不等於三次獨立零交易實驗已被完全證實。

SHA-256：`ba36ec451c74bbcc7bb13218ad7d537e94365d7a1ee9f7172061600e7303b9f3`；大小 27,148 bytes。

- [數據/_archive_20260514/backups/backup_pre_supervised_reward_20260513_123711/drl_backtest_result.png](_rl_audit/reference/ba36ec451c74_drl_backtest_result.png)；mtime `2026-05-13T12:34:59.139807+08:00`
- [數據/_archive_20260514/backups/backup_regressed_20260513_114535/drl_backtest_result.png](_rl_audit/reference/ba36ec451c74_drl_backtest_result.png)；mtime `2026-05-13T11:45:04.235404+08:00`
- [數據/_archive_20260514/backups/backup_regressed_sl02train_20260513_145258/drl_backtest_result.png](_rl_audit/reference/ba36ec451c74_drl_backtest_result.png)；mtime `2026-05-13T14:52:37.817087+08:00`

![C03 原始曲線](_rl_audit/reference/ba36ec451c74_drl_backtest_result.png)


#### C04｜1 份相同圖片

長段接近 10,000，後段逐步下跌至約 3,000 多，再跳至約 20,000。圖上大幅虧損不應在簡報中略去。

SHA-256：`a9da5b1f8c51951de886b33d1145d1694cc71816f627014419b0a15085769835`；大小 33,419 bytes。

- [數據/_archive_20260514/backups/backup_pre_takeprofit_20260513_131511/drl_backtest_result.png](_rl_audit/reference/a9da5b1f8c51_drl_backtest_result.png)；mtime `2026-05-13T13:14:16.904985+08:00`

![C04 原始曲線](_rl_audit/reference/a9da5b1f8c51_drl_backtest_result.png)


### 10.2 對前次簡報考據的更正

前次簡報參考資料曾寫「搜尋範圍內沒有找到可配對的 PPO 圖檔／結果」。本次深入 `.gitignore` 排除的 `_archive_20260514/backups` 與 `outputs`，已找到上述 8 張圖、4 種內容，應以本次調查取代舊說法。

新發現仍沒有補回完整逐筆／stdout／每次參數的配對，所以更正為「有原始曲線圖片，但完整、可唯一歸因的績效證據仍不足」。不能從沒有找到變成反向宣稱 PPO 已驗證成功。


## 11. 行情資料實際統計與來源

逐檔計數不含 header、略過完全空白列；列數是檔案內紀錄數，不代表已驗證每列價格有效、時間連續或沒有重複 timestamp。日期依實際欄位首／末值，不用檔名猜。全部選中檔案的時間字串未出現逆序；此項只查字串順序，沒有驗證交易時段、假日與缺 bar。

155 份符合行情格式／名稱的 CSV 中，**3 份是 synthetic_chain 自測樣本，不能算真實行情**。其餘 152 份候選真實行情去掉 21 份內容完全相同的保存副本，為 131 個不同檔案內容；多商品、多週期與重疊區間仍不能視為統計獨立樣本。


### 11.1 PPO loader 會讀的 GOLD# 21 週期

來源判斷：檔案的 `<DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> <VOL> <SPREAD>` 格式與 GOLD# 商品命名符合 MT5 匯出；`爬蟲.py` 原始註解亦提 MT5 匯出。**沒有每份匯出時 terminal／broker／timezone 的獨立 manifest**，因此保留「MT5 匯出格式；精確來源／時區待確認」，不因名稱 XM 就補造 server 身分。日／週／月資料沒有 TIME 欄是正常格式差異。


| 週期 | 實際資料筆數 | 實際第一列時間 | 實際最後列時間 | bytes | MiB | 完整路徑 |
| --- | --- | --- | --- | --- | --- | --- |
| M1 | 4,204,595 | 2014.01.02 00:00:00 | 2026.05.08 23:57:00 | 258,369,884 | 246.401 | `數據/GOLD#_M1_201401020000_202605082357.csv` |
| M2 | 2,108,537 | 2014.01.02 00:00:00 | 2026.05.08 23:56:00 | 130,270,025 | 124.235 | `數據/GOLD#_M2_201401020000_202605082356.csv` |
| M3 | 1,407,607 | 2014.01.02 00:00:00 | 2026.05.08 23:57:00 | 87,211,546 | 83.171 | `數據/GOLD#_M3_201401020000_202605082357.csv` |
| M4 | 1,056,693 | 2014.01.02 00:00:00 | 2026.05.08 23:56:00 | 65,598,448 | 62.560 | `數據/GOLD#_M4_201401020000_202605082356.csv` |
| M5 | 846,081 | 2014.01.02 00:00:00 | 2026.05.08 23:55:00 | 52,606,531 | 50.169 | `數據/GOLD#_M5_201401020000_202605082355.csv` |
| M6 | 705,765 | 2014.01.02 00:00:00 | 2026.05.08 23:54:00 | 43,940,359 | 41.905 | `數據/GOLD#_M6_201401020000_202605082354.csv` |
| M10 | 424,926 | 2014.01.02 00:00:00 | 2026.05.08 23:50:00 | 26,558,995 | 25.329 | `數據/GOLD#_M10_201401020000_202605082350.csv` |
| M12 | 354,771 | 2014.01.02 00:00:00 | 2026.05.08 23:48:00 | 22,206,082 | 21.177 | `數據/GOLD#_M12_201401020000_202605082348.csv` |
| M15 | 284,378 | 2014.01.02 00:00:00 | 2026.05.08 23:45:00 | 17,831,267 | 17.005 | `數據/GOLD#_M15_201401020000_202605082345.csv` |
| M20 | 214,228 | 2014.01.02 00:00:00 | 2026.05.08 23:40:00 | 13,460,800 | 12.837 | `數據/GOLD#_M20_201401020000_202605082340.csv` |
| M30 | 144,041 | 2014.01.02 00:00:00 | 2026.05.08 23:30:00 | 9,073,549 | 8.653 | `數據/GOLD#_M30_201401020000_202605082330.csv` |
| H1 | 73,877 | 2014.01.02 00:00:00 | 2026.05.08 23:00:00 | 4,673,255 | 4.457 | `數據/GOLD#_H1_201401020000_202605082300.csv` |
| H2 | 38,024 | 2014.01.02 00:00:00 | 2026.05.08 22:00:00 | 2,418,205 | 2.306 | `數據/GOLD#_H2_201401020000_202605082200.csv` |
| H3 | 25,387 | 2014.01.02 00:00:00 | 2026.05.08 21:00:00 | 1,619,915 | 1.545 | `數據/GOLD#_H3_201401020000_202605082100.csv` |
| H4 | 19,040 | 2014.01.02 00:00:00 | 2026.05.08 20:00:00 | 1,217,831 | 1.161 | `數據/GOLD#_H4_201401020000_202605082000.csv` |
| H6 | 12,737 | 2014.01.02 00:00:00 | 2026.05.08 18:00:00 | 817,208 | 0.779 | `數據/GOLD#_H6_201401020000_202605081800.csv` |
| H8 | 9,552 | 2014.01.02 00:00:00 | 2026.05.08 16:00:00 | 614,121 | 0.586 | `數據/GOLD#_H8_201401020000_202605081600.csv` |
| H12 | 6,374 | 2014.01.02 00:00:00 | 2026.05.08 12:00:00 | 411,129 | 0.392 | `數據/GOLD#_H12_201401020000_202605081200.csv` |
| Daily | 3,188 | 2014.01.02 | 2026.05.08 | 178,076 | 0.170 | `數據/GOLD#_Daily_201401020000_202605080000.csv` |
| Weekly | 644 | 2014.01.05 | 2026.05.03 | 36,504 | 0.035 | `數據/GOLD#_Weekly_201401050000_202605030000.csv` |
| Monthly | 149 | 2014.01.01 | 2026.05.01 | 8,597 | 0.008 | `數據/GOLD#_Monthly_201401010000_202605010000.csv` |


根目錄這 21 份 CSV 的修改時間集中在 2026-05-12 22:03–22:05+08:00；行情起點 2014 並不代表程式自 2014 研究。`historical_training_data/s4_exact/<hash>/` 的 21 份 GOLD# 副本與這批檔案 SHA 完全一致，表示保存副本，不是又取得 21 組新行情，也不證明它們在 9 月被 PPO 重新訓練。

後期研究帳本 D-016／D-017 另指出 2014–2017／2018 H1 型態、2018-10 前 spread 欄等資料品質問題。這些是後來發現的品質背景；不能用「有 420 萬筆 M1」消除品質疑慮，也不能說 5 月本人已知道這些後期結論。


### 11.2 其他行情、跨商品與保存副本完整表

以下是實際發現的全部其他檔案。`數據集/` 有 GAUCNH、SILVER、XAUEUR、XPDUSD、XPTUSD 各 21 週期；它們不在目前 v2 PPO 根目錄 loader 的輸入集合。`untouched_forward` 四份為後來收集資料，來源欄位較完整，不能倒推為 5 月 RL 輸入。synthetic 樣本另標識，不算市場紀錄。


| 檔案 | 實際筆數 | 起 | 迄 | bytes | 分類／來源限制 |
| --- | --- | --- | --- | --- | --- |
| `GOLD_MICRO.csv` | 100,000 | 2025.09.17 12:00 | 2025.12.30 17:27 | 13,579,318 | 2025 早期 MT5 匯出註解；UTF-16 無標題 |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_Daily_201401020000_202605080000.csv` | 3,188 | 2014.01.02 | 2026.05.08 | 178,076 | 內容相同副本：數據/GOLD#_Daily_201401020000_202605080000.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_H12_201401020000_202605081200.csv` | 6,374 | 2014.01.02 00:00:00 | 2026.05.08 12:00:00 | 411,129 | 內容相同副本：數據/GOLD#_H12_201401020000_202605081200.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_H1_201401020000_202605082300.csv` | 73,877 | 2014.01.02 00:00:00 | 2026.05.08 23:00:00 | 4,673,255 | 內容相同副本：數據/GOLD#_H1_201401020000_202605082300.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_H2_201401020000_202605082200.csv` | 38,024 | 2014.01.02 00:00:00 | 2026.05.08 22:00:00 | 2,418,205 | 內容相同副本：數據/GOLD#_H2_201401020000_202605082200.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_H3_201401020000_202605082100.csv` | 25,387 | 2014.01.02 00:00:00 | 2026.05.08 21:00:00 | 1,619,915 | 內容相同副本：數據/GOLD#_H3_201401020000_202605082100.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_H4_201401020000_202605082000.csv` | 19,040 | 2014.01.02 00:00:00 | 2026.05.08 20:00:00 | 1,217,831 | 內容相同副本：數據/GOLD#_H4_201401020000_202605082000.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_H6_201401020000_202605081800.csv` | 12,737 | 2014.01.02 00:00:00 | 2026.05.08 18:00:00 | 817,208 | 內容相同副本：數據/GOLD#_H6_201401020000_202605081800.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_H8_201401020000_202605081600.csv` | 9,552 | 2014.01.02 00:00:00 | 2026.05.08 16:00:00 | 614,121 | 內容相同副本：數據/GOLD#_H8_201401020000_202605081600.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M10_201401020000_202605082350.csv` | 424,926 | 2014.01.02 00:00:00 | 2026.05.08 23:50:00 | 26,558,995 | 內容相同副本：數據/GOLD#_M10_201401020000_202605082350.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M12_201401020000_202605082348.csv` | 354,771 | 2014.01.02 00:00:00 | 2026.05.08 23:48:00 | 22,206,082 | 內容相同副本：數據/GOLD#_M12_201401020000_202605082348.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M15_201401020000_202605082345.csv` | 284,378 | 2014.01.02 00:00:00 | 2026.05.08 23:45:00 | 17,831,267 | 內容相同副本：數據/GOLD#_M15_201401020000_202605082345.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M1_201401020000_202605082357.csv` | 4,204,595 | 2014.01.02 00:00:00 | 2026.05.08 23:57:00 | 258,369,884 | 內容相同副本：數據/GOLD#_M1_201401020000_202605082357.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M20_201401020000_202605082340.csv` | 214,228 | 2014.01.02 00:00:00 | 2026.05.08 23:40:00 | 13,460,800 | 內容相同副本：數據/GOLD#_M20_201401020000_202605082340.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M2_201401020000_202605082356.csv` | 2,108,537 | 2014.01.02 00:00:00 | 2026.05.08 23:56:00 | 130,270,025 | 內容相同副本：數據/GOLD#_M2_201401020000_202605082356.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M30_201401020000_202605082330.csv` | 144,041 | 2014.01.02 00:00:00 | 2026.05.08 23:30:00 | 9,073,549 | 內容相同副本：數據/GOLD#_M30_201401020000_202605082330.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M3_201401020000_202605082357.csv` | 1,407,607 | 2014.01.02 00:00:00 | 2026.05.08 23:57:00 | 87,211,546 | 內容相同副本：數據/GOLD#_M3_201401020000_202605082357.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M4_201401020000_202605082356.csv` | 1,056,693 | 2014.01.02 00:00:00 | 2026.05.08 23:56:00 | 65,598,448 | 內容相同副本：數據/GOLD#_M4_201401020000_202605082356.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M5_201401020000_202605082355.csv` | 846,081 | 2014.01.02 00:00:00 | 2026.05.08 23:55:00 | 52,606,531 | 內容相同副本：數據/GOLD#_M5_201401020000_202605082355.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_M6_201401020000_202605082354.csv` | 705,765 | 2014.01.02 00:00:00 | 2026.05.08 23:54:00 | 43,940,359 | 內容相同副本：數據/GOLD#_M6_201401020000_202605082354.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_Monthly_201401010000_202605010000.csv` | 149 | 2014.01.01 | 2026.05.01 | 8,597 | 內容相同副本：數據/GOLD#_Monthly_201401010000_202605010000.csv |
| `數據/historical_training_data/s4_exact/734fc7f71db0a3fb1b62132ac65ee0ded4e710e681c153e3995b5f8bf3fb5d58/GOLD#_Weekly_201401050000_202605030000.csv` | 644 | 2014.01.05 | 2026.05.03 | 36,504 | 內容相同副本：數據/GOLD#_Weekly_201401050000_202605030000.csv |
| [數據/training_runs/20260923T130922Z_gold_future_capture_protocol_adjudication_v1/synthetic_chain/snapshots/000000000000-415fd39717534cbd88bc3626ced95283.csv](../training_runs/20260923T130922Z_gold_future_capture_protocol_adjudication_v1/synthetic_chain/snapshots/000000000000-415fd39717534cbd88bc3626ced95283.csv) | 1 | 2020-09-13T12:27:00+00:00 | 2020-09-13T12:27:00+00:00 | 205 | 合成自測；不是實際行情 |
| [數據/training_runs/20260923T130922Z_gold_future_capture_protocol_adjudication_v1/synthetic_chain/snapshots/000000000001-32308c2ef2c847dc97568fab73d99a55.csv](../training_runs/20260923T130922Z_gold_future_capture_protocol_adjudication_v1/synthetic_chain/snapshots/000000000001-32308c2ef2c847dc97568fab73d99a55.csv) | 1 | 2020-09-13T12:28:00+00:00 | 2020-09-13T12:28:00+00:00 | 205 | 合成自測；不是實際行情 |
| [數據/training_runs/20260923T130922Z_gold_future_capture_protocol_adjudication_v1/synthetic_chain/snapshots/000000000002-b9b6b1ab66614ca284d3b264e1eea15d.csv](../training_runs/20260923T130922Z_gold_future_capture_protocol_adjudication_v1/synthetic_chain/snapshots/000000000002-b9b6b1ab66614ca284d3b264e1eea15d.csv) | 1 | 2020-09-13T12:27:00+00:00 | 2020-09-13T12:27:00+00:00 | 205 | 合成自測；不是實際行情 |
| `數據/untouched_forward/generation21/data/m1/GOLD_/2026-09-01.csv` | 319 | 2026-09-01T02:00:00+00:00 | 2026-09-01T07:18:00+00:00 | 40,467 | 後期 forward 收集；非 5 月 PPO 輸入 |
| `數據/untouched_forward/generation21/data/m1/OILCash_/2026-09-01.csv` | 268 | 2026-09-01T02:00:00+00:00 | 2026-09-01T07:18:00+00:00 | 32,092 | 後期 forward 收集；非 5 月 PPO 輸入 |
| `數據/untouched_forward/generation21/data/m1/SILVER_/2026-09-01.csv` | 319 | 2026-09-01T02:00:00+00:00 | 2026-09-01T07:18:00+00:00 | 39,744 | 後期 forward 收集；非 5 月 PPO 輸入 |
| `數據/untouched_forward/generation21/data/m1/USDX-SEP26/2026-09-01.csv` | 259 | 2026-09-01T02:00:00+00:00 | 2026-09-01T07:18:00+00:00 | 32,603 | 後期 forward 收集；非 5 月 PPO 輸入 |
| `數據/數據集/GAUCNH#_Daily_202509170000_202605280000.csv` | 179 | 2025.09.17 | 2026.05.28 | 9,705 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_H12_202509170000_202605281200.csv` | 358 | 2025.09.17 00:00:00 | 2026.05.28 12:00:00 | 22,455 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_H1_202509171000_202605281600.csv` | 4,069 | 2025.09.17 10:00:00 | 2026.05.28 16:00:00 | 249,910 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_H2_202509171000_202605281600.csv` | 2,123 | 2025.09.17 10:00:00 | 2026.05.28 16:00:00 | 131,209 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_H3_202509170900_202605281500.csv` | 1,421 | 2025.09.17 09:00:00 | 2026.05.28 15:00:00 | 88,009 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_H4_202509170800_202605281600.csv` | 1,065 | 2025.09.17 08:00:00 | 2026.05.28 16:00:00 | 66,061 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_H6_202509170600_202605281200.csv` | 712 | 2025.09.17 06:00:00 | 2026.05.28 12:00:00 | 44,254 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_H8_202509170800_202605281600.csv` | 534 | 2025.09.17 08:00:00 | 2026.05.28 16:00:00 | 33,272 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M10_202509171040_202605281630.csv` | 24,377 | 2025.09.17 10:40:00 | 2026.05.28 16:30:00 | 1,479,853 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M12_202509171036_202605281624.csv` | 20,319 | 2025.09.17 10:36:00 | 2026.05.28 16:24:00 | 1,235,156 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M15_202509171030_202605281630.csv` | 16,256 | 2025.09.17 10:30:00 | 2026.05.28 16:30:00 | 989,409 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M1_202509171041_202605281630.csv` | 243,174 | 2025.09.17 10:41:00 | 2026.05.28 16:30:00 | 14,513,453 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M20_202509171040_202605281620.csv` | 12,195 | 2025.09.17 10:40:00 | 2026.05.28 16:20:00 | 743,175 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M2_202509171040_202605281630.csv` | 121,714 | 2025.09.17 10:40:00 | 2026.05.28 16:30:00 | 7,293,666 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M30_202509171030_202605281630.csv` | 8,132 | 2025.09.17 10:30:00 | 2026.05.28 16:30:00 | 496,570 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M3_202509171039_202605281630.csv` | 81,185 | 2025.09.17 10:39:00 | 2026.05.28 16:30:00 | 4,875,483 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M4_202509171040_202605281628.csv` | 60,903 | 2025.09.17 10:40:00 | 2026.05.28 16:28:00 | 3,665,057 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M5_202509171040_202605281630.csv` | 48,727 | 2025.09.17 10:40:00 | 2026.05.28 16:30:00 | 2,938,058 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_M6_202509171036_202605281630.csv` | 40,617 | 2025.09.17 10:36:00 | 2026.05.28 16:30:00 | 2,453,526 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_Monthly_202509010000_202605010000.csv` | 9 | 2025.09.01 | 2026.05.01 | 553 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/GAUCNH#_Weekly_202509140000_202605240000.csv` | 37 | 2025.09.14 | 2026.05.24 | 2,075 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_Daily_201401020000_202605280000.csv` | 3,201 | 2014.01.02 | 2026.05.28 | 162,231 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_H12_201401020000_202605281200.csv` | 5,304 | 2014.01.02 00:00:00 | 2026.05.28 12:00:00 | 316,191 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_H1_201401020000_202605281600.csv` | 49,167 | 2014.01.02 00:00:00 | 2026.05.28 16:00:00 | 2,882,341 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_H2_201401020000_202605281600.csv` | 26,191 | 2014.01.02 00:00:00 | 2026.05.28 16:00:00 | 1,542,178 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_H3_201401020000_202605281500.csv` | 17,857 | 2014.01.02 00:00:00 | 2026.05.28 15:00:00 | 1,054,211 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_H4_201401020000_202605281600.csv` | 13,666 | 2014.01.02 00:00:00 | 2026.05.28 16:00:00 | 808,665 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_H6_201401020000_202605281200.csv` | 9,500 | 2014.01.02 00:00:00 | 2026.05.28 12:00:00 | 563,808 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_H8_201401020000_202605281600.csv` | 7,399 | 2014.01.02 00:00:00 | 2026.05.28 16:00:00 | 440,096 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M10_201401020000_202605281620.csv` | 275,089 | 2014.01.02 00:00:00 | 2026.05.28 16:20:00 | 15,922,291 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M12_201401020000_202605281624.csv` | 229,917 | 2014.01.02 00:00:00 | 2026.05.28 16:24:00 | 13,324,951 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M15_201401020000_202605281615.csv` | 184,719 | 2014.01.02 00:00:00 | 2026.05.28 16:15:00 | 10,722,068 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M1_201401020000_202605281623.csv` | 2,695,985 | 2014.01.02 00:00:00 | 2026.05.28 16:23:00 | 153,328,395 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M20_201401020000_202605281620.csv` | 139,551 | 2014.01.02 00:00:00 | 2026.05.28 16:20:00 | 8,116,868 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M2_201401020000_202605281622.csv` | 1,356,744 | 2014.01.02 00:00:00 | 2026.05.28 16:22:00 | 77,540,928 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M30_201401020000_202605281600.csv` | 94,345 | 2014.01.02 00:00:00 | 2026.05.28 16:00:00 | 5,503,282 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M3_201401020000_202605281621.csv` | 906,877 | 2014.01.02 00:00:00 | 2026.05.28 16:21:00 | 51,992,212 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M4_201401020000_202605281620.csv` | 681,427 | 2014.01.02 00:00:00 | 2026.05.28 16:20:00 | 39,161,299 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M5_201401020000_202605281620.csv` | 546,034 | 2014.01.02 00:00:00 | 2026.05.28 16:20:00 | 31,438,419 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_M6_201401020000_202605281624.csv` | 455,753 | 2014.01.02 00:00:00 | 2026.05.28 16:24:00 | 26,278,954 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_Monthly_201401010000_202605010000.csv` | 149 | 2014.01.01 | 2026.05.01 | 7,787 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/SILVER#_Weekly_201401050000_202605240000.csv` | 647 | 2014.01.05 | 2026.05.24 | 33,292 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_Daily_201708280000_202605280000.csv` | 2,259 | 2017.08.28 | 2026.05.28 | 123,771 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_H12_201708280000_202605281200.csv` | 4,516 | 2017.08.28 00:00:00 | 2026.05.28 12:00:00 | 286,658 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_H1_201708280000_202605281600.csv` | 51,618 | 2017.08.28 00:00:00 | 2026.05.28 16:00:00 | 3,221,786 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_H2_201708280000_202605281600.csv` | 26,926 | 2017.08.28 00:00:00 | 2026.05.28 16:00:00 | 1,686,934 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_H3_201708280000_202605281500.csv` | 18,014 | 2017.08.28 00:00:00 | 2026.05.28 15:00:00 | 1,132,310 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_H4_201708280000_202605281600.csv` | 13,520 | 2017.08.28 00:00:00 | 2026.05.28 16:00:00 | 852,014 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_H6_201708280000_202605281200.csv` | 9,025 | 2017.08.28 00:00:00 | 2026.05.28 12:00:00 | 570,728 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_H8_201708280000_202605281600.csv` | 6,769 | 2017.08.28 00:00:00 | 2026.05.28 16:00:00 | 428,732 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M10_201708280000_202605281620.csv` | 309,329 | 2017.08.28 00:00:00 | 2026.05.28 16:20:00 | 19,052,871 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M12_201708280000_202605281624.csv` | 257,801 | 2017.08.28 00:00:00 | 2026.05.28 16:24:00 | 15,898,878 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M15_201708280000_202605281615.csv` | 206,243 | 2017.08.28 00:00:00 | 2026.05.28 16:15:00 | 12,740,991 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M1_201708280000_202605281626.csv` | 3,087,962 | 2017.08.28 00:00:00 | 2026.05.28 16:26:00 | 187,082,207 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M20_201708280000_202605281620.csv` | 154,715 | 2017.08.28 00:00:00 | 2026.05.28 16:20:00 | 9,580,474 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M2_201708280000_202605281626.csv` | 1,545,439 | 2017.08.28 00:00:00 | 2026.05.28 16:26:00 | 94,128,002 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M30_201708280000_202605281600.csv` | 103,156 | 2017.08.28 00:00:00 | 2026.05.28 16:00:00 | 6,409,214 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M3_201708280000_202605281624.csv` | 1,030,556 | 2017.08.28 00:00:00 | 2026.05.28 16:24:00 | 62,979,161 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M4_201708280000_202605281624.csv` | 772,901 | 2017.08.28 00:00:00 | 2026.05.28 16:24:00 | 47,338,142 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M5_201708280000_202605281625.csv` | 618,290 | 2017.08.28 00:00:00 | 2026.05.28 16:25:00 | 37,924,603 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_M6_201708280000_202605281624.csv` | 515,493 | 2017.08.28 00:00:00 | 2026.05.28 16:24:00 | 31,653,553 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_Monthly_201708010000_202605010000.csv` | 106 | 2017.08.01 | 2026.05.01 | 6,018 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XAUEUR#_Weekly_201708270000_202605240000.csv` | 457 | 2017.08.27 | 2026.05.24 | 25,403 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_Daily_202101040000_202605280000.csv` | 1,394 | 2021.01.04 | 2026.05.28 | 75,617 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_H12_202101040000_202605281200.csv` | 2,788 | 2021.01.04 00:00:00 | 2026.05.28 12:00:00 | 175,293 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_H1_202101040100_202605281600.csv` | 31,846 | 2021.01.04 01:00:00 | 2026.05.28 16:00:00 | 1,965,928 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_H2_202101040000_202605281600.csv` | 16,626 | 2021.01.04 00:00:00 | 2026.05.28 16:00:00 | 1,030,947 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_H3_202101040000_202605281500.csv` | 11,109 | 2021.01.04 00:00:00 | 2026.05.28 15:00:00 | 690,907 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_H4_202101040000_202605281600.csv` | 8,340 | 2021.01.04 00:00:00 | 2026.05.28 16:00:00 | 519,894 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_H6_202101040000_202605281200.csv` | 5,568 | 2021.01.04 00:00:00 | 2026.05.28 12:00:00 | 348,184 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_H8_202101040000_202605281600.csv` | 4,176 | 2021.01.04 00:00:00 | 2026.05.28 16:00:00 | 261,703 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M10_202101040100_202605281620.csv` | 190,262 | 2021.01.04 01:00:00 | 2026.05.28 16:20:00 | 11,585,651 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M12_202101040100_202605281624.csv` | 158,647 | 2021.01.04 01:00:00 | 2026.05.28 16:24:00 | 9,673,953 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M15_202101040100_202605281615.csv` | 126,904 | 2021.01.04 01:00:00 | 2026.05.28 16:15:00 | 7,751,838 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M1_202101040100_202605281627.csv` | 1,798,344 | 2021.01.04 01:00:00 | 2026.05.28 16:27:00 | 107,635,464 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M20_202101040100_202605281620.csv` | 95,243 | 2021.01.04 01:00:00 | 2026.05.28 16:20:00 | 5,830,995 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M2_202101040100_202605281626.csv` | 936,491 | 2021.01.04 01:00:00 | 2026.05.28 16:26:00 | 56,306,481 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M30_202101040100_202605281600.csv` | 63,543 | 2021.01.04 01:00:00 | 2026.05.28 16:00:00 | 3,902,672 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M3_202101040100_202605281627.csv` | 629,329 | 2021.01.04 01:00:00 | 2026.05.28 16:27:00 | 37,956,328 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M4_202101040100_202605281624.csv` | 473,614 | 2021.01.04 01:00:00 | 2026.05.28 16:24:00 | 28,630,894 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M5_202101040100_202605281625.csv` | 379,529 | 2021.01.04 01:00:00 | 2026.05.28 16:25:00 | 22,984,132 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_M6_202101040100_202605281624.csv` | 316,586 | 2021.01.04 01:00:00 | 2026.05.28 16:24:00 | 19,200,094 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_Monthly_202101010000_202605010000.csv` | 65 | 2021.01.01 | 2026.05.01 | 3,671 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPDUSD#_Weekly_202101030000_202605240000.csv` | 282 | 2021.01.03 | 2026.05.24 | 15,534 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_Daily_202101040000_202605280000.csv` | 1,394 | 2021.01.04 | 2026.05.28 | 73,951 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_H12_202101040000_202605281200.csv` | 2,788 | 2021.01.04 00:00:00 | 2026.05.28 12:00:00 | 171,779 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_H1_202101040100_202605281600.csv` | 31,863 | 2021.01.04 01:00:00 | 2026.05.28 16:00:00 | 1,929,204 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_H2_202101040000_202605281600.csv` | 16,634 | 2021.01.04 00:00:00 | 2026.05.28 16:00:00 | 1,011,634 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_H3_202101040000_202605281500.csv` | 11,116 | 2021.01.04 00:00:00 | 2026.05.28 15:00:00 | 678,308 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_H4_202101040000_202605281600.csv` | 8,342 | 2021.01.04 00:00:00 | 2026.05.28 16:00:00 | 510,200 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_H6_202101040000_202605281200.csv` | 5,569 | 2021.01.04 00:00:00 | 2026.05.28 12:00:00 | 341,783 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_H8_202101040000_202605281600.csv` | 4,177 | 2021.01.04 00:00:00 | 2026.05.28 16:00:00 | 256,712 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M10_202101040100_202605281620.csv` | 190,595 | 2021.01.04 01:00:00 | 2026.05.28 16:20:00 | 11,386,637 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M12_202101040100_202605281624.csv` | 158,875 | 2021.01.04 01:00:00 | 2026.05.28 16:24:00 | 9,504,421 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M15_202101040100_202605281615.csv` | 127,047 | 2021.01.04 01:00:00 | 2026.05.28 16:15:00 | 7,614,043 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M1_202101040100_202605281630.csv` | 1,898,467 | 2021.01.04 01:00:00 | 2026.05.28 16:30:00 | 111,478,092 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M20_202101040100_202605281620.csv` | 95,335 | 2021.01.04 01:00:00 | 2026.05.28 16:20:00 | 5,727,656 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M2_202101040100_202605281630.csv` | 951,949 | 2021.01.04 01:00:00 | 2026.05.28 16:30:00 | 56,201,604 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M30_202101040100_202605281600.csv` | 63,589 | 2021.01.04 01:00:00 | 2026.05.28 16:00:00 | 3,832,278 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M3_202101040100_202605281630.csv` | 634,744 | 2021.01.04 01:00:00 | 2026.05.28 16:30:00 | 37,595,219 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M4_202101040100_202605281628.csv` | 476,238 | 2021.01.04 01:00:00 | 2026.05.28 16:28:00 | 28,266,458 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M5_202101040100_202605281625.csv` | 381,004 | 2021.01.04 01:00:00 | 2026.05.28 16:25:00 | 22,650,087 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_M6_202101040100_202605281624.csv` | 317,566 | 2021.01.04 01:00:00 | 2026.05.28 16:24:00 | 18,903,625 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_Monthly_202101010000_202605010000.csv` | 65 | 2021.01.01 | 2026.05.01 | 3,601 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |
| `數據/數據集/XPTUSD#_Weekly_202101030000_202605240000.csv` | 282 | 2021.01.03 | 2026.05.24 | 15,190 | MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入 |


### 11.3 數據欄位與統計邊界

- M1 等 intraday：DATE／TIME、OHLC、tick volume、real volume、spread；tick volume 是報價更新量，不直接視為交易所成交量。GOLD_MICRO 無標題，不憑習慣替每欄確定名稱。
- 日／週／月：DATE＋OHLC／volume／spread；實際取樣數與大週期 bar 不可混算成獨立 tick。
- forward 表有 bar_open_utc、raw_broker_epoch_seconds、source_symbol、timestamp_basis，與早期裸匯出不同；本次未把它們送回模型。
- CSV 只統計真實儲存的 rows、首末、大小、encoding、SHA、時間逆序；沒有做全欄位品質認證、連續性認證或外部來源重抓。
- 所有 SHA-256 與原始 header 留在 `_rl_audit/market_inventory.json`；本文件列出的數字皆由該逐列結果產生。空白／壞時間列檢查與 date 合併邏輯在 `count_market.py` 可讀取。


## 12. 監督式專家、非 RL 模型與 Excel 的原始身分

專家模型是 PPO 的上游，必須一起留證。找到 26 個 XGB／LGB 專家檔案副本，hash 去重為 12 個內容：3 種 XGBoost、9 種 LightGBM。相同 XGB 大小不代表相同模型；本表依完整 hash 判斷。各模型的 feature schema 為 31 維、3 類別；程式各設 500 estimators。


| 專家 ID | 檔案／副本 | SHA-256 | bytes | mtime |
| --- | --- | --- | --- | --- |
| E11 | [數據/gold_mtf_lgb.txt](../gold_mtf_lgb.txt) | de41f0707136e921f205ba7fe268c87b7e2b1101561c65bfb7be8eeb84c5122f | 5,324,012 | 2026-05-13T12:39:05.084888+08:00 |
| E04 | [數據/gold_mtf_xgb.json](../gold_mtf_xgb.json) | 5020e68c0624d0ef149cb6268ebd8f6030effc2a08684548c06b6791b08ac496 | 11,257,479 | 2026-05-13T12:39:05.069843+08:00 |
| E03 | `數據/_archive_20260514/backups/backup_20260513_091815/gold_mtf_lgb.txt` | 4bf5bcffbbd06b0687ad2794182878720c0ef4165738ecc6d7c775b6711dc384 | 5,315,427 | 2026-05-12T23:23:35.889287+08:00 |
| E08 | `數據/_archive_20260514/backups/backup_20260513_091815/gold_mtf_xgb.json` | 6194d1f3143246cc2a156bd84564ecde6de999b7b93eadcd27ec1538c408cb56 | 10,714,020 | 2026-05-12T23:23:35.870616+08:00 |
| E11 | `數據/_archive_20260514/backups/backup_best_sl02_20260513_141604/gold_mtf_lgb.txt` | de41f0707136e921f205ba7fe268c87b7e2b1101561c65bfb7be8eeb84c5122f | 5,324,012 | 2026-05-13T12:39:05.084888+08:00 |
| E04 | `數據/_archive_20260514/backups/backup_best_sl02_20260513_141604/gold_mtf_xgb.json` | 5020e68c0624d0ef149cb6268ebd8f6030effc2a08684548c06b6791b08ac496 | 11,257,479 | 2026-05-13T12:39:05.069843+08:00 |
| E12 | `數據/_archive_20260514/backups/backup_continue_20260513_110846/gold_mtf_lgb.txt` | e0ac9980191d0ed8a8ab56ad401c4b4f9f09a60ec3e9719534f9c65c67f41b01 | 5,307,496 | 2026-05-13T09:57:51.027893+08:00 |
| E07 | `數據/_archive_20260514/backups/backup_continue_20260513_110846/gold_mtf_xgb.json` | 5d5fc64c7b167c08d924226be6fe1dce9b9113c959d0573ebb78cdd5e78fc461 | 10,714,528 | 2026-05-13T09:57:51.011337+08:00 |
| E02 | `數據/_archive_20260514/backups/backup_failed_close_20260513_095553/gold_mtf_lgb.txt` | 3390ad54b11eef42da36dc3d626f1ec66ffa5dc52832842140567648294cbcc8 | 5,309,429 | 2026-05-13T09:20:06.605026+08:00 |
| E07 | `數據/_archive_20260514/backups/backup_failed_close_20260513_095553/gold_mtf_xgb.json` | 5d5fc64c7b167c08d924226be6fe1dce9b9113c959d0573ebb78cdd5e78fc461 | 10,714,528 | 2026-05-13T09:20:06.587963+08:00 |
| E06 | `數據/_archive_20260514/backups/backup_pre_balanced_target_20260513_115908/gold_mtf_lgb.txt` | 5b732e0479c64c3feaaf5d77899647544be6fa5fe0be9469e988ef8cf1802907 | 5,308,958 | 2026-05-13T11:10:39.412520+08:00 |
| E07 | `數據/_archive_20260514/backups/backup_pre_balanced_target_20260513_115908/gold_mtf_xgb.json` | 5d5fc64c7b167c08d924226be6fe1dce9b9113c959d0573ebb78cdd5e78fc461 | 10,714,528 | 2026-05-13T11:10:39.398929+08:00 |
| E11 | `數據/_archive_20260514/backups/backup_pre_candidate_20260513_185152/gold_mtf_lgb.txt` | de41f0707136e921f205ba7fe268c87b7e2b1101561c65bfb7be8eeb84c5122f | 5,324,012 | 2026-05-13T12:39:05.084888+08:00 |
| E04 | `數據/_archive_20260514/backups/backup_pre_candidate_20260513_185152/gold_mtf_xgb.json` | 5020e68c0624d0ef149cb6268ebd8f6030effc2a08684548c06b6791b08ac496 | 11,257,479 | 2026-05-13T12:39:05.069843+08:00 |
| E09 | `數據/_archive_20260514/backups/backup_pre_supervised_reward_20260513_123711/gold_mtf_lgb.txt` | 6aba05c9d438436ca3fdf9b4fb76bec98082a03ae30fc9a41a588793e93ef18f | 5,323,877 | 2026-05-13T12:01:00.529482+08:00 |
| E04 | `數據/_archive_20260514/backups/backup_pre_supervised_reward_20260513_123711/gold_mtf_xgb.json` | 5020e68c0624d0ef149cb6268ebd8f6030effc2a08684548c06b6791b08ac496 | 11,257,479 | 2026-05-13T12:01:00.513900+08:00 |
| E11 | `數據/_archive_20260514/backups/backup_pre_takeprofit_20260513_131511/gold_mtf_lgb.txt` | de41f0707136e921f205ba7fe268c87b7e2b1101561c65bfb7be8eeb84c5122f | 5,324,012 | 2026-05-13T12:39:05.084888+08:00 |
| E04 | `數據/_archive_20260514/backups/backup_pre_takeprofit_20260513_131511/gold_mtf_xgb.json` | 5020e68c0624d0ef149cb6268ebd8f6030effc2a08684548c06b6791b08ac496 | 11,257,479 | 2026-05-13T12:39:05.069843+08:00 |
| E06 | `數據/_archive_20260514/backups/backup_regressed_20260513_114535/gold_mtf_lgb.txt` | 5b732e0479c64c3feaaf5d77899647544be6fa5fe0be9469e988ef8cf1802907 | 5,308,958 | 2026-05-13T11:10:39.412520+08:00 |
| E07 | `數據/_archive_20260514/backups/backup_regressed_20260513_114535/gold_mtf_xgb.json` | 5d5fc64c7b167c08d924226be6fe1dce9b9113c959d0573ebb78cdd5e78fc461 | 10,714,528 | 2026-05-13T11:10:39.398929+08:00 |
| E01 | `數據/_archive_20260514/backups/backup_regressed_sl02train_20260513_145258/gold_mtf_lgb.txt` | 1fa596fb49d355e995b52f9b3ed5150dfe503ec327e63694558ce403bf9ff30a | 5,324,147 | 2026-05-13T14:18:06.586518+08:00 |
| E04 | `數據/_archive_20260514/backups/backup_regressed_sl02train_20260513_145258/gold_mtf_xgb.json` | 5020e68c0624d0ef149cb6268ebd8f6030effc2a08684548c06b6791b08ac496 | 11,257,479 | 2026-05-13T14:18:06.570946+08:00 |
| E10 | `數據/_archive_20260514/candidate_models/gold_mtf_candidate_20260513_185326_lgb.txt` | c97348a25a5dbd186eadad27d408090f49696582849dfc9af79a6d359ce06234 | 5,323,363 | 2026-05-13T18:55:01.768182+08:00 |
| E04 | `數據/_archive_20260514/candidate_models/gold_mtf_candidate_20260513_185326_xgb.json` | 5020e68c0624d0ef149cb6268ebd8f6030effc2a08684548c06b6791b08ac496 | 11,257,479 | 2026-05-13T18:55:01.755645+08:00 |
| E05 | `數據/_archive_20260514/candidate_models/gold_mtf_candidate_20260513_185636_lgb.txt` | 5143b3eb6ec0df77b7faec4b702ff8a9b2ded19a1997694b45ef58f8790465c7 | 5,322,483 | 2026-05-13T18:58:12.084656+08:00 |
| E04 | `數據/_archive_20260514/candidate_models/gold_mtf_candidate_20260513_185636_xgb.json` | 5020e68c0624d0ef149cb6268ebd8f6030effc2a08684548c06b6791b08ac496 | 11,257,479 | 2026-05-13T18:58:12.071093+08:00 |


### 12.1 專家改動與配對風險

早期 XGB 的 3-class base_score 是明顯不均衡的 logit；後期另一組接近零。結合 class-balanced sample_weight，可合理推論類別平衡是設計變化之一；base_score 不能還原每個類別的完整原始筆數。

`backup_pre_balanced_target` 裡 PPO 是 10:25 的 R03，專家是 11:10；`backup_continue` 的同一 PPO 則搭配 09:57 專家。LGB hash 不同，且 v2 的 main 在判斷是否續訓之前就會重新 train experts。繼續載入同一 PPO 並不保證上游機率分布相同，這是重要的續訓／配對風險，但沒有受控比較可斷言它就是退化根因。

候選 18:53／18:56 專家檔雖都有，只有後者找到 PPO；缺前者 PPO 不直接等於前者訓練失敗。候選與主模型比較也應使用各自配對專家，程式有設計 `SavedExperts`，屬於改進痕跡。


### 12.2 早期 Random Forest 與其他保存模型


| 檔案 | 已確認類型 | bytes | mtime | SHA-256 |
| --- | --- | --- | --- | --- |
| `gold_ai_mean_rev.pkl` | RandomForestClassifier（靜態 opcode） | 5,502,041 | 2026-05-07T21:30:21.848201+08:00 | 0e7ba10e486e21ef419eec02fe80723b0bee15db71804e818242f6cfc783b05f |
| `gold_ai_model.pkl` | RandomForestClassifier（靜態 opcode） | 215,801 | 2026-05-07T21:27:36.194863+08:00 | dba7d58de1c04aa6e0641569d5568d71cc27054c404b9a4eec6879873cc2c23d |
| `gold_ai_model_v11.pkl` | RandomForestClassifier（靜態 opcode） | 952,601 | 2026-05-07T21:28:01.763596+08:00 | b46a7e952896118b554cf741d6b993bd9b9961d383a062251bdb36faf9e2e658 |
| `gold_hybrid_ai.pkl` | RandomForestClassifier（靜態 opcode） | 8,687,945 | 2026-05-07T21:31:23.527462+08:00 | 1e56ef9c98700f173a6c7e24491b2f34318cbfdb3fe8112466923213e3367a3b |


| 舊模型路徑 | bytes | mtime | JSON objective | feature 數 | tree 數 |
| --- | --- | --- | --- | --- | --- |
| `數據/_archive_20260514/old_models/gemini_v41_10y.json` | 167,511,416 | 2026-05-11T21:46:55.168955+08:00 | multi:softprob | 12 | 3000 |
| `數據/_archive_20260514/old_models/gold_barrier_xgb.json` | 5,339,487 | 2026-05-13T22:52:02.251307+08:00 | multi:softprob | 31 | 1350 |
| `數據/_archive_20260514/old_models/gold_return_xgb.json` | 3,919,225 | 2026-05-13T20:00:15.697954+08:00 | reg:squarederror | 31 | 600 |
| `數據/_archive_20260514/old_models/model_dir_v45.json` | 245,411,291 | 2026-05-11T22:43:11.768045+08:00 | multi:softprob | 13 | 3000 |
| `數據/_archive_20260514/old_models/model_sniper_v45.json` | 7,598,781 | 2026-05-11T22:43:11.860123+08:00 | binary:logistic | 13 | 600 |
| `數據/_archive_20260514/old_models/sniper_v5_dir.json` | 229,356,432 | 2026-05-12T22:21:49.902880+08:00 | multi:softprob | 31 | 3000 |
| `數據/_archive_20260514/old_models/sniper_v5_win.json` | 14,905,619 | 2026-05-12T22:21:50.070837+08:00 | binary:logistic | 31 | 800 |


這些舊檔的 learner／objective／num_feature／num_trees 是從原始 JSON 前後各 150 KB 直接讀取，不靠檔名判定。可見不同監督式版本有 12、13、31 個輸入特徵，以及不同樹數；仍不能由樹數推論訓練次數、耗時或績效。完整標頭觀察見 `_rl_audit/old_model_headers.json`。


大型舊 JSON 已串流掃描 RL 標記，未命中；不是每棵樹的權重都逐節人工解讀。這些成品與 5/11–5/13 的程式／時間互相支持監督式與 RL 並行，但缺原始各次訓練 log，無法補上完整 supervised 訓練次數與耗時。本報告重點統計 PPO 有直接 metadata 的工作階段，不虛增其他模型投入。


### 12.3 Excel 直接檢查

以下筆數是工作表 row（含標題／不含標題均明列），不是完整來回交易數。BUY／SELL／CLOSE 可能分列，不能直接換算勝率。


| 檔案 | bytes | Sheet1 列數 | 可見紀錄時段 | 文件屬性 modified（UTC） | 判讀 |
| --- | --- | --- | --- | --- | --- |
| [Trading_Records.xlsx](_rl_audit/reference/21ccfa80209a_Trading_Records.xlsx) | 7,474 | 47（46 筆資料） | 2026-03-09 09:14:14–2026-03-25 21:03:21 | 2026-03-25T13:03:21Z | 交易紀錄，不能當 2025 Excel 行情 |
| [V8_Trading_Records.xlsx](_rl_audit/reference/fc15fdab1a0e_V8_Trading_Records.xlsx) | 5,871 | 16（15 筆資料） | 2026-03-26 17:00:02–2026-04-01 10:36:26 | 2026-04-01T02:36:26Z | V8 交易紀錄，未見 PPO policy 身分 |


兩份工作簿的欄位、前三列與末列 OOXML、文件屬性及 SHA-256 留於 `_rl_audit/extra_artifacts.json`。原始取得的 2025 Excel 行情、若曾存在的更早 ML Notebook／訓練資料匯出與交易帳戶身分，仍待本人補充。


## 13. 事件總時間線：規則、ML 與 RL 如何交錯


| 時間／證據種類 | 規則／資料／執行線 | 監督式線 | RL 線 | 可說與不可說 |
| --- | --- | --- | --- | --- |
| 2025 起（本人回憶） | 開始取得 Excel 行情 | 用 ML 分析與長期調適 | 未有同年 RL 證據 | 保留回憶，不補造月份 |
| 2025-12-30（本機時間） | GOLD_MICRO 100,000 rows、爬蟲.py | 早期 ML 開始日仍待補 | 無 RL 證據 | 行情 2025/9 起點不是研究起點 |
| 2026/3–4（工作簿／程式時間） | 規則回測、交易 Excel、參數搜尋 | — | — | 不是 PPO 成交 |
| 2026-05-07（RF mtime） | — | 四個 RandomForest 保存物 | — | 只能證保存的模型類型 |
| 2026-05-11–12（模型 mtime） | backtest_v4 | dir／sniper XGB | 5/12 22:23 v1 原型 | ML 與 RL 交錯，不是完全替代 |
| 2026-05-12 23:23（模型 start_time） | 根目錄 21 週期 GOLD# 已存在 | XGB／LGB 31-feature 專家 | T01／R01，4 action | 目前最早保存的 PPO 訓練 |
| 2026-05-13 上午 | — | 續訓前專家也變更 | failed_close、4→3、續訓後 regressed | 有退化痕跡，根因不完整 |
| 2026-05-13 中午／下午 | 退出條件反覆試 | balanced 專家 | supervised shaping、SL 重訓再退化 | 同權重異曲線，不拿最終收益證成功 |
| 2026-05-13 晚間 | 候選 validation／test 與主模型比較 | 同晚 return／barrier 模型 | T08 best=300k、final=503808 | best 與 final 同次訓練 |
| 2026-05-18（Git） | Gemini MT5 原型 | barrier＋meta overlay | RL 舊檔共同進初始快照 | 不是 RL 首次開始日 |
| 2026/6–9（Git／報告） | 交易紀錄、成本、forward、保存流程 | walk-forward、long／regime／expected-R | PPO 原碼複本不等於新訓練 | 後期訓練資料筆數不可倒填 5 月 |
| 2026/11（歷史文件） | 規則、H1、成本機制與假說帳本 | XGB／LSTM 比較與資料治理 | 沒有新 PPO 成品證據 | 不把其他模型或不交易閘門當 RL 演算法 |


## 14. 待本人補充的具體問題

下列問題不阻擋本份文件交付；回答後才能把技術推論改成第一人稱經歷。

1. **2025 年原始 Excel**：第一份檔名、來源、約取得月份、是否有其他電腦／雲端備份；當時第一個 ML 程式和模型是哪個？
2. **第一次想做 RL 的原因**：是交易不出手、平倉／持有難處理、分類準確率與實際 PnL 不一致，還是想試新方法？現有程式只能證明你多做了決策層，不能代替本人動機。
3. **5/12–5/13 中間原碼／對話**：4→3 action、Box 0–1→±inf、balanced-target、supervised reward、take-profit、SL0.2 各次修改前後檔與當時說明。
4. **failed_close 到底怎樣失敗**：模型從不選 close、action 對應錯誤、平倉損益未結算，或其他？最好有 stdout、action counts、交易 CSV。
5. **regressed／flat**：三份位元相同持平圖是真的三次重畫，或保留舊圖？對應模型、專家、資料、exit rule 與交易數是什麼？
6. **候選分數**：R08 30 萬步的 val／test／主模型比較、R09 最終分數、18:53 那組專家後來是否完成 PPO？零 byte log 之外是否有終端截圖？
7. **硬體與時間**：當時 GPU 型號、CPU、是否換 CUDA／Torch、是否曾 OOM／停頓、實際 timer／工作管理員或訓練畫面。不能用現在硬體反推。
8. **是否還有其他 RL 演算法**：DQN、SAC、A2C 或自寫 Q-learning 的程式／雲端 notebook／舊硬碟；目前專案沒有足夠證據。
9. **何時決定降低 PPO 優先度**：目前只看得出同晚 return／barrier 接續，與後來 runner 採監督式策略；缺「正式決定放棄／暫停 RL」的日期與本人敘述。
10. **任何 PPO Demo／實盤嘗試**：需要 policy hash、專家 hash、runner 程式、帳本／版本對應；不能拿早期 Excel 或後來 Gemini 交易當作 PPO 實績。


## 15. 供內部技術分享使用的敘事邊界

以下是可直接採用、但不冒充本人未留下感受的第一人稱技術敘事：

> 我在 2025 年開始取得行情並嘗試分析，這個起點有我的回憶；目前找回的 2025 年末 CSV 與程式也支持那時已經做資料工作。到了 2026 年 5 月，我同時留下 Random Forest、XGBoost、LightGBM 和 PPO 的不同研究線。PPO 不是只換一個模型：我需要自己定義狀態、動作、成本、持倉和獎勵。
>
> 最早找回的 PPO 訓練是在 5 月 12 日晚間。隔天我反覆改四動作與三動作、專家訊號、獎勵和退出條件，也試過續訓。保存的資料裡有標成退化的版本，以及整段資金不變的圖。多訓練一百萬步沒有留下必然更好的證據；最終模型也不一定是驗證最佳的模型。
>
> 同一組權重還出現不同資金曲線，提醒我模型檔本身不夠：專家、資料、退出條件和測試版本都需要一起保存。後來的研究繼續做報酬回歸、barrier、meta overlay、walk-forward、成本和 forward 對帳。這一年多留下的，是不斷把資料、目標、決策、執行和驗證拆清楚的過程，還不能講成已經找到穩定取勝的方法。

不宜用於簡報的說法：「2025 就開始 PPO」、「訓練 13 次」、「200 萬步證明學得更好」、「持平圖證明零交易」、「Torch 有 CUDA 就代表全程 GPU」、「5 月 18 日才開始研究」、「高報酬圖等於策略驗證」、「其他類別出現在函式庫就代表自己研究過」。

若需要呈現數字，優先用可查的 8 個保存工作階段、9 組權重、7,528,448 新增環境步、4 種不同曲線、M1 4,204,595 rows，並在講者備註保留計數與因果限制。


## 附錄 A. 證據索引與可重查位置

路徑均相對 `D:\XM`。程式行號採原始檔 splitlines 計數；ZIP／Excel 使用內部 entry、JSON key 或 worksheet row，不虛構文字行號。Git blob 行號可由保存的純文字抽出檔重查。


| 索引 | 用途 | 原始位置 | SHA-256（目前檔案） |
| --- | --- | --- | --- |
| A01 | 2025 行情分析入口 | [爬蟲.py](_rl_audit/reference/529978daae96_%E7%88%AC%E8%9F%B2.py)，L1–L35 | 529978daae96e8093ef806f7c4d04b1328d8e09068a6f6ad197df7c77261f02a |
| A02 | 規則回測 | [回測.py](_rl_audit/reference/0f19c84b564f_%E5%9B%9E%E6%B8%AC.py)，L1–L70 | 0f19c84b564f1d2331723a3ec2a72a3e2b78e74a6beb547be41fbaf367e82969 |
| A03 | 參數搜尋與彙整 | [chatgpt.py](_rl_audit/reference/c20d8d6fe567_chatgpt.py)，L1–L60 | c20d8d6fe56703df8ae36afd9701cb7b436546e6073ab9ca5ae597465da1c219 |
| A04 | 早期 XGB 回測 | [數據/_archive_20260514/legacy_scripts/backtest_v4.py](_rl_audit/reference/88190c3e27d2_backtest_v4.py)，L190–L260 | 88190c3e27d2a11741024f8017b45c2734565b2ef9f67372c39cc0e27260e5a9 |
| A05 | RL 原型 | [數據/_archive_20260514/legacy_scripts/drl_trading_v1.py](_rl_audit/reference/eed5a1210179_drl_trading_v1.py)，L1–L104 | eed5a121017991f4c7297788e5a38fb86e2d09044d33b11557d0fdd7483e3e99 |
| A06 | v2 設定與資料 | [數據/drl_trading_v2.py](../drl_trading_v2.py)，L15–L157 | b129d90d4a4a02cbf6d77903351ed7c3273af3cb3d4464b6a146aa25153ef767 |
| A07 | v2 專家 | [數據/drl_trading_v2.py](../drl_trading_v2.py)，L160–L207 | b129d90d4a4a02cbf6d77903351ed7c3273af3cb3d4464b6a146aa25153ef767 |
| A08 | v2 env／reward | [數據/drl_trading_v2.py](../drl_trading_v2.py)，L209–L331 | b129d90d4a4a02cbf6d77903351ed7c3273af3cb3d4464b6a146aa25153ef767 |
| A09 | GPU 與主訓練 | [數據/drl_trading_v2.py](../drl_trading_v2.py)，L333–L405 | b129d90d4a4a02cbf6d77903351ed7c3273af3cb3d4464b6a146aa25153ef767 |
| A10 | 候選評估／score | [數據/drl_train_candidate.py](../drl_train_candidate.py)，L65–L176 | 8452fe54921dad32d9af0f77b203b78d67bed765eb4e832f39f2c8ed171fd762 |
| A11 | 驗證／候選訓練 | [數據/drl_train_candidate.py](../drl_train_candidate.py)，L207–L322 | 8452fe54921dad32d9af0f77b203b78d67bed765eb4e832f39f2c8ed171fd762 |
| A12 | PPO 回測 | [數據/drl_backtest.py](../drl_backtest.py)，L147–L285 | e2e508dd17ab16960c455f8de3ec3114dd17e56c562e3bb04b4aefc980984eea |
| A13 | 報酬回歸與 grid | [數據/_archive_20260514/legacy_scripts/return_regressor_strategy.py](_rl_audit/reference/f69fc40bea10_return_regressor_strategy.py)，L144–L269 | f69fc40bea10e371b8b9e8e7041393431345c05218f6e150dbb32fb7e8a5af60 |
| A14 | barrier 標籤 | [數據/barrier_classifier_strategy.py](../barrier_classifier_strategy.py)，L11–L60 | a743d15b90321e4d933e4657abd185922bb280b36ec48612b6f1688afb909174 |
| A15 | 初始 meta／runner 紀錄 | [數據/VERSION_LOG.md](../VERSION_LOG.md)，L3–L79 | b447e5212e4699a8023526eb5623d4526dbe8f2088c57cc9a32ba7e28fcfa2b8 |
| A16 | 8 月 long-model 結果 | `數據/gold_long_recent_walk_forward.json`，L1 | cc670628a7da45eb50b778b4a4a2201c50713002ea7d2cc87e7a99a82231e6af |
| A17 | 8 月報告 FAIL | [數據/gold_long_recent_walk_forward.md](../gold_long_recent_walk_forward.md)，L1–L13 | cb9451e9415a6511d2a914a5c701de771cedde07f772aecc4f555f979e4d0c1d |
| A18 | 後期監督式 LSTM | [數據/lstm_h1_v1.py](../lstm_h1_v1.py)，L41–L74 | 8dbddeab854a6d153d690d2656fd4eb0d0564c1401555d21c9f1568adf137244 |
| A19 | 後期研究審計 | [數據/RESEARCH_ARCHITECTURE_AUDIT_V1.md](../RESEARCH_ARCHITECTURE_AUDIT_V1.md)，L9–L30 | 28d0a03ed647f85120fd1b280f36034883c09f8dee40ecba857d47c5aea0808f |
| A20 | 後期研究紀錄與更正 | [數據/STRATEGY_RESEARCH_2026_11.md](../STRATEGY_RESEARCH_2026_11.md)，L1–L80 | 3c8b783d786c62e8dca138c15143e74b6e4b3d9a43c2e087668b4d8ddbc00cf9 |
| A21 | 研究記憶與資料品質限制 | [數據/RESEARCH_MEMORY.md](../RESEARCH_MEMORY.md)，L210–L230 | 67a1c422390fb4d81908204da94c675edf2ec0901cfcb2ed95fb90930c03a1bb |
| A22 | 研究保存登錄 | [數據/TRAINING_RUNS.md](../TRAINING_RUNS.md)，L1–L50 | e6bbb7023789c9f48c049fde452fefb305da638f36efdae75c0356e71546dc61 |
| A23 | 忽略 archive 的規則 | [數據/.gitignore](../.gitignore)，L27–L27 | f41c46a95a001f494df14ade947f5f49d353609323e54af6afddcece632183a9 |


### A.1 數值與二進位來源位置

- 每個 R 模型：外層 ZIP 的 `data` → num_timesteps／_num_timesteps_at_start／_total_timesteps／start_time／_n_updates／spaces／超參數；`system_info.txt` → 環境；`policy.pth` → 內層 ZIP `data.pkl` 的 state_dict key 與 tensor shape／storage opcode。
- 每個 E 專家：XGB JSON 的 `learner.learner_model_param`／`feature_names`／`objective`／version；LGB 文字前段 `num_class`、`feature_names` 與結尾 parameters。
- Excel：`xl/worksheets/sheet1.xml` 第 1 列 header，資料從第 2 列開始；`docProps/core.xml` 的 created／modified。
- CSV：第 11 節全表；有 header 者資料列 1 對應實體第 2 列，GOLD_MICRO 無 header 則資料列等於檔案列；UTF-16 的換行不可拿單純 byte 換行數取代 csv.reader。
- 圖片：C01–C04 全部原始位置與 hash 見第 10 節；視讀約數均另標示。
- TensorBoard：遞迴清單未找到研究範圍內 `events.out.tfevents*`／其他 tfevents 檔；模型 tensorboard_log 也均為 null。這是搜尋範圍內缺證據，不否定其他磁碟曾存在。


## 附錄 B. PPO 精簡完整 metadata 與權重架構

以下直接摘錄原始 JSON 中與研究史相關的欄位，省去 base64 序列化函式／陣列和函式庫 docstring，避免將內附 A2C 描述誤認為另外的實驗。可由原始 ZIP 重查；不需要載入模型。


### R01 metadata

來源：`數據/_archive_20260514/backups/backup_20260513_091815/gold_ppo_commander.zip`；ZIP SHA `c6e5a4e91ea1ce0b02831624d0a94002018d44be33dbbe036d6002dbc7582906`。

```json
{
  "verbose": 1,
  "num_timesteps": 1003520,
  "_total_timesteps": 1000000,
  "_num_timesteps_at_start": 0,
  "seed": null,
  "start_time": 1778599421432763800,
  "learning_rate": 0.0002,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": -0.0035199999999999676,
  "_stats_window_size": 100,
  "_n_updates": 2450,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.01,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-12T15:23:41.432764+00:00",
  "start_time_plus08": "2026-05-12T23:23:41.432764+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    12,
    23,
    32,
    8
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[0. 0. 0. 0. 0. 0. 0. 0. 0.]",
    "bounded_below": "[ True  True  True  True  True  True  True  True  True]",
    "high": "[1. 1. 1. 1. 1. 1. 1. 1. 1.]",
    "bounded_above": "[ True  True  True  True  True  True  True  True  True]",
    "low_repr": "0.0",
    "high_repr": "1.0",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "4",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 171
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 262
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 352
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 443
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 532
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 622
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 711
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 801
    },
    {
      "name": "action_net.weight",
      "shape": [
        4,
        64
      ],
      "pickle_byte_offset": 875
    },
    {
      "name": "action_net.bias",
      "shape": [
        4
      ],
      "pickle_byte_offset": 950
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1023
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1098
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.5.1+cu121
- GPU Enabled: True
- Numpy: 1.26.4
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


### R02 metadata

來源：`數據/_archive_20260514/backups/backup_failed_close_20260513_095553/gold_ppo_commander.zip`；ZIP SHA `da3e7c4f6421a9011cb92e4d09ba64d832194e6af58db5bc0a94ad27abf55abd`。

```json
{
  "verbose": 1,
  "num_timesteps": 1003520,
  "_total_timesteps": 1000000,
  "_num_timesteps_at_start": 0,
  "seed": null,
  "start_time": 1778635208814680600,
  "learning_rate": 0.0002,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": -0.0035199999999999676,
  "_stats_window_size": 100,
  "_n_updates": 2450,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.01,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-13T01:20:08.814681+00:00",
  "start_time_plus08": "2026-05-13T09:20:08.814681+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    13,
    9,
    47,
    8
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[-inf -inf -inf -inf -inf -inf -inf -inf -inf]",
    "bounded_below": "[False False False False False False False False False]",
    "high": "[inf inf inf inf inf inf inf inf inf]",
    "bounded_above": "[False False False False False False False False False]",
    "low_repr": "-inf",
    "high_repr": "inf",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "4",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 174
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 276
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 377
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 479
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 579
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 680
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 780
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 881
    },
    {
      "name": "action_net.weight",
      "shape": [
        4,
        64
      ],
      "pickle_byte_offset": 966
    },
    {
      "name": "action_net.bias",
      "shape": [
        4
      ],
      "pickle_byte_offset": 1052
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1136
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1222
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.11.0+cu128
- GPU Enabled: True
- Numpy: 2.2.6
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


### R03 metadata

來源：`數據/_archive_20260514/backups/backup_pre_balanced_target_20260513_115908/gold_ppo_commander.zip`；ZIP SHA `06eedf634d48525037cc11c30e5fb66b1e0dd7105a5c08adc3e199156495ec7c`。

```json
{
  "verbose": 1,
  "num_timesteps": 1003520,
  "_total_timesteps": 1000000,
  "_num_timesteps_at_start": 0,
  "seed": null,
  "start_time": 1778637473244389700,
  "learning_rate": 0.0002,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": -0.0035199999999999676,
  "_stats_window_size": 100,
  "_n_updates": 2450,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.01,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-13T01:57:53.244390+00:00",
  "start_time_plus08": "2026-05-13T09:57:53.244390+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    13,
    10,
    25,
    8
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[-inf -inf -inf -inf -inf -inf -inf -inf -inf]",
    "bounded_below": "[False False False False False False False False False]",
    "high": "[inf inf inf inf inf inf inf inf inf]",
    "bounded_above": "[False False False False False False False False False]",
    "low_repr": "-inf",
    "high_repr": "inf",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "3",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 174
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 276
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 377
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 479
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 579
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 680
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 780
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 881
    },
    {
      "name": "action_net.weight",
      "shape": [
        3,
        64
      ],
      "pickle_byte_offset": 965
    },
    {
      "name": "action_net.bias",
      "shape": [
        3
      ],
      "pickle_byte_offset": 1051
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1135
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1221
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.11.0+cu128
- GPU Enabled: True
- Numpy: 2.2.6
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


### R04 metadata

來源：`數據/_archive_20260514/backups/backup_regressed_20260513_114535/gold_ppo_commander.zip`；ZIP SHA `e1db6c5e454a909317b2e596df5afd11a330d2ed0ab78c3bc93e72db3d521b99`。

```json
{
  "verbose": 1,
  "num_timesteps": 2007040,
  "_total_timesteps": 2003520,
  "_num_timesteps_at_start": 1003520,
  "seed": null,
  "start_time": 1778641841837537800,
  "learning_rate": 0.0002,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": -0.0017569078421977302,
  "_stats_window_size": 100,
  "_n_updates": 4900,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.01,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-13T03:10:41.837538+00:00",
  "start_time_plus08": "2026-05-13T11:10:41.837538+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    13,
    11,
    37,
    52
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[-inf -inf -inf -inf -inf -inf -inf -inf -inf]",
    "bounded_below": "[False False False False False False False False False]",
    "high": "[inf inf inf inf inf inf inf inf inf]",
    "bounded_above": "[False False False False False False False False False]",
    "low_repr": "-inf",
    "high_repr": "inf",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "3",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 174
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 276
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 377
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 479
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 579
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 680
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 780
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 881
    },
    {
      "name": "action_net.weight",
      "shape": [
        3,
        64
      ],
      "pickle_byte_offset": 965
    },
    {
      "name": "action_net.bias",
      "shape": [
        3
      ],
      "pickle_byte_offset": 1051
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1135
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1221
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.11.0+cu128
- GPU Enabled: True
- Numpy: 2.2.6
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


### R05 metadata

來源：`數據/_archive_20260514/backups/backup_pre_supervised_reward_20260513_123711/gold_ppo_commander.zip`；ZIP SHA `9b190c7ea9386902cc54b336ee47a0143a0695cf9e2368380d9db733bcc229e1`。

```json
{
  "verbose": 1,
  "num_timesteps": 1003520,
  "_total_timesteps": 1000000,
  "_num_timesteps_at_start": 0,
  "seed": null,
  "start_time": 1778644863001348900,
  "learning_rate": 0.0002,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": -0.0035199999999999676,
  "_stats_window_size": 100,
  "_n_updates": 2450,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.01,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-13T04:01:03.001349+00:00",
  "start_time_plus08": "2026-05-13T12:01:03.001349+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    13,
    12,
    27,
    50
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[-inf -inf -inf -inf -inf -inf -inf -inf -inf]",
    "bounded_below": "[False False False False False False False False False]",
    "high": "[inf inf inf inf inf inf inf inf inf]",
    "bounded_above": "[False False False False False False False False False]",
    "low_repr": "-inf",
    "high_repr": "inf",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "3",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 174
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 276
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 377
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 479
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 579
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 680
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 780
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 881
    },
    {
      "name": "action_net.weight",
      "shape": [
        3,
        64
      ],
      "pickle_byte_offset": 965
    },
    {
      "name": "action_net.bias",
      "shape": [
        3
      ],
      "pickle_byte_offset": 1051
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1135
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1221
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.11.0+cu128
- GPU Enabled: True
- Numpy: 2.2.6
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


### R06 metadata

來源：`數據/_archive_20260514/backups/backup_pre_takeprofit_20260513_131511/gold_ppo_commander.zip`；ZIP SHA `1b528fa7666a7995a99273a1284c894987cd8164ad9f342f36e0a7cc0c6c3852`。

```json
{
  "verbose": 1,
  "num_timesteps": 1003520,
  "_total_timesteps": 1000000,
  "_num_timesteps_at_start": 0,
  "seed": null,
  "start_time": 1778647147592145200,
  "learning_rate": 0.0002,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": -0.0035199999999999676,
  "_stats_window_size": 100,
  "_n_updates": 2450,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.01,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-13T04:39:07.592145+00:00",
  "start_time_plus08": "2026-05-13T12:39:07.592145+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    13,
    13,
    6,
    58
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[-inf -inf -inf -inf -inf -inf -inf -inf -inf]",
    "bounded_below": "[False False False False False False False False False]",
    "high": "[inf inf inf inf inf inf inf inf inf]",
    "bounded_above": "[False False False False False False False False False]",
    "low_repr": "-inf",
    "high_repr": "inf",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "3",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 174
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 276
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 377
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 479
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 579
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 680
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 780
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 881
    },
    {
      "name": "action_net.weight",
      "shape": [
        3,
        64
      ],
      "pickle_byte_offset": 965
    },
    {
      "name": "action_net.bias",
      "shape": [
        3
      ],
      "pickle_byte_offset": 1051
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1135
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1221
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.11.0+cu128
- GPU Enabled: True
- Numpy: 2.2.6
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


### R07 metadata

來源：`數據/_archive_20260514/backups/backup_regressed_sl02train_20260513_145258/gold_ppo_commander.zip`；ZIP SHA `21321c3f9fcfa5ce3540abb9741499871cfa32411ae4edd64574b8ec961689ef`。

```json
{
  "verbose": 1,
  "num_timesteps": 1003520,
  "_total_timesteps": 1000000,
  "_num_timesteps_at_start": 0,
  "seed": null,
  "start_time": 1778653089042873000,
  "learning_rate": 0.0002,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": -0.0035199999999999676,
  "_stats_window_size": 100,
  "_n_updates": 2450,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.01,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-13T06:18:09.042873+00:00",
  "start_time_plus08": "2026-05-13T14:18:09.042873+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    13,
    14,
    45,
    26
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[-inf -inf -inf -inf -inf -inf -inf -inf -inf]",
    "bounded_below": "[False False False False False False False False False]",
    "high": "[inf inf inf inf inf inf inf inf inf]",
    "bounded_above": "[False False False False False False False False False]",
    "low_repr": "-inf",
    "high_repr": "inf",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "3",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 174
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 276
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 377
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 479
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 579
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 680
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 780
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 881
    },
    {
      "name": "action_net.weight",
      "shape": [
        3,
        64
      ],
      "pickle_byte_offset": 965
    },
    {
      "name": "action_net.bias",
      "shape": [
        3
      ],
      "pickle_byte_offset": 1051
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1135
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1221
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.11.0+cu128
- GPU Enabled: True
- Numpy: 2.2.6
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


### R08 metadata

來源：`數據/_archive_20260514/candidate_models/gold_ppo_candidate_best_20260513_185636.zip`；ZIP SHA `a14d1f04e48e69f47c3f2264e548914f5f06cf8eb4ce060574ce6409abb67698`。

```json
{
  "verbose": 0,
  "num_timesteps": 300000,
  "_total_timesteps": 500000,
  "_num_timesteps_at_start": 0,
  "seed": null,
  "start_time": 1778669896001120600,
  "learning_rate": 0.0001,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": 0.401984,
  "_stats_window_size": 100,
  "_n_updates": 730,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.02,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-13T10:58:16.001121+00:00",
  "start_time_plus08": "2026-05-13T18:58:16.001121+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    13,
    19,
    11,
    16
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[-inf -inf -inf -inf -inf -inf -inf -inf -inf]",
    "bounded_below": "[False False False False False False False False False]",
    "high": "[inf inf inf inf inf inf inf inf inf]",
    "bounded_above": "[False False False False False False False False False]",
    "low_repr": "-inf",
    "high_repr": "inf",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "3",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 174
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 276
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 377
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 479
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 579
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 680
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 780
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 881
    },
    {
      "name": "action_net.weight",
      "shape": [
        3,
        64
      ],
      "pickle_byte_offset": 965
    },
    {
      "name": "action_net.bias",
      "shape": [
        3
      ],
      "pickle_byte_offset": 1051
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1135
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1221
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.11.0+cu128
- GPU Enabled: True
- Numpy: 2.2.6
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


### R09 metadata

來源：`數據/_archive_20260514/candidate_models/gold_ppo_candidate_20260513_185636.zip`；ZIP SHA `4417c6cd1f038cc83db8be59972d52397bcd82323dfdf744b18c98a482001735`。

```json
{
  "verbose": 0,
  "num_timesteps": 503808,
  "_total_timesteps": 500000,
  "_num_timesteps_at_start": 0,
  "seed": null,
  "start_time": 1778669896001120600,
  "learning_rate": 0.0001,
  "tensorboard_log": null,
  "_episode_num": 0,
  "use_sde": false,
  "sde_sample_freq": -1,
  "_current_progress_remaining": -0.007616000000000067,
  "_stats_window_size": 100,
  "_n_updates": 1230,
  "n_envs": 1,
  "n_steps": 4096,
  "gamma": 0.99,
  "gae_lambda": 0.95,
  "ent_coef": 0.02,
  "vf_coef": 0.5,
  "max_grad_norm": 0.5,
  "batch_size": 128,
  "n_epochs": 10,
  "clip_range_vf": null,
  "normalize_advantage": true,
  "target_kl": null,
  "policy_kwargs": {},
  "start_time_utc": "2026-05-13T10:58:16.001121+00:00",
  "start_time_plus08": "2026-05-13T18:58:16.001121+08:00",
  "zip_data_time_without_timezone": [
    2026,
    5,
    13,
    19,
    19,
    32
  ],
  "observation_space": {
    ":type:": "<class 'gymnasium.spaces.box.Box'>",
    "dtype": "float32",
    "_shape": [
      9
    ],
    "low": "[-inf -inf -inf -inf -inf -inf -inf -inf -inf]",
    "bounded_below": "[False False False False False False False False False]",
    "high": "[inf inf inf inf inf inf inf inf inf]",
    "bounded_above": "[False False False False False False False False False]",
    "low_repr": "-inf",
    "high_repr": "inf",
    "_np_random": null
  },
  "action_space": {
    ":type:": "<class 'gymnasium.spaces.discrete.Discrete'>",
    "dtype": "int64",
    "n": "3",
    "start": "0",
    "_shape": [],
    "_np_random": null
  },
  "clip_range": {
    ":type:": "<class 'stable_baselines3.common.utils.FloatSchedule'>",
    "value_schedule": "ConstantSchedule(val=0.2)"
  },
  "policy_class": "stable_baselines3.common.policies.ActorCriticPolicy",
  "layers": [
    {
      "name": "mlp_extractor.policy_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 174
    },
    {
      "name": "mlp_extractor.policy_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 276
    },
    {
      "name": "mlp_extractor.policy_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 377
    },
    {
      "name": "mlp_extractor.policy_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 479
    },
    {
      "name": "mlp_extractor.value_net.0.weight",
      "shape": [
        64,
        9
      ],
      "pickle_byte_offset": 579
    },
    {
      "name": "mlp_extractor.value_net.0.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 680
    },
    {
      "name": "mlp_extractor.value_net.2.weight",
      "shape": [
        64,
        64
      ],
      "pickle_byte_offset": 780
    },
    {
      "name": "mlp_extractor.value_net.2.bias",
      "shape": [
        64
      ],
      "pickle_byte_offset": 881
    },
    {
      "name": "action_net.weight",
      "shape": [
        3,
        64
      ],
      "pickle_byte_offset": 965
    },
    {
      "name": "action_net.bias",
      "shape": [
        3
      ],
      "pickle_byte_offset": 1051
    },
    {
      "name": "value_net.weight",
      "shape": [
        1,
        64
      ],
      "pickle_byte_offset": 1135
    },
    {
      "name": "value_net.bias",
      "shape": [
        1
      ],
      "pickle_byte_offset": 1221
    }
  ]
}
```

```text
- OS: Windows-10-10.0.26200-SP0 10.0.26200
- Python: 3.10.0
- Stable-Baselines3: 2.8.0
- PyTorch: 2.11.0+cu128
- GPU Enabled: True
- Numpy: 2.2.6
- Cloudpickle: 3.1.2
- Gymnasium: 1.2.3
```


## 附錄 C. 關鍵 RL 原始碼行號快照

以下為本次只讀取得的原文，行首數字是原始行號，不是可直接執行的訓練腳本。保留原語言註解與程式字面值。這份附錄提供他台電腦／製作簡報時的可編輯參考；**不是要求執行程式**，也不表示每一份早期模型都已與這份較晚原碼唯一配對。


### 數據/_archive_20260514/legacy_scripts/drl_trading_v1.py

SHA-256：`eed5a121017991f4c7297788e5a38fb86e2d09044d33b11557d0fdd7483e3e99`；本機 mtime `2026-05-12T22:23:16.607321+08:00`。

```text
0001 | import gymnasium as gym
0002 | from gymnasium import spaces
0003 | import numpy as np
0004 | import pandas as pd
0005 | from stable_baselines3 import PPO
0006 | from stable_baselines3.common.vec_env import DummyVecEnv
0007 | import xgboost as xgb
0008 | import lightgbm as lgb
0009 | import os
0010 | 
0011 | # ==========================================
0012 | # --- 1. 強化學習交易環境 (The Sandbox) ---
0013 | # ==========================================
0014 | class GoldTradingEnv(gym.Env):
0015 |     def __init__(self, df, features, initial_balance=10000):
0016 |         super(GoldTradingEnv, self).__init__()
0017 |         self.df = df
0018 |         self.features = features
0019 |         self.initial_balance = initial_balance
0020 |         
0021 |         # 動作空間: 0=觀望/持倉, 1=開多, 2=開空, 3=全盤平倉
0022 |         self.action_space = spaces.Discrete(4)
0023 |         
0024 |         # 觀測空間: 特徵數據 + 賬戶狀態 (持倉方向, 浮盈, 餘額比例)
0025 |         self.observation_space = spaces.Box(
0026 |             low=-np.inf, high=np.inf, shape=(len(features) + 3,), dtype=np.float32
0027 |         )
0028 |         
0029 |         self.reset()
0030 | 
0031 |     def reset(self, seed=None, options=None):
0032 |         super().reset(seed=seed)
0033 |         self.balance = self.initial_balance
0034 |         self.position = 0 # 0: None, 1: Long, 2: Short
0035 |         self.entry_price = 0
0036 |         self.current_step = 0
0037 |         self.history = []
0038 |         return self._get_observation(), {}
0039 | 
0040 |     def _get_observation(self):
0041 |         # 獲取當前 K 線特徵
0042 |         feat = self.df.iloc[self.current_step][self.features].values.astype(np.float32)
0043 |         # 加上賬戶狀態
0044 |         pos_info = np.array([
0045 |             self.position, 
0046 |             (self.df.iloc[self.current_step]['CLOSE'] - self.entry_price) / (self.entry_price + 1e-6) if self.position != 0 else 0,
0047 |             self.balance / self.initial_balance
0048 |         ], dtype=np.float32)
0049 |         return np.concatenate([feat, pos_info])
0050 | 
0051 |     def step(self, action):
0052 |         curr_price = self.df.iloc[self.current_step]['CLOSE']
0053 |         reward = 0
0054 |         done = False
0055 |         
0056 |         # 執行動作
0057 |         if action == 1 and self.position == 0: # Open Long
0058 |             self.position = 1
0059 |             self.entry_price = curr_price
0060 |         elif action == 2 and self.position == 0: # Open Short
0061 |             self.position = 2
0062 |             self.entry_price = curr_price
0063 |         elif action == 3 and self.position != 0: # Close Position
0064 |             pnl = (curr_price - self.entry_price) if self.position == 1 else (self.entry_price - curr_price)
0065 |             # 簡單模擬盈虧
0066 |             self.balance += pnl * 100 # 假設 1 手
0067 |             reward = pnl # 獎勵函數暫定為利潤
0068 |             self.position = 0
0069 |             self.entry_price = 0
0070 |             
0071 |         self.current_step += 1
0072 |         if self.current_step >= len(self.df) - 1:
0073 |             done = True
0074 |             
0075 |         # 懲罰機制：如果餘額歸零則結束
0076 |         if self.balance <= 0:
0077 |             reward = -100
0078 |             done = True
0079 |             
0080 |         obs = self._get_observation()
0081 |         return obs, reward, done, False, {}
0082 | 
0083 | # ==========================================
0084 | # --- 2. 堆疊整合專家 (The Experts) ---
0085 | # ==========================================
0086 | def train_experts(train_df, features):
0087 |     print("🧠 Training Expert Ensemble (XGBoost + LightGBM)...")
0088 |     
0089 |     # XGBoost 專家
0090 |     model_xgb = xgb.XGBClassifier(tree_method='hist', device='cuda')
0091 |     model_xgb.fit(train_df[features], train_df['TARGET'])
0092 |     
0093 |     # LightGBM 專家
0094 |     model_lgb = lgb.LGBMClassifier(device='gpu')
0095 |     model_lgb.fit(train_df[features], train_df['TARGET'])
0096 |     
0097 |     return model_xgb, model_lgb
0098 | 
0099 | # ==========================================
0100 | # --- 3. 主訓練流程 ---
0101 | # ==========================================
0102 | # 這裡僅展示架構，完整的集成需要將專家預測值餵給 Env
0103 | print("🚀 Ensemble-DRL Architecture Initialized.")
0104 | print("Next steps: 1. Generate Expert Predictions. 2. Start PPO Training on GPU.")
```


### 數據/drl_trading_v2.py

SHA-256：`b129d90d4a4a02cbf6d77903351ed7c3273af3cb3d4464b6a146aa25153ef767`；本機 mtime `2026-05-13T18:56:22.839212+08:00`。

```text
0001 | import os
0002 | 
0003 | os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))
0004 | 
0005 | import gymnasium as gym
0006 | import lightgbm as lgb
0007 | import numpy as np
0008 | import pandas as pd
0009 | import torch
0010 | import xgboost as xgb
0011 | from gymnasium import spaces
0012 | from stable_baselines3 import PPO
0013 | from stable_baselines3.common.vec_env import DummyVecEnv
0014 | 
0015 | DATA_DIR = r"D:\XM\數據"
0016 | INITIAL_BALANCE = 10000
0017 | SPREAD_POINTS = 30
0018 | LABEL_LOOKAHEAD = 90
0019 | TARGET_ATR_MULT = 4.0
0020 | EXPERT_TRAIN_END_RATIO = 0.70
0021 | RL_TRAIN_END_RATIO = 0.85
0022 | MAX_HOLD_TICKS = 240
0023 | STOP_LOSS_PRICE = -0.2
0024 | TAKE_PROFIT_PRICE = None
0025 | PPO_MODEL_PATH = "gold_ppo_commander"
0026 | CONTINUE_EXISTING_PPO = False
0027 | ADDITIONAL_TIMESTEPS = 1_000_000
0028 | ENTRY_SIGNAL_THRESHOLD = 0.40
0029 | ENTRY_EDGE_THRESHOLD = 0.03
0030 | IDLE_PENALTY = 0.001
0031 | MISSED_SIGNAL_PENALTY = 0.20
0032 | ENTRY_BONUS = 0.15
0033 | TARGET_ENTRY_BONUS = 0.12
0034 | TARGET_WAIT_PENALTY = 0.08
0035 | TARGET_WRONG_PENALTY = 0.12
0036 | WRONG_DIRECTION_PENALTY = 0.08
0037 | INVALID_ACTION_PENALTY = 0.03
0038 | OPEN_ACTION_COST = 0.002
0039 | PRICE_CHANGE_REWARD_SCALE = 1.0
0040 | HOLD_TIME_PENALTY = 0.001
0041 | HOLD_TIME_POWER = 0.7
0042 | 
0043 | BASE_FEATURES = [
0044 |     "M1_RSI",
0045 |     "ATR",
0046 |     "MACD_HIST",
0047 |     "BB_WIDTH",
0048 |     "BIAS_20",
0049 |     "BODY_PCT",
0050 |     "ROC_5",
0051 |     "VOLA_RATIO",
0052 |     "HOUR_SIN",
0053 |     "HOUR_COS",
0054 |     "DAY_OF_WEEK",
0055 | ]
0056 | 
0057 | 
0058 | def add_indicators(df):
0059 |     df = df.copy()
0060 |     high_low = df["HIGH"] - df["LOW"]
0061 |     tr = pd.concat(
0062 |         [
0063 |             high_low,
0064 |             np.abs(df["HIGH"] - df["CLOSE"].shift()),
0065 |             np.abs(df["LOW"] - df["CLOSE"].shift()),
0066 |         ],
0067 |         axis=1,
0068 |     ).max(axis=1)
0069 |     df["ATR"] = tr.rolling(14).mean()
0070 |     df["HOUR_SIN"] = np.sin(2 * np.pi * df["TIME_DT"].dt.hour / 24)
0071 |     df["HOUR_COS"] = np.cos(2 * np.pi * df["TIME_DT"].dt.hour / 24)
0072 |     df["DAY_OF_WEEK"] = df["TIME_DT"].dt.dayofweek / 7.0
0073 | 
0074 |     ema12 = df["CLOSE"].ewm(span=12, adjust=False).mean()
0075 |     ema26 = df["CLOSE"].ewm(span=26, adjust=False).mean()
0076 |     macd = ema12 - ema26
0077 |     df["MACD_HIST"] = macd - macd.ewm(span=9, adjust=False).mean()
0078 | 
0079 |     ma20 = df["CLOSE"].rolling(20).mean()
0080 |     df["BB_WIDTH"] = (df["CLOSE"].rolling(20).std() * 4) / (ma20 + 1e-6)
0081 |     df["BIAS_20"] = (df["CLOSE"] - ma20) / (ma20 + 1e-6)
0082 |     df["ROC_5"] = df["CLOSE"].pct_change(5)
0083 |     candle_range = df["HIGH"] - df["LOW"] + 1e-6
0084 |     df["BODY_PCT"] = np.abs(df["CLOSE"] - df["OPEN"]) / candle_range
0085 |     return df
0086 | 
0087 | 
0088 | def load_and_prepare_data():
0089 |     all_files = sorted(
0090 |         f for f in os.listdir(DATA_DIR) if f.startswith("GOLD#_") and f.endswith(".csv")
0091 |     )
0092 |     data_dict = {}
0093 | 
0094 |     for filename in all_files:
0095 |         tf_name = filename.split("_")[1]
0096 |         path = os.path.join(DATA_DIR, filename)
0097 |         try:
0098 |             df = pd.read_csv(path, sep=None, engine="python")
0099 |         except Exception as exc:
0100 |             print(f"Skipped {filename}: {exc}")
0101 |             continue
0102 | 
0103 |         df.columns = [c.replace("<", "").replace(">", "").upper() for c in df.columns]
0104 |         if "DATE" in df.columns and "TIME" in df.columns:
0105 |             df["TIME_DT"] = pd.to_datetime(df["DATE"] + " " + df["TIME"])
0106 |         elif "DATE" in df.columns:
0107 |             df["TIME_DT"] = pd.to_datetime(df["DATE"])
0108 |         else:
0109 |             continue
0110 | 
0111 |         data_dict[tf_name] = df.sort_values("TIME_DT")
0112 |         print(f"Loaded {tf_name}")
0113 | 
0114 |     if "M1" not in data_dict:
0115 |         raise FileNotFoundError("M1 data file was not found.")
0116 | 
0117 |     m1 = add_indicators(data_dict["M1"])
0118 |     diff = m1["CLOSE"].diff()
0119 |     gain = diff.where(diff > 0, 0).rolling(14).mean()
0120 |     loss = (-diff.where(diff < 0, 0)).rolling(14).mean()
0121 |     m1["M1_RSI"] = 100 - (100 / (1 + (gain / (loss + 1e-6))))
0122 |     m1["VOLA_MA"] = m1["ATR"].rolling(240).mean()
0123 |     m1["VOLA_RATIO"] = m1["ATR"] / (m1["VOLA_MA"] + 1e-6)
0124 | 
0125 |     df = m1.sort_values("TIME_DT")
0126 |     mtf_features = []
0127 |     for tf_name, tdf in data_dict.items():
0128 |         if tf_name == "M1":
0129 |             continue
0130 |         tdf = add_indicators(tdf)
0131 |         trend_col = f"{tf_name}_TREND"
0132 |         tdf[trend_col] = np.where(tdf["CLOSE"] > tdf["CLOSE"].rolling(20).mean(), 1, -1)
0133 |         tdf[trend_col] = tdf[trend_col].shift(1)
0134 |         df = pd.merge_asof(df, tdf[["TIME_DT", trend_col]], on="TIME_DT")
0135 |         mtf_features.append(trend_col)
0136 | 
0137 |     full_features = BASE_FEATURES + mtf_features
0138 |     df[full_features] = df[full_features].shift(1)
0139 | 
0140 |     prices = df["CLOSE"].values
0141 |     atrs = df["ATR"].values
0142 |     target = np.zeros(len(df))
0143 |     for offset in range(1, LABEL_LOOKAHEAD + 1):
0144 |         future = df["CLOSE"].shift(-offset).values
0145 |         mask = target == 0
0146 |         target[mask & (future - prices > (TARGET_ATR_MULT * atrs))] = 1
0147 |         target[mask & (future - prices < (-TARGET_ATR_MULT * atrs))] = 2
0148 |     df["TARGET"] = target.astype(int)
0149 | 
0150 |     return df.dropna(subset=full_features + ["TARGET"]), full_features
0151 | 
0152 | 
0153 | class Experts:
0154 |     def __init__(self, features, device="cuda"):
0155 |         self.features = features
0156 |         self.device = device
0157 |         xgb_device = "cuda" if device == "cuda" else "cpu"
0158 |         lgb_device = "gpu" if device == "cuda" else "cpu"
0159 |         self.xgb = xgb.XGBClassifier(
0160 |             tree_method="hist",
0161 |             device=xgb_device,
0162 |             n_estimators=500,
0163 |             random_state=42,
0164 |         )
0165 |         self.lgb = lgb.LGBMClassifier(
0166 |             device=lgb_device,
0167 |             n_estimators=500,
0168 |             random_state=42,
0169 |         )
0170 | 
0171 |     @staticmethod
0172 |     def _align_probs(model, probs):
0173 |         aligned = np.zeros((len(probs), 3), dtype=np.float32)
0174 |         for idx, cls in enumerate(model.classes_):
0175 |             aligned[:, int(cls)] = probs[:, idx]
0176 |         return aligned
0177 | 
0178 |     def train(self, df):
0179 |         print(f"Training Experts on {self.device.upper()}...")
0180 |         counts = df["TARGET"].value_counts()
0181 |         class_weights = {
0182 |             cls: len(df) / (len(counts) * count)
0183 |             for cls, count in counts.items()
0184 |         }
0185 |         sample_weight = df["TARGET"].map(class_weights).to_numpy()
0186 |         self.xgb.fit(df[self.features], df["TARGET"], sample_weight=sample_weight)
0187 |         self.lgb.fit(df[self.features], df["TARGET"], sample_weight=sample_weight)
0188 | 
0189 |     def predict_probs(self, df):
0190 |         p_xgb = self._align_probs(self.xgb, self.xgb.predict_proba(df[self.features]))
0191 |         p_lgb = self._align_probs(self.lgb, self.lgb.predict_proba(df[self.features]))
0192 |         return np.hstack([p_xgb, p_lgb])
0193 | 
0194 |     def save(self, prefix):
0195 |         self.xgb.save_model(f"{prefix}_xgb.json")
0196 |         self.lgb.booster_.save_model(f"{prefix}_lgb.txt")
0197 |         print(f"Experts saved as {prefix}_xgb.json and {prefix}_lgb.txt")
0198 | 
0199 | 
0200 | class GoldDRLEnv(gym.Env):
0201 |     def __init__(self, df, expert_probs):
0202 |         super().__init__()
0203 |         self.df = df
0204 |         self.expert_probs = expert_probs
0205 |         self.max_hold_ticks = MAX_HOLD_TICKS
0206 |         self.action_space = spaces.Discrete(3)
0207 |         self.observation_space = spaces.Box(
0208 |             low=-np.inf,
0209 |             high=np.inf,
0210 |             shape=(9,),
0211 |             dtype=np.float32,
0212 |         )
0213 |         self.reset()
0214 | 
0215 |     def reset(self, seed=None, options=None):
0216 |         super().reset(seed=seed)
0217 |         self.balance = INITIAL_BALANCE
0218 |         self.position = 0
0219 |         self.entry_price = 0
0220 |         self.hold_ticks = 0
0221 |         self.current_step = 0
0222 |         return self._get_obs(), {}
0223 | 
0224 |     def _get_obs(self):
0225 |         probs = self.expert_probs[self.current_step].astype(np.float32)
0226 |         curr_price = self.df.iloc[self.current_step]["CLOSE"]
0227 |         floating_return = (
0228 |             (curr_price - self.entry_price) / (self.entry_price + 1e-6)
0229 |             if self.position != 0
0230 |             else 0
0231 |         )
0232 |         state = np.array(
0233 |             [
0234 |                 self.position / 2.0,
0235 |                 floating_return,
0236 |                 min(self.balance / INITIAL_BALANCE, 2.0),
0237 |             ],
0238 |             dtype=np.float32,
0239 |         )
0240 |         return np.concatenate([probs, state])
0241 | 
0242 |     def _expert_signal(self):
0243 |         probs = self.expert_probs[self.current_step]
0244 |         buy_prob = float((probs[1] + probs[4]) / 2.0)
0245 |         sell_prob = float((probs[2] + probs[5]) / 2.0)
0246 |         edge = abs(buy_prob - sell_prob)
0247 |         if buy_prob >= sell_prob:
0248 |             return 1, buy_prob, edge
0249 |         return 2, sell_prob, edge
0250 | 
0251 |     def _close_position(self, curr_price):
0252 |         pnl = (
0253 |             curr_price - self.entry_price
0254 |             if self.position == 1
0255 |             else self.entry_price - curr_price
0256 |         )
0257 |         trade_reward = (pnl * 100) - (SPREAD_POINTS * 0.01 * 100)
0258 |         self.balance += trade_reward
0259 |         self.position = 0
0260 |         self.entry_price = 0
0261 |         self.hold_ticks = 0
0262 |         return trade_reward
0263 | 
0264 |     def step(self, action):
0265 |         curr_price = self.df.iloc[self.current_step]["CLOSE"]
0266 |         reward = 0.0
0267 |         signal_action, signal_conf, signal_edge = self._expert_signal()
0268 |         target_action = int(self.df.iloc[self.current_step].get("TARGET", 0))
0269 | 
0270 |         if self.position == 0:
0271 |             if action == 0:
0272 |                 reward -= IDLE_PENALTY
0273 |                 if signal_conf >= ENTRY_SIGNAL_THRESHOLD and signal_edge >= ENTRY_EDGE_THRESHOLD:
0274 |                     reward -= MISSED_SIGNAL_PENALTY * signal_conf
0275 |                 if target_action in (1, 2):
0276 |                     reward -= TARGET_WAIT_PENALTY
0277 |             elif action in (1, 2):
0278 |                 self.position = action
0279 |                 self.entry_price = curr_price
0280 |                 self.hold_ticks = 0
0281 |                 reward -= OPEN_ACTION_COST
0282 |                 if signal_conf >= ENTRY_SIGNAL_THRESHOLD and signal_edge >= ENTRY_EDGE_THRESHOLD:
0283 |                     if action == signal_action:
0284 |                         reward += ENTRY_BONUS * signal_conf
0285 |                     else:
0286 |                         reward -= WRONG_DIRECTION_PENALTY * signal_conf
0287 |                 if target_action in (1, 2):
0288 |                     if action == target_action:
0289 |                         reward += TARGET_ENTRY_BONUS
0290 |                     else:
0291 |                         reward -= TARGET_WRONG_PENALTY
0292 |                 else:
0293 |                     reward -= OPEN_ACTION_COST
0294 |         else:
0295 |             if action == 0:
0296 |                 trade_reward = self._close_position(curr_price)
0297 |                 reward += trade_reward / 10.0
0298 |             elif action != self.position:
0299 |                 reward -= INVALID_ACTION_PENALTY
0300 | 
0301 |         if self.position != 0:
0302 |             self.hold_ticks += 1
0303 |             prev_price = (
0304 |                 curr_price
0305 |                 if self.current_step == 0
0306 |                 else self.df.iloc[self.current_step - 1]["CLOSE"]
0307 |             )
0308 |             price_change = (
0309 |                 curr_price - prev_price
0310 |                 if self.position == 1
0311 |                 else prev_price - curr_price
0312 |             )
0313 |             reward += price_change * PRICE_CHANGE_REWARD_SCALE
0314 |             reward -= HOLD_TIME_PENALTY * (self.hold_ticks ** HOLD_TIME_POWER)
0315 | 
0316 |             float_pnl = (
0317 |                 curr_price - self.entry_price
0318 |                 if self.position == 1
0319 |                 else self.entry_price - curr_price
0320 |             )
0321 |             if (
0322 |                 self.hold_ticks > self.max_hold_ticks
0323 |                 or float_pnl < STOP_LOSS_PRICE
0324 |                 or (TAKE_PROFIT_PRICE is not None and float_pnl > TAKE_PROFIT_PRICE)
0325 |             ):
0326 |                 trade_reward = self._close_position(curr_price)
0327 |                 reward += (trade_reward / 10.0) - 1.0
0328 | 
0329 |         self.current_step += 1
0330 |         done = (self.current_step >= len(self.df) - 1) or (
0331 |             self.balance <= INITIAL_BALANCE * 0.7
0332 |         )
0333 | 
0334 |         return self._get_obs(), reward, done, False, {}
0335 | 
0336 | 
0337 | def check_gpu():
0338 |     print("Checking GPU Status...")
0339 |     if not torch.cuda.is_available():
0340 |         print("Torch CUDA is not available. Falling back to CPU.")
0341 |         print(
0342 |             "Recommended install: python -m pip install torch torchvision torchaudio "
0343 |             "--index-url https://download.pytorch.org/whl/cu128"
0344 |         )
0345 |         return "cpu"
0346 |     try:
0347 |         test = torch.randn(32, 32, device="cuda")
0348 |         _ = test @ test
0349 |         torch.cuda.synchronize()
0350 |         print(f"Using GPU: {torch.cuda.get_device_name(0)}")
0351 |         return "cuda"
0352 |     except RuntimeError as exc:
0353 |         print(f"CUDA is visible but failed a tensor test: {exc}")
0354 |         return "cpu"
0355 | 
0356 | 
0357 | if __name__ == "__main__":
0358 |     train_device = check_gpu()
0359 | 
0360 |     print("Preparing Data & Engineering Features...")
0361 |     df, full_features = load_and_prepare_data()
0362 | 
0363 |     expert_split = int(len(df) * EXPERT_TRAIN_END_RATIO)
0364 |     rl_split_end = int(len(df) * RL_TRAIN_END_RATIO)
0365 | 
0366 |     train_experts_df = df.iloc[: max(0, expert_split - LABEL_LOOKAHEAD)].copy()
0367 |     rl_train_df = df.iloc[expert_split:rl_split_end].copy().reset_index(drop=True)
0368 |     print(
0369 |         f"Expert rows: {len(train_experts_df):,} | "
0370 |         f"RL rows: {len(rl_train_df):,} | "
0371 |         f"Test reserved: {len(df) - rl_split_end:,}"
0372 |     )
0373 | 
0374 |     exp = Experts(full_features, device=train_device)
0375 |     exp.train(train_experts_df)
0376 |     exp.save("gold_mtf")
0377 | 
0378 |     print("Generating Expert Signals for RL Agent...")
0379 |     expert_signals = exp.predict_probs(rl_train_df)
0380 | 
0381 |     print(f"Training DRL Agent (PPO) - Sniper Mode ({train_device.upper()} Mode)...")
0382 |     env = DummyVecEnv([lambda: GoldDRLEnv(rl_train_df, expert_signals)])
0383 |     if CONTINUE_EXISTING_PPO and os.path.exists(f"{PPO_MODEL_PATH}.zip"):
0384 |         print(f"Continuing PPO training from {PPO_MODEL_PATH}.zip...")
0385 |         model = PPO.load(PPO_MODEL_PATH, env=env, device=train_device)
0386 |         reset_num_timesteps = False
0387 |     else:
0388 |         print("Starting a new PPO model...")
0389 |         model = PPO(
0390 |             "MlpPolicy",
0391 |             env,
0392 |             verbose=1,
0393 |             device=train_device,
0394 |             learning_rate=2e-4,
0395 |             n_steps=4096,
0396 |             batch_size=128,
0397 |             ent_coef=0.01,
0398 |         )
0399 |         reset_num_timesteps = True
0400 | 
0401 |     print(f"Sniper Training Started. Additional steps: {ADDITIONAL_TIMESTEPS:,}")
0402 |     model.learn(total_timesteps=ADDITIONAL_TIMESTEPS, reset_num_timesteps=reset_num_timesteps)
0403 | 
0404 |     model.save(PPO_MODEL_PATH)
0405 |     print("Sniper Model (Experts + Commander) Saved!")
```


### 數據/drl_train_candidate.py

SHA-256：`8452fe54921dad32d9af0f77b203b78d67bed765eb4e832f39f2c8ed171fd762`；本機 mtime `2026-05-17T00:30:06.455669+08:00`。

```text
0001 | import os
0002 | import shutil
0003 | from datetime import datetime
0004 | 
0005 | os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))
0006 | 
0007 | import lightgbm as lgb
0008 | import numpy as np
0009 | import pandas as pd
0010 | import torch
0011 | import xgboost as xgb
0012 | from stable_baselines3 import PPO
0013 | from stable_baselines3.common.callbacks import BaseCallback
0014 | from stable_baselines3.common.vec_env import DummyVecEnv
0015 | 
0016 | from drl_trading_v2 import (
0017 |     EXPERT_TRAIN_END_RATIO,
0018 |     INITIAL_BALANCE,
0019 |     LABEL_LOOKAHEAD,
0020 |     MAX_HOLD_TICKS,
0021 |     PPO_MODEL_PATH,
0022 |     STOP_LOSS_PRICE,
0023 |     Experts,
0024 |     GoldDRLEnv,
0025 |     check_gpu,
0026 |     load_and_prepare_data,
0027 | )
0028 | 
0029 | RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S")
0030 | CANDIDATE_PREFIX = f"gold_mtf_candidate_{RUN_ID}"
0031 | CANDIDATE_MODEL = f"gold_ppo_candidate_{RUN_ID}"
0032 | BEST_CANDIDATE_MODEL = f"gold_ppo_candidate_best_{RUN_ID}"
0033 | CURRENT_EXPERT_PREFIX = "gold_mtf"
0034 | TOTAL_TIMESTEPS = 500_000
0035 | EVAL_FREQ = 100_000
0036 | VAL_START_RATIO = 0.80
0037 | VAL_END_RATIO = 0.85
0038 | MIN_VAL_TRADES = 3
0039 | AUTO_PROMOTE = False
0040 | 
0041 | 
0042 | def close_position(balance, position, entry_price, curr_price, spread_points=30):
0043 |     pnl = curr_price - entry_price if position == 1 else entry_price - curr_price
0044 |     trade_reward = (pnl * 100) - (spread_points * 0.01 * 100)
0045 |     return balance + trade_reward, trade_reward
0046 | 
0047 | 
0048 | class SavedExperts:
0049 |     def __init__(self, features):
0050 |         self.features = features
0051 |         self.xgb = xgb.Booster()
0052 |         self.lgb = None
0053 | 
0054 |     def load(self, prefix):
0055 |         self.xgb.load_model(f"{prefix}_xgb.json")
0056 |         self.xgb.set_param({"device": "cpu"})
0057 |         self.lgb = lgb.Booster(model_file=f"{prefix}_lgb.txt")
0058 | 
0059 |     def predict_probs(self, df):
0060 |         dmatrix = xgb.DMatrix(df[self.features])
0061 |         p_xgb = np.asarray(self.xgb.predict(dmatrix), dtype=np.float32)
0062 |         p_lgb = np.asarray(self.lgb.predict(df[self.features]), dtype=np.float32)
0063 |         return np.hstack([p_xgb, p_lgb])
0064 | 
0065 | 
0066 | def simulate_policy(
0067 |     model,
0068 |     df,
0069 |     expert_probs,
0070 |     stop_loss=STOP_LOSS_PRICE,
0071 |     max_hold_ticks=MAX_HOLD_TICKS,
0072 | ):
0073 |     balance = INITIAL_BALANCE
0074 |     balance_history = [balance]
0075 |     position = 0
0076 |     entry_price = 0.0
0077 |     hold_ticks = 0
0078 |     trades = 0
0079 |     wins = 0
0080 |     rewards = []
0081 |     actions = {0: 0, 1: 0, 2: 0}
0082 |     forced_exits = 0
0083 |     stop_loss_exits = 0
0084 |     timeout_exits = 0
0085 | 
0086 |     prices = df["CLOSE"].to_numpy()
0087 |     for i, curr_price in enumerate(prices):
0088 |         probs = expert_probs[i].astype(np.float32)
0089 |         state = np.array(
0090 |             [
0091 |                 position / 2.0,
0092 |                 (curr_price - entry_price) / (entry_price + 1e-6) if position else 0,
0093 |                 min(balance / INITIAL_BALANCE, 2.0),
0094 |             ],
0095 |             dtype=np.float32,
0096 |         )
0097 |         action, _ = model.predict(np.concatenate([probs, state]), deterministic=True)
0098 |         action = int(np.asarray(action).item())
0099 |         actions[action] += 1
0100 | 
0101 |         if position == 0:
0102 |             if action in (1, 2):
0103 |                 position = action
0104 |                 entry_price = curr_price
0105 |                 hold_ticks = 0
0106 |         elif action == 0:
0107 |             balance, reward = close_position(balance, position, entry_price, curr_price)
0108 |             rewards.append(reward)
0109 |             trades += 1
0110 |             wins += int(reward > 0)
0111 |             position = 0
0112 |             entry_price = 0.0
0113 |             hold_ticks = 0
0114 | 
0115 |         if position:
0116 |             hold_ticks += 1
0117 |             float_pnl = curr_price - entry_price if position == 1 else entry_price - curr_price
0118 |             exit_reason = None
0119 |             if float_pnl < stop_loss:
0120 |                 exit_reason = "stop_loss"
0121 |             elif hold_ticks > max_hold_ticks:
0122 |                 exit_reason = "timeout"
0123 | 
0124 |             if exit_reason is not None:
0125 |                 balance, reward = close_position(balance, position, entry_price, curr_price)
0126 |                 rewards.append(reward)
0127 |                 trades += 1
0128 |                 wins += int(reward > 0)
0129 |                 forced_exits += 1
0130 |                 stop_loss_exits += int(exit_reason == "stop_loss")
0131 |                 timeout_exits += int(exit_reason == "timeout")
0132 |                 position = 0
0133 |                 entry_price = 0.0
0134 |                 hold_ticks = 0
0135 | 
0136 |         balance_history.append(balance)
0137 | 
0138 |     if position:
0139 |         balance, reward = close_position(balance, position, entry_price, prices[-1])
0140 |         rewards.append(reward)
0141 |         trades += 1
0142 |         wins += int(reward > 0)
0143 |         forced_exits += 1
0144 |         balance_history[-1] = balance
0145 | 
0146 |     equity = np.asarray(balance_history, dtype=np.float64)
0147 |     drawdown = equity - np.maximum.accumulate(equity)
0148 |     max_drawdown = float(drawdown.min())
0149 |     pnl = float(balance - INITIAL_BALANCE)
0150 |     roi = pnl / INITIAL_BALANCE
0151 |     win_rate = wins / trades if trades else 0.0
0152 |     avg_trade = float(np.mean(rewards)) if rewards else 0.0
0153 |     median_trade = float(np.median(rewards)) if rewards else 0.0
0154 | 
0155 |     # Penalize no-trade policies and heavy drawdown. This is validation scoring,
0156 |     # not a claim of live profitability.
0157 |     trade_penalty = 3000.0 if trades < MIN_VAL_TRADES else 0.0
0158 |     score = pnl + (0.5 * max_drawdown) - trade_penalty
0159 |     return {
0160 |         "balance": balance,
0161 |         "roi": roi,
0162 |         "pnl": pnl,
0163 |         "trades": trades,
0164 |         "win_rate": win_rate,
0165 |         "max_drawdown": max_drawdown,
0166 |         "avg_trade": avg_trade,
0167 |         "median_trade": median_trade,
0168 |         "forced_exits": forced_exits,
0169 |         "stop_loss_exits": stop_loss_exits,
0170 |         "timeout_exits": timeout_exits,
0171 |         "actions": actions,
0172 |         "score": score,
0173 |     }
0174 | 
0175 | 
0176 | def format_stats(name, stats):
0177 |     profit_factor = stats.get("profit_factor")
0178 |     if profit_factor is None:
0179 |         pf_text = "n/a"
0180 |     elif np.isinf(profit_factor):
0181 |         pf_text = "inf"
0182 |     else:
0183 |         pf_text = f"{profit_factor:.2f}"
0184 |     dd_pct = stats.get("max_drawdown_pct")
0185 |     dd_pct_text = f", dd_pct={dd_pct:.2%}" if dd_pct is not None else ""
0186 |     risk_text = (
0187 |         f"pf={pf_text}, sharpe_like={stats.get('sharpe_like', 0.0):.2f}, "
0188 |         f"max_loss_streak={stats.get('max_consecutive_losses', 0)}"
0189 |         if "profit_factor" in stats
0190 |         else ""
0191 |     )
0192 |     risk_text = f"{risk_text}, " if risk_text else ""
0193 |     return (
0194 |         f"{name}: score={stats['score']:.2f}, roi={stats['roi']:.2%}, "
0195 |         f"pnl={stats['pnl']:.2f}, trades={stats['trades']}, "
0196 |         f"win={stats['win_rate']:.2%}, dd={stats['max_drawdown']:.2f}"
0197 |         f"{dd_pct_text}, "
0198 |         f"avg/med={stats['avg_trade']:.2f}/{stats['median_trade']:.2f}, "
0199 |         f"{risk_text}"
0200 |         f"forced={stats['forced_exits']} "
0201 |         f"(SL={stats['stop_loss_exits']}, timeout={stats['timeout_exits']}), "
0202 |         f"actions={stats['actions']}"
0203 |     )
0204 | 
0205 | 
0206 | class ValidationCallback(BaseCallback):
0207 |     def __init__(self, val_df, val_probs, save_path, eval_freq=EVAL_FREQ):
0208 |         super().__init__()
0209 |         self.val_df = val_df
0210 |         self.val_probs = val_probs
0211 |         self.save_path = save_path
0212 |         self.eval_freq = eval_freq
0213 |         self.best_score = -np.inf
0214 |         self.best_stats = None
0215 | 
0216 |     def _on_step(self):
0217 |         if self.num_timesteps % self.eval_freq != 0:
0218 |             return True
0219 |         stats = simulate_policy(self.model, self.val_df, self.val_probs)
0220 |         print(
0221 |             "[validation] "
0222 |             f"steps={self.num_timesteps:,} score={stats['score']:.2f} "
0223 |             f"roi={stats['roi']:.2%} trades={stats['trades']} "
0224 |             f"dd={stats['max_drawdown']:.2f} actions={stats['actions']}"
0225 |         )
0226 |         if stats["score"] > self.best_score:
0227 |             self.best_score = stats["score"]
0228 |             self.best_stats = stats
0229 |             self.model.save(self.save_path)
0230 |             print(f"[validation] saved new best candidate: {self.save_path}.zip")
0231 |         return True
0232 | 
0233 | 
0234 | def main():
0235 |     train_device = check_gpu()
0236 |     df, features = load_and_prepare_data()
0237 | 
0238 |     expert_split = int(len(df) * EXPERT_TRAIN_END_RATIO)
0239 |     val_start = int(len(df) * VAL_START_RATIO)
0240 |     val_end = int(len(df) * VAL_END_RATIO)
0241 | 
0242 |     train_experts_df = df.iloc[: max(0, expert_split - LABEL_LOOKAHEAD)].copy()
0243 |     rl_train_df = df.iloc[expert_split:val_start].copy().reset_index(drop=True)
0244 |     val_df = df.iloc[val_start:val_end].copy().reset_index(drop=True)
0245 |     test_df = df.iloc[val_end:].copy().reset_index(drop=True)
0246 | 
0247 |     print(
0248 |         f"Rows | expert={len(train_experts_df):,} "
0249 |         f"rl={len(rl_train_df):,} val={len(val_df):,} test={len(test_df):,}"
0250 |     )
0251 | 
0252 |     exp = Experts(features, device=train_device)
0253 |     exp.train(train_experts_df)
0254 |     exp.save(CANDIDATE_PREFIX)
0255 | 
0256 |     print("Generating candidate expert signals...")
0257 |     rl_probs = exp.predict_probs(rl_train_df)
0258 |     val_probs = exp.predict_probs(val_df)
0259 |     test_probs = exp.predict_probs(test_df)
0260 | 
0261 |     env = DummyVecEnv([lambda: GoldDRLEnv(rl_train_df, rl_probs)])
0262 |     model = PPO(
0263 |         "MlpPolicy",
0264 |         env,
0265 |         verbose=0,
0266 |         device=train_device,
0267 |         learning_rate=1e-4,
0268 |         n_steps=4096,
0269 |         batch_size=128,
0270 |         ent_coef=0.02,
0271 |     )
0272 | 
0273 |     callback = ValidationCallback(val_df, val_probs, BEST_CANDIDATE_MODEL)
0274 |     print(f"Training candidate for {TOTAL_TIMESTEPS:,} steps...")
0275 |     model.learn(total_timesteps=TOTAL_TIMESTEPS, callback=callback)
0276 |     model.save(CANDIDATE_MODEL)
0277 | 
0278 |     model_path = (
0279 |         BEST_CANDIDATE_MODEL
0280 |         if os.path.exists(f"{BEST_CANDIDATE_MODEL}.zip")
0281 |         else CANDIDATE_MODEL
0282 |     )
0283 |     best_model = PPO.load(model_path, device=train_device)
0284 |     val_stats = simulate_policy(best_model, val_df, val_probs)
0285 |     test_stats = simulate_policy(best_model, test_df, test_probs)
0286 |     print(f"Best candidate model: {model_path}.zip")
0287 |     print(format_stats("Candidate validation", val_stats))
0288 |     print(format_stats("Candidate test", test_stats))
0289 | 
0290 |     current_test_stats = None
0291 |     if (
0292 |         os.path.exists(f"{PPO_MODEL_PATH}.zip")
0293 |         and os.path.exists(f"{CURRENT_EXPERT_PREFIX}_xgb.json")
0294 |         and os.path.exists(f"{CURRENT_EXPERT_PREFIX}_lgb.txt")
0295 |     ):
0296 |         current_model = PPO.load(PPO_MODEL_PATH, device=train_device)
0297 |         current_exp = SavedExperts(features)
0298 |         current_exp.load(CURRENT_EXPERT_PREFIX)
0299 |         current_test_probs = current_exp.predict_probs(test_df)
0300 |         current_test_stats = simulate_policy(current_model, test_df, current_test_probs)
0301 |         print(format_stats("Current main test", current_test_stats))
0302 | 
0303 |     should_promote = (
0304 |         AUTO_PROMOTE
0305 |         and current_test_stats is not None
0306 |         and val_stats["trades"] >= MIN_VAL_TRADES
0307 |         and test_stats["trades"] >= MIN_VAL_TRADES
0308 |         and val_stats["pnl"] > 0
0309 |         and test_stats["score"] > current_test_stats["score"]
0310 |     )
0311 | 
0312 |     if should_promote:
0313 |         print("Promoting candidate to main model files.")
0314 |         shutil.copyfile(f"{model_path}.zip", f"{PPO_MODEL_PATH}.zip")
0315 |         shutil.copyfile(f"{CANDIDATE_PREFIX}_xgb.json", "gold_mtf_xgb.json")
0316 |         shutil.copyfile(f"{CANDIDATE_PREFIX}_lgb.txt", "gold_mtf_lgb.txt")
0317 |     else:
0318 |         print("Candidate kept separate; main model files were not changed.")
0319 | 
0320 | 
0321 | if __name__ == "__main__":
0322 |     main()
```


### 數據/drl_backtest.py

SHA-256：`e2e508dd17ab16960c455f8de3ec3114dd17e56c562e3bb04b4aefc980984eea`；本機 mtime `2026-05-13T20:14:00.949662+08:00`。

```text
0001 | import os
0002 | 
0003 | os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))
0004 | 
0005 | import lightgbm as lgb
0006 | import matplotlib
0007 | 
0008 | matplotlib.use("Agg")
0009 | import matplotlib.pyplot as plt
0010 | import numpy as np
0011 | import pandas as pd
0012 | import torch
0013 | import xgboost as xgb
0014 | from stable_baselines3 import PPO
0015 | 
0016 | DATA_DIR = r"D:\XM\數據"
0017 | INITIAL_BALANCE = 10000
0018 | SPREAD_POINTS = 30
0019 | MAX_HOLD_TICKS = 240
0020 | STOP_LOSS_PRICE = -0.2
0021 | TAKE_PROFIT_PRICE = None
0022 | 
0023 | BASE_FEATURES = [
0024 |     "M1_RSI",
0025 |     "ATR",
0026 |     "MACD_HIST",
0027 |     "BB_WIDTH",
0028 |     "BIAS_20",
0029 |     "BODY_PCT",
0030 |     "ROC_5",
0031 |     "VOLA_RATIO",
0032 |     "HOUR_SIN",
0033 |     "HOUR_COS",
0034 |     "DAY_OF_WEEK",
0035 | ]
0036 | 
0037 | 
0038 | def add_indicators(df):
0039 |     df = df.copy()
0040 |     high_low = df["HIGH"] - df["LOW"]
0041 |     tr = pd.concat(
0042 |         [
0043 |             high_low,
0044 |             np.abs(df["HIGH"] - df["CLOSE"].shift()),
0045 |             np.abs(df["LOW"] - df["CLOSE"].shift()),
0046 |         ],
0047 |         axis=1,
0048 |     ).max(axis=1)
0049 |     df["ATR"] = tr.rolling(14).mean()
0050 |     df["HOUR_SIN"] = np.sin(2 * np.pi * df["TIME_DT"].dt.hour / 24)
0051 |     df["HOUR_COS"] = np.cos(2 * np.pi * df["TIME_DT"].dt.hour / 24)
0052 |     df["DAY_OF_WEEK"] = df["TIME_DT"].dt.dayofweek / 7.0
0053 | 
0054 |     ema12 = df["CLOSE"].ewm(span=12, adjust=False).mean()
0055 |     ema26 = df["CLOSE"].ewm(span=26, adjust=False).mean()
0056 |     macd = ema12 - ema26
0057 |     df["MACD_HIST"] = macd - macd.ewm(span=9, adjust=False).mean()
0058 | 
0059 |     ma20 = df["CLOSE"].rolling(20).mean()
0060 |     df["BB_WIDTH"] = (df["CLOSE"].rolling(20).std() * 4) / (ma20 + 1e-6)
0061 |     df["BIAS_20"] = (df["CLOSE"] - ma20) / (ma20 + 1e-6)
0062 |     df["ROC_5"] = df["CLOSE"].pct_change(5)
0063 |     candle_range = df["HIGH"] - df["LOW"] + 1e-6
0064 |     df["BODY_PCT"] = np.abs(df["CLOSE"] - df["OPEN"]) / candle_range
0065 |     return df
0066 | 
0067 | 
0068 | class Experts:
0069 |     def __init__(self, features):
0070 |         self.features = features
0071 |         self.xgb = xgb.Booster()
0072 |         self.lgb = None
0073 | 
0074 |     def load(self, prefix):
0075 |         self.xgb.load_model(f"{prefix}_xgb.json")
0076 |         self.lgb = lgb.Booster(model_file=f"{prefix}_lgb.txt")
0077 |         print("Experts Loaded.")
0078 | 
0079 |     def predict_probs(self, df):
0080 |         dtrain = xgb.DMatrix(df[self.features])
0081 |         p_xgb = np.asarray(self.xgb.predict(dtrain), dtype=np.float32)
0082 |         p_lgb = np.asarray(self.lgb.predict(df[self.features]), dtype=np.float32)
0083 |         return np.hstack([p_xgb, p_lgb])
0084 | 
0085 | 
0086 | def load_test_data():
0087 |     all_files = sorted(
0088 |         f for f in os.listdir(DATA_DIR) if f.startswith("GOLD#_") and f.endswith(".csv")
0089 |     )
0090 |     data_dict = {}
0091 | 
0092 |     for filename in all_files:
0093 |         tf_name = filename.split("_")[1]
0094 |         path = os.path.join(DATA_DIR, filename)
0095 |         try:
0096 |             df = pd.read_csv(path, sep=None, engine="python")
0097 |         except Exception as exc:
0098 |             print(f"Skipped {filename}: {exc}")
0099 |             continue
0100 | 
0101 |         df.columns = [c.replace("<", "").replace(">", "").upper() for c in df.columns]
0102 |         if "DATE" in df.columns and "TIME" in df.columns:
0103 |             df["TIME_DT"] = pd.to_datetime(df["DATE"] + " " + df["TIME"])
0104 |         elif "DATE" in df.columns:
0105 |             df["TIME_DT"] = pd.to_datetime(df["DATE"])
0106 |         else:
0107 |             continue
0108 | 
0109 |         data_dict[tf_name] = df.sort_values("TIME_DT")
0110 | 
0111 |     if "M1" not in data_dict:
0112 |         raise FileNotFoundError("M1 data file was not found.")
0113 | 
0114 |     m1 = add_indicators(data_dict["M1"])
0115 |     diff = m1["CLOSE"].diff()
0116 |     gain = diff.where(diff > 0, 0).rolling(14).mean()
0117 |     loss = (-diff.where(diff < 0, 0)).rolling(14).mean()
0118 |     m1["M1_RSI"] = 100 - (100 / (1 + (gain / (loss + 1e-6))))
0119 |     m1["VOLA_MA"] = m1["ATR"].rolling(240).mean()
0120 |     m1["VOLA_RATIO"] = m1["ATR"] / (m1["VOLA_MA"] + 1e-6)
0121 | 
0122 |     df = m1.sort_values("TIME_DT")
0123 |     mtf_features = []
0124 |     for tf_name, tdf in data_dict.items():
0125 |         if tf_name == "M1":
0126 |             continue
0127 |         tdf = add_indicators(tdf)
0128 |         trend_col = f"{tf_name}_TREND"
0129 |         tdf[trend_col] = np.where(tdf["CLOSE"] > tdf["CLOSE"].rolling(20).mean(), 1, -1)
0130 |         tdf[trend_col] = tdf[trend_col].shift(1)
0131 |         df = pd.merge_asof(df, tdf[["TIME_DT", trend_col]], on="TIME_DT")
0132 |         mtf_features.append(trend_col)
0133 | 
0134 |     full_features = BASE_FEATURES + mtf_features
0135 |     df[full_features] = df[full_features].shift(1)
0136 |     return df.dropna(subset=full_features), full_features
0137 | 
0138 | 
0139 | def close_position(balance, position, entry_price, curr_price):
0140 |     pnl = curr_price - entry_price if position == 1 else entry_price - curr_price
0141 |     trade_reward = (pnl * 100) - (SPREAD_POINTS * 0.01 * 100)
0142 |     return balance + trade_reward, trade_reward
0143 | 
0144 | 
0145 | if __name__ == "__main__":
0146 |     print("Starting Ensemble-DRL Backtest...")
0147 |     df, features = load_test_data()
0148 | 
0149 |     split = int(len(df) * 0.85)
0150 |     test_df = df.iloc[split:].copy().reset_index(drop=True)
0151 | 
0152 |     exp = Experts(features)
0153 |     exp.load("gold_mtf")
0154 |     expert_signals = exp.predict_probs(test_df)
0155 | 
0156 |     device = "cpu"
0157 |     model = PPO.load("gold_ppo_commander", device=device)
0158 | 
0159 |     print(f"Running Simulation on {len(test_df)} minutes of data ({device.upper()} Mode)...")
0160 |     balance = INITIAL_BALANCE
0161 |     balance_history = [balance]
0162 |     position = 0
0163 |     entry_price = 0
0164 |     hold_ticks = 0
0165 |     trades = 0
0166 |     wins = 0
0167 |     forced_exits = 0
0168 |     take_profit_exits = 0
0169 |     stop_loss_exits = 0
0170 |     timeout_exits = 0
0171 |     trade_rewards = []
0172 |     action_counts = {0: 0, 1: 0, 2: 0}
0173 | 
0174 |     for i in range(len(test_df)):
0175 |         curr_price = test_df.loc[i, "CLOSE"]
0176 |         probs = expert_signals[i].astype(np.float32)
0177 |         state = np.array(
0178 |             [
0179 |                 position / 2.0,
0180 |                 (curr_price - entry_price) / (entry_price + 1e-6)
0181 |                 if position != 0
0182 |                 else 0,
0183 |                 min(balance / INITIAL_BALANCE, 2.0),
0184 |             ],
0185 |             dtype=np.float32,
0186 |         )
0187 |         obs = np.concatenate([probs, state])
0188 | 
0189 |         action, _ = model.predict(obs, deterministic=True)
0190 |         action = int(np.asarray(action).item())
0191 |         action_counts[action] += 1
0192 | 
0193 |         if position == 0:
0194 |             if action == 1:
0195 |                 position = 1
0196 |                 entry_price = curr_price
0197 |                 hold_ticks = 0
0198 |             elif action == 2:
0199 |                 position = 2
0200 |                 entry_price = curr_price
0201 |                 hold_ticks = 0
0202 |         elif action == 0:
0203 |             balance, trade_reward = close_position(balance, position, entry_price, curr_price)
0204 |             trade_rewards.append(trade_reward)
0205 |             trades += 1
0206 |             wins += int(trade_reward > 0)
0207 |             position = 0
0208 |             entry_price = 0
0209 |             hold_ticks = 0
0210 | 
0211 |         if position != 0:
0212 |             hold_ticks += 1
0213 |             float_pnl = curr_price - entry_price if position == 1 else entry_price - curr_price
0214 |             exit_reason = None
0215 |             if TAKE_PROFIT_PRICE is not None and float_pnl > TAKE_PROFIT_PRICE:
0216 |                 exit_reason = "take_profit"
0217 |             elif float_pnl < STOP_LOSS_PRICE:
0218 |                 exit_reason = "stop_loss"
0219 |             elif hold_ticks > MAX_HOLD_TICKS:
0220 |                 exit_reason = "timeout"
0221 | 
0222 |             if exit_reason is not None:
0223 |                 balance, trade_reward = close_position(balance, position, entry_price, curr_price)
0224 |                 trade_rewards.append(trade_reward)
0225 |                 trades += 1
0226 |                 wins += int(trade_reward > 0)
0227 |                 forced_exits += 1
0228 |                 take_profit_exits += int(exit_reason == "take_profit")
0229 |                 stop_loss_exits += int(exit_reason == "stop_loss")
0230 |                 timeout_exits += int(exit_reason == "timeout")
0231 |                 position = 0
0232 |                 entry_price = 0
0233 |                 hold_ticks = 0
0234 | 
0235 |         balance_history.append(balance)
0236 | 
0237 |     if position != 0:
0238 |         curr_price = test_df.loc[len(test_df) - 1, "CLOSE"]
0239 |         balance, trade_reward = close_position(balance, position, entry_price, curr_price)
0240 |         trade_rewards.append(trade_reward)
0241 |         trades += 1
0242 |         wins += int(trade_reward > 0)
0243 |         forced_exits += 1
0244 |         balance_history[-1] = balance
0245 | 
0246 |     roi = (balance - INITIAL_BALANCE) / INITIAL_BALANCE
0247 |     win_rate = wins / trades if trades > 0 else 0
0248 |     trade_rewards_arr = np.array(trade_rewards, dtype=np.float64)
0249 |     avg_trade = trade_rewards_arr.mean() if len(trade_rewards_arr) else 0
0250 |     median_trade = np.median(trade_rewards_arr) if len(trade_rewards_arr) else 0
0251 |     best_trade = trade_rewards_arr.max() if len(trade_rewards_arr) else 0
0252 |     worst_trade = trade_rewards_arr.min() if len(trade_rewards_arr) else 0
0253 |     equity = np.array(balance_history, dtype=np.float64)
0254 |     running_peak = np.maximum.accumulate(equity)
0255 |     max_drawdown = (equity - running_peak).min()
0256 |     print("\n" + "$" * 20)
0257 |     print("BACKTEST RESULT (Test Set)")
0258 |     print(f"Final Balance: ${balance:.2f}")
0259 |     print(f"Total ROI: {roi:.2%}")
0260 |     print(f"Total Trades: {trades}")
0261 |     print(f"Win Rate: {win_rate:.2%}")
0262 |     print(f"Forced Exits: {forced_exits}")
0263 |     print(f"Exit Reasons: TP={take_profit_exits}, SL={stop_loss_exits}, Timeout={timeout_exits}")
0264 |     print(f"Avg/Median Trade: ${avg_trade:.2f} / ${median_trade:.2f}")
0265 |     print(f"Best/Worst Trade: ${best_trade:.2f} / ${worst_trade:.2f}")
0266 |     print(f"Max Drawdown: ${max_drawdown:.2f}")
0267 |     print(
0268 |         "Actions: "
0269 |         f"Wait/Close={action_counts[0]}, "
0270 |         f"Buy={action_counts[1]}, "
0271 |         f"Sell={action_counts[2]}"
0272 |     )
0273 |     print("$" * 20)
0274 | 
0275 |     plt.figure(figsize=(12, 6))
0276 |     plt.plot(balance_history, label="Ensemble-DRL Equity")
0277 |     plt.axhline(y=INITIAL_BALANCE, color="r", linestyle="--", label="Baseline")
0278 |     plt.title("Gold Trading Ensemble-DRL Backtest (Test Set)")
0279 |     plt.xlabel("Time (Minutes)")
0280 |     plt.ylabel("Balance ($)")
0281 |     plt.legend()
0282 |     plt.grid(True)
0283 |     plt.savefig("drl_backtest_result.png")
0284 |     plt.close()
0285 |     print("Equity curve saved as 'drl_backtest_result.png'")
```


## 附錄 D. 本次調查產物與驗證

輔助檔全部放在同目錄 `_rl_audit/`，只讀取原始研究材料，沒有把研究工作包裝成自動執行入口。這些是考古的觀察紀錄，不是新的模型訓練／策略驗證結果。


| 調查產物 | 內容 |
| --- | --- |
| [inventory.json](_rl_audit/inventory.json) | 全部檔案、目錄、大小、時間、排除標記與列舉錯誤 |
| [text_scan.json](_rl_audit/text_scan.json) | 首輪文字搜尋行號與研究 source SHA |
| [models.json](_rl_audit/models.json) | 全部 ZIP entry 與 SB3 模型摘要 |
| [model_detail.json](_rl_audit/model_detail.json) | 13 份模型原始 data、環境、policy strings、hash |
| [policy_shapes.json](_rl_audit/policy_shapes.json) | 9 組權重 tensor 形狀／pickle offset |
| [curves.json](_rl_audit/curves.json) | 8 圖、4 個內容的 hash 與時間 |
| [curves_contact.png](_rl_audit/curves_contact.png) | 4 種原始曲線縮圖，供人工核對 |
| [market_inventory.json](_rl_audit/market_inventory.json) | 155 份行情格式 CSV 的逐列統計／SHA／header |
| [git_inventory.json](_rl_audit/git_inventory.json) | 可達 commit、物件、刪檔、reflog、fsck 輸出 |
| [git_python_rl.json](_rl_audit/git_python_rl.json) | 474 個 Python／Notebook blob 的 RL 搜尋結果 |
| [unreachable_detail.json](_rl_audit/unreachable_detail.json) | 5 commit、41 tree、229 blob 的進一步唯讀檢查 |
| [pyc_headers.json](_rl_audit/pyc_headers.json) | 舊 bytecode header 的 magic／source time／size |
| [pyc310_analysis.json](_rl_audit/pyc310_analysis.json) | 舊 3.10 code objects 與現存原碼的靜態差異 |
| [extended_coverage.json](_rl_audit/extended_coverage.json) | 大型 JSON、1131 Git 文字 blob、26 專家、4 RF、324 NPZ 的額外檢查 |
| [extra_artifacts.json](_rl_audit/extra_artifacts.json) | Excel OOXML、TensorBoard 搜尋、非 ZIP 壓縮格式清單 |
| [encoding_followup.json](_rl_audit/encoding_followup.json) | 121 份 log、48 份 UTF-16 文字與 42 個 Git UTF-16 blob 的解碼補查 |
| [old_model_headers.json](_rl_audit/old_model_headers.json) | 7 份舊 XGBoost JSON 的目標、特徵數與樹數 |


調查的可重現邏輯在 `_rl_audit/investigate.py`、`count_market.py`、`inspect_artifacts.py`、`model_detail.py`、`deep_git.py`、`inspect_pyc310.py`、`complete_coverage.py`、`build_report.py`。其中 `inspect_pyc310.py` 只適用現有 Python 3.10；沒有安裝、更新或修改任何環境。

驗證項目：產物存在、Markdown 連結目的地存在、引用行號在原檔範圍內、9 組模型／8 組 start_time／總步數去重邏輯一致、13 份 PPO 原檔 SHA 與讀取時一致、4 份 RL 原碼 SHA 與初始搜尋一致、所有 CSV 的大小與 mtime 未變。結果另見 `_rl_audit/report_validation.json`。

沒有執行研究測試套件、模型預測、訓練、策略評估或回測；它們不屬本次只讀考古的驗證範圍。未能確認的歷史結果依上述限制保留，沒有以新跑的數字冒充舊結果。

