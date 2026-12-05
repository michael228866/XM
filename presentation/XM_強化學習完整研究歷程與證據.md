# XM 強化學習完整研究歷程與證據

> Git 保存版：本文件由 `D:\XM\presentation` 的完整報告複製而來，只調整來源連結。Git 已追蹤的來源連至儲存庫；小型未追蹤程式、Excel 與曲線另附於 `_rl_audit/reference/`。依專案政策留在本機的行情、模型與 runtime 資料保留原始路徑文字，其 SHA／統計／metadata 見內文及考古 JSON；本次沒有將它們匯入 Git，也不將本機路徑稱為遠端備份。


調查日期：2026-12-03（Asia/Taipei）。調查根目錄：`D:\XM`；唯一發現的研究 Git 儲存庫：`D:\XM\數據`。本文件作為公司內部技術分享的考據底稿，保留失敗、反覆修改及尚無答案的部分。

**最重要的新發現：本機封存資料顯示，PPO 的研究與訓練至少已在 2026-05-12 發生；5 月 18 日只是首次納入現存 Git 歷史。** 找到 13 個 PPO ZIP 副本，內容去重後為 9 組權重／檢查點，對應 8 組不同的 `start_time` 訓練工作階段，其中含一次續訓。可重建的新增環境步數合計為 **7,528,448**。這是保存物的可辨識數量，**不是一生總實驗次數**。

本次也找回 8 份 PPO 資金曲線圖片、4 種不同圖片內容。其中特定退化備份與續訓備份的曲線持平；同一組主模型權重則有不同結果圖片。這些材料留下平倉行為、續訓退化與反覆調整的線索；程式也顯示獎勵與實際盈虧並非同一目標，而模型、專家、退出條件的完整綁定紀錄不足。哪些問題當時確實發生、哪些是本次才看出的靜態風險，下文分別標示。

**實際交易損益更新（2026-12-03）**：唯讀查詢既有 Demo 終端後，全帳戶 639 筆完整平倉合計 **淨虧 3,489.33 美元**。明確標記 Gemini AI 舊版加 BarrierLive 的 244 筆合計 **淨虧 444.53 美元**；只算現存 Gemini magic 的 215 筆則為 **淨虧 172.91 美元**。三者是包含關係，不能相加；帳務等式、每版歸屬與月表見第 16 節。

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


## 16. 實際跑到現在賺／虧多少：全帳戶與 Gemini 分開（2026-12-03 核對）

**全帳戶實際交易累計淨虧損：USD 3,489.33。** 這是使用者另行授權後，唯讀查詢已在執行的 Demo MT5 所得；不是回測、不是只看 CSV，也不是用目前餘額猜盈虧。查詢時刻為台灣時間 **2026-12-03 18:17:47**，沒有啟動新終端、下單、轉帳、修改策略或重啟 runner。

### 16.1 三種範圍：不能把較小範圍冒充全部，也不能相加

| 範圍 | 完整平倉 | 實際淨損益 USD | 歸屬依據 |
|---|---:|---:|---|
| **目前 Demo 帳戶全部已返回交易歷史** | **639** | **−3,489.33** | 全部 1,278 筆買賣 deal，依 position 完整核對 |
| 明確標記 Gemini AI 舊版＋現存 BarrierLive | 244 | **−444.53** | 進場註解 Gemini AI V3.6／V4.1 的 29 筆，加 magic=20260514 的 215 筆 |
| 只算現存 Gemini 程式的 magic=20260514 | 215 | **−172.91** | 現存 gemini.py L104 與實際進場 magic；包括該 position 的全部出場 |

這三者是包含關係。其他 Sniper／V8／V26／V31／早期規則與手動交易，全部如實列在下表；沒有完整舊程式 hash 的項目，不武斷說全屬於某一版 Gemini，更不能把全帳戶虧損寫成 PPO 的實盤結果。

**對前次初步回答的更正**：最初的 −172.91 只由本機 CSV 計算，範圍太窄，不能當作你整個研究帳戶的累計虧損。最初還只能核對其中 98 筆的 USD 身分；本次直接查到同帳戶的全部歷史後，430 筆 CSV deal 均與 broker 返回成交一致，沒有額外漏掉該 magic 的交易，也沒有金額差異，因此這 215 筆現在可標 USD。較大的虧損來自其他較早的版本／magic。

### 16.2 全帳戶損益與餘額核對

| 項目 | USD／筆數 |
|---|---:|
| 獲利交易淨額合計 | +9,012.85 |
| 虧損交易淨額合計 | −12,502.18 |
| **抵銷後交易淨損益** | **−3,489.33** |
| 完整平倉 | 639 筆 |
| 賺／賠／打平 | 288／350／1 筆 |
| 勝率 | 45.07% |
| Profit Factor | 0.721 |
| 首筆 Deposit | +1,000.00 |
| 15 筆 SetCustomBalance 淨調整 | +4,256.66 |
| 全部非交易餘額異動合計 | +5,256.66 |
| **查詢當下 balance／equity** | **1,767.33／1,767.33** |
| 當下未平倉／浮動損益 | 0 筆／0.00 |

帳務等式：**1,000.00 + 4,256.66 − 3,489.33 = 1,767.33**，按帳戶 USD 兩位小數核對差為 **0.00**。所以不能只拿目前 1,767.33 與第一次 1,000 相減，說策略賺了 767.33；中間有 15 次模擬餘額調整。SetCustomBalance 是 Demo 的帳務事件，不假稱為真實資金入金或策略收入。

虧損交易總額 12,502.18 是所有賠錢交易的累加；扣回獲利交易 9,012.85 之後，**淨虧損才是 3,489.33**。這兩種「虧損」也不能混用。

### 16.2a 全部 16 筆非交易餘額異動

調整後記錄餘額依完整成交／帳務事件順序重建，包含前一筆調整後已發生的交易損益；不是把每次調整都當作實際入金。

| 事件 ID | UTC 時間 | 原始註解（遮蔽帳號） | 異動 USD | 事件後記錄餘額 USD |
| --- | --- | --- | --- | --- |
| 600411939 | 2025-12-29T17:37:04+00:00 | Deposit for: [redacted] | 1000.00 | 1000.00 |
| 674560183 | 2026-02-25T02:51:53+00:00 | SetCustomBalance | 963.56 | 1000.00 |
| 674707417 | 2026-02-25T06:00:42+00:00 | SetCustomBalance | 830.50 | 1000.00 |
| 674776726 | 2026-02-25T07:41:24+00:00 | SetCustomBalance | -180.90 | 300.00 |
| 674978105 | 2026-02-25T11:18:37+00:00 | SetCustomBalance | 169.00 | 300.00 |
| 675039202 | 2026-02-25T12:32:44+00:00 | SetCustomBalance | 202.20 | 300.00 |
| 686082096 | 2026-03-06T13:49:14+00:00 | SetCustomBalance | 725.78 | 1000.00 |
| 707291259 | 2026-03-25T16:06:21+00:00 | SetCustomBalance | 177.57 | 1000.00 |
| 715636280 | 2026-04-01T18:35:53+00:00 | SetCustomBalance | -598.65 | 300.00 |
| 728495093 | 2026-04-14T19:34:31+00:00 | SetCustomBalance | -278.89 | 300.00 |
| 741554266 | 2026-04-28T08:17:43+00:00 | SetCustomBalance | 119.26 | 300.00 |
| 752399080 | 2026-05-07T17:06:08+00:00 | SetCustomBalance | 53.54 | 300.00 |
| 754727082 | 2026-05-11T07:40:06+00:00 | SetCustomBalance | 291.11 | 300.00 |
| 755869982 | 2026-05-12T02:43:07+00:00 | SetCustomBalance | 769.06 | 1000.00 |
| 1061373864 | 2026-11-05T07:49:48+00:00 | SetCustomBalance | 13.52 | 1000.00 |
| 1061373903 | 2026-11-05T07:49:54+00:00 | SetCustomBalance | 1000.00 | 2000.00 |

### 16.3 依原始進場 magic 歸屬完整 position

同一部位被人工平倉時，出場 magic 可能為 0。下表先用進場辨識部位，再計入該 position 的全部成交，避免只按每筆 deal 的 magic 過濾而漏算人工出場。所有 639 筆均已完整平倉。

| 進場 magic | 進場註解（broker 原文） | 完整平倉 | 淨損益 USD | 首次進場 UTC | 末次進場 UTC |
| --- | --- | --- | --- | --- | --- |
| 0 | 空白 | 3 | +14.77 | 2025-12-31T19:50:21+00:00 | 2025-12-31T19:51:09+00:00 |
| 20260410 | V8_RAMPAGE／V8_LIVE_TP／V8_QUICK_SCALP／V8_HF_FIX | 110 | +139.49 | 2026-04-14T04:07:53+00:00 | 2026-05-07T16:32:56+00:00 |
| 20260510 | Gemini AI V3.6／Gemini AI V4.1 | 29 | -271.62 | 2026-05-11T01:02:01+00:00 | 2026-05-12T01:48:01+00:00 |
| 20260511 | Sniper V5 | 40 | -70.12 | 2026-05-12T07:54:00+00:00 | 2026-05-12T16:55:00+00:00 |
| 20260512 | V26.2_PRO | 1 | -33.40 | 2026-05-07T17:00:07+00:00 | 2026-05-07T17:00:07+00:00 |
| 20260513 | V31_2_MASTER | 10 | -91.71 | 2026-05-07T17:17:23+00:00 | 2026-05-08T18:23:24+00:00 |
| 20260514 | BarrierLive | 215 | -172.91 | 2026-05-15T03:26:00+00:00 | 2026-12-03T03:58:00+00:00 |
| 234000 | Auto Bot／H1 MACD Bot | 5 | -405.73 | 2025-12-30T08:35:01+00:00 | 2025-12-31T07:00:02+00:00 |
| 888888 | V8_Initial／V8_Addon | 8 | -101.35 | 2026-03-26T11:00:02+00:00 | 2026-04-01T03:18:34+00:00 |
| 999888 | M1_HF_Trader／M5_HighWin_Trade／EMA_Aggressive／M5_Standard_Trad／M5_Pullback | 218 | -2496.75 | 2026-02-24T18:11:03+00:00 | 2026-03-25T15:03:21+00:00 |

上述註解是 broker 實際保存的標籤，不代替程式版本認證。例如 magic=20260512 的實際進場在 2026-05-07，**magic 看起來像日期，也不能拿來當執行日**。

注意不同表的數字定義：只按 deal magic=999888 分組是 −2,487.15；按原始進場 position 歸屬並納入其他 magic 出場，是 **218 筆、−2,496.75**。正式版本損益採後者。其餘版本亦同，不能把兩套分組再相加。

### 16.4 依 UTC 平倉月份

本次直接採 broker epoch 轉 UTC，可將原本未記時區的舊 CSV 交易以相同 deal ID 補做時間核對，不將本機現在時區倒填。月表左欄是全帳戶，右欄僅是現存 Gemini magic=20260514；右欄已包含在左欄。

| UTC 月份 | 全帳戶平倉 | 全帳戶淨損益 USD | 現存 Gemini 平倉 | 現存 Gemini 淨損益 USD |
| --- | --- | --- | --- | --- |
| 2025-12 | 8 | -390.96 | 0 | +0.00 |
| 2026-02 | 138 | -2281.84 | 0 | +0.00 |
| 2026-03 | 85 | -383.61 | 0 | +0.00 |
| 2026-04 | 111 | +200.78 | 0 | +0.00 |
| 2026-05 | 110 | -344.84 | 28 | +115.95 |
| 2026-06 | 51 | -155.48 | 51 | -155.48 |
| 2026-07 | 13 | +99.80 | 13 | +99.80 |
| 2026-08 | 1 | +8.03 | 1 | +8.03 |
| 2026-09 | 3 | +5.16 | 3 | +5.16 |
| 2026-10 | 30 | -29.09 | 30 | -29.09 |
| 2026-11 | 76 | -175.06 | 76 | -175.06 |
| 2026-12 | 13 | -42.22 | 13 | -42.22 |

12 月只到本次查詢已返回的最後成交，不是整月結算；最新平倉為 **2026-12-03 04:14:29 UTC＝台灣時間 12:14:29**。

### 16.5 全部紀錄、來源、驗證與私人欄位

- [broker_all_deals_20261203.csv](_rl_audit/broker_all_deals_20261203.csv)：1,294 筆；SHA-256 `ed98160a567bf83fdb53007ca786a12ccd248758a82033d8be06ca5d98e56dbb`。
- [broker_closed_positions_20261203.csv](_rl_audit/broker_closed_positions_20261203.csv)：639 筆；SHA-256 `8ee31a970ed0ba2cf074ed59c19c4c86fd1b9289115af6c7286342b819e96dd6`。
- [broker_balance_adjustments_20261203.csv](_rl_audit/broker_balance_adjustments_20261203.csv)：16 筆；SHA-256 `37326434719288ff6c49b98995711001eebcdb4e317c2a660c821ccc5891805d`。

- [broker 查詢與對帳彙總](_rl_audit/gemini_broker_pnl_20261203.json)：包含各月、各 magic、餘額等式、CSV 差異、查詢時間與原始快照 SHA。
- 文末**附錄 E**直接列出全部 639 筆完整 position，逐筆成交與帳務則在上述 1,294 筆 CSV。CSV 以 UTF-8 BOM 保存，方便 Excel 開啟。
- CSV 欄位 `deal_type`：0=BUY、1=SELL、2=BALANCE；交易的 `entry`：0=進場、1=出場、3=對沖平倉。非交易事件的 entry 不作進出場解讀。`recorded_balance_after_event` 按完整事件現金流重建，最後為 1,767.33，沒有浮動損益。
- 全部買賣 deal 1,278 筆、非交易事件 16 筆，合計 1,294 筆；不存在未配對／未平倉 position。按 position、按唯一 deal、按月份、按進場 magic 的淨額互相核對一致。
- 查詢視窗為 2000-01-01 UTC 至本次查詢；broker 最早返回事件為 2025-12-29 17:37:04 UTC，最後成交為 2026-12-03 04:14:29 UTC。此結論只涵蓋目前這個 Demo 帳戶的返回歷史，其他帳戶與 broker 若已刪除的歷史不在認證範圍。
- 私人原始快照：`數據\forward_reports\gemini_live_accounting_20261203T101747Z\broker_snapshot.json`，SHA-256 `3ea06229d07647ce55dbf7e355277ee1e390cc40401250041b1863066833b92b`，保留本機，不上傳原始帳號／server／完整 account_info。
- 公開附件只保留交易識別、時間、商品、magic、註解、手數、價格、成本與損益；Deposit 註解內的帳號已遮蔽。交易 ID 用來對帳，不當作登入資訊。
- 程式 `gemini.py` 只補抓最近 14 天、CSV 僅按本身 magic 寫入，確實有一般性的歷史覆蓋風險；**本次 broker 對帳沒有發現這 215 筆範圍額外漏單**，不能把風險當作已發生的漏單事實。
- 既有 MT5 終端 process 集合查詢前後相同。只呼叫帳戶／歷史／持倉讀取；沒有下單、取消單、轉帳、變更參數、啟動新終端或重啟 runner。

### 16.6 第一人稱講稿：把實際代價寫出來

> 我不只展示回測，也把 Demo 帳戶從開始留下的完整成交重新對帳。到 2026 年 12 月 3 日，這個帳戶有 639 筆完整交易，獲利交易共賺 9,012.85 美元，虧損交易共賠 12,502.18 美元，最後淨虧 3,489.33 美元。若縮到有明確 Gemini AI 舊版標籤及後來 BarrierLive 的部分，是 244 筆、淨虧 444.53 美元；只看現存 magic，則是 215 筆、淨虧 172.91 美元。這些範圍必須分開，不能用較小範圍掩蓋整個研究帳戶的虧損。我也曾調整 Demo 餘額，因此目前帳戶餘額不能當成交易收益。這些實際成本，是研究歷程的一部分；漂亮的回測還沒有變成穩定獲利。


## 17. 為什麼有些交易紀錄是正的？保存成交的事後診斷（2026-12-05）

**結論：部分歷史區間確實賺錢，但目前不足以證明有穩定、可重複的交易優勢；也無法證明它們「純粹靠運氣」。** V8 的正額高度集中在一筆大贏單；現行 Gemini 則有超過一半交易獲利、整體仍虧損的現象。這是已成交帳本的事後重算，不是以新行情重跑策略的歷史回測。

### 17.1 範圍、來源與計算口徑

使用第16節同一份 Demo 快照：查詢於 **2026-12-03 10:17:47 UTC（台灣18:17:47）**，最新成交為12月3日04:14:29 UTC。不是12月5日即時帳戶損益，也沒有新增查詢 MT5。完整639筆 position、淨損益 **−3,489.33 USD**，不把入金或 SetCustomBalance 當收益。每筆淨損益 = profit + commission + swap + fee；broker已包含在成交價中的 spread 不再重複扣除，也未新增假設成本。

歸屬以開倉 magic 分組，包含其他 magic 代平的出場。magic、comment 不能單獨證明執行的是哪一份程式／模型；同組可能混有版本修改。所有時間分組使用 UTC 平倉時間，第一／後半依平倉順序切分，不是事先留出的測試集。

資料：[639筆原始平倉帳本](_rl_audit/broker_closed_positions_20261203.csv)（CSV第2–640行）；SHA-256 `8ee31a970ed0ba2cf074ed59c19c4c86fd1b9289115af6c7286342b819e96dd6`。明細統計及每組前三大獲利 position：[計算JSON](_rl_audit/saved_trade_outcomes_20261205.json)。可重算：[唯讀帳本分析程式](_rl_audit/analyze_saved_trade_outcomes.py)；需要既有 NumPy，不會連交易終端或載入策略。

### 17.2 所有分組一起揭露，不只挑正收益

|開倉magic|筆數|淨額USD|勝率|PF|成交日／週|每筆均值USD的探索性95%區間|
|---|---|---|---|---|---|---|
|0|3|14.77|100.0%|-|1／1|無法估計（僅1週）|
|234000|5|-405.73|20.0%|0.258|2／1|無法估計（僅1週）|
|888888|8|-101.35|25.0%|0.491|3／2|-26.24 ～ 0.90|
|999888|218|-2496.75|44.0%|0.704|14／5|-15.97 ～ 0.13|
|20260410|110|139.49|39.1%|1.302|11／4|-7.86 ～ 33.88|
|20260510|29|-271.62|27.6%|0.240|2／1|無法估計（僅1週）|
|20260511|40|-70.12|27.5%|0.787|1／1|無法估計（僅1週）|
|20260512|1|-33.40|0.0%|0.000|1／1|無法估計（僅1週）|
|20260513|10|-91.71|10.0%|0.283|3／2|-9.18 ～ -9.11|
|20260514|215|-172.91|57.2%|0.914|52／21|-4.21 ～ 2.79|

週數是有平倉的不同 UTC ISO 曆週，不是獨立實驗次數。多組僅1–4週，同日／同週交易受相同行情影響，不能把110筆當成110次獨立驗證。表中的區間是探索工具，細節與限制見17.6。

### 17.3 V8 為何帳面賺錢，仍不能直接判定有效

開倉 magic `20260410` 的110筆淨賺 **139.49 USD**，只有11個平倉日。最大一筆賺 **265.30 USD**，大於整組淨利；若單純移除這筆，其他109筆合計 **−125.81 USD**。移除前三大獲利後為 **−215.16 USD**。這是獲利集中度敏感度分析，不是可以事後刪交易的新策略績效；少數大贏本身也不能否定趨勢型策略。

|position ID|comment|開倉UTC|平倉UTC|lot|淨額USD|
|---|---|---|---|---|---|
|735816411|V8_RAMPAGE|2026-04-14T04:07:53.436000+00:00|2026-04-14T17:42:56.749000+00:00|0.1|265.30|
|743666388|V8_LIVE_TP|2026-04-21T17:44:54.057000+00:00|2026-04-21T22:41:57.394000+00:00|0.01|55.68|
|742958787|V8_LIVE_TP|2026-04-21T09:00:07.985000+00:00|2026-04-21T17:44:52.791000+00:00|0.01|33.67|

該組逐筆損益中位數 **−1.92 USD**，倉位從0.01到0.10 lot。將每筆已發生損益按 `淨額÷原lot×0.01` 描述性重加權，總和為 **−99.28 USD**。依平倉時間前55筆為 **186.04 USD**，後55筆為 **-46.55 USD**；不能由一個總額判定每個時段都有效。

固定lot重加權只回答「若以相同價格及線性縮放，損益構成如何變化」。沒有重建當時保證金、可成交價格、初始停損、資金風控及持倉互動，**不是固定倉位策略的可執行回測，也不是等風險R績效**。可以確認倉位與大贏單影響了這段帳面結果，不能從這裡確認因果或證明完全沒選時能力。

同一 magic 各開倉標籤如下；它們可能反映不同版本或參數，但comment不是完整版本識別：

|開倉標籤|筆數|淨額USD|
|---|---|---|
|V8_HF_FIX|98|-19.43|
|V8_LIVE_TP|10|-103.18|
|V8_QUICK_SCALP|1|-3.20|
|V8_RAMPAGE|1|265.30|

### 17.4 Gemini 為何常看到贏單，總帳仍虧

現行 `20260514 / BarrierLive` 共215筆，123勝、92負，勝率 **57.21%**，但淨虧 **172.91 USD**、PF **0.914**。平均贏單 **14.91 USD**，平均輸單 **21.81 USD**；以這份歷史平均盈虧比換算，不含平手的損益兩平勝率約 **59.40%**。這個門檻由同一資料估出，不是未來固定常數。

逐筆中位數為 **+8.24 USD**，表示常見交易可賺錢，但尾端虧損及倉位足以吃掉多次小賺。固定0.01 lot的描述性重加權是 **+12.14 USD**，與實際−172.91方向相反；只能說金額加權對結果有實質影響，不能宣稱改成0.01 lot就會賺。明確Gemini舊版加現版244筆仍合計 **−444.53 USD**。

### 17.5 正月份與時間切分：有賺錢時段，不代表完整期間賺錢

|平倉月UTC|全帳筆數|全帳淨額USD|
|---|---|---|
|2025-12|8|-390.96|
|2026-02|138|-2281.84|
|2026-03|85|-383.61|
|2026-04|111|200.78|
|2026-05|110|-344.84|
|2026-06|51|-155.48|
|2026-07|13|99.80|
|2026-08|1|8.03|
|2026-09|3|5.16|
|2026-10|30|-29.09|
|2026-11|76|-175.06|
|2026-12|13|-42.22|

以上每月混合當月實際交易的各種策略與倉位，並非固定策略逐月比較。正月份是已確認的歷史獲利；是否來自行情有利、策略能力、倉位或隨機波動，單憑本帳本不能拆解。不能挑出賺錢月份、最佳版本後，再把相同樣本稱為樣本外驗證。

|開倉magic|前半筆數／淨額USD|後半筆數／淨額USD|
|---|---|---|
|0|1／4.09|2／10.68|
|234000|2／-25.17|3／-380.56|
|888888|4／-104.96|4／3.61|
|999888|109／-1259.80|109／-1236.95|
|20260410|55／186.04|55／-46.55|
|20260510|14／-204.86|15／-66.76|
|20260511|20／-36.10|20／-34.02|
|20260512|0／0|1／-33.40|
|20260513|5／-24.63|5／-67.08|
|20260514|107／75.71|108／-248.62|

這是按筆數切半，兩半日曆長度可能不同；小組樣本過少時只留作完整披露，不比較優劣。整份資料全都已被看過，因此不能把後半段稱為真正未見資料。

### 17.6 這是不是運氣？統計能說與不能說的事

本次使用**有成交的 UTC ISO 平倉週為群集**，同一週的交易整批保留，抽回相同數目的週群集；每次計算「抽到的總淨額÷總筆數」，重複20,000次，seed=20261205，取2.5%及97.5%分位。只有一週不估區間。這比把同週每一筆都視為獨立更能保留週內共同波動，但仍假設各週可交換、彼此獨立，**無法保留跨週行情依賴或消除版本變更、少數極端值的影響**。只抽有交易的週，不代表無交易週或資金報酬。

V8 的探索性每筆均值區間為 **-7.86 ～ 33.88 USD**，現行Gemini為 **-4.21 ～ 2.79 USD**。區間與0的關係僅描述此抽樣模型下的不確定性；特別是少數週，不能拿漂亮端點做可靠顯著性認證。

95%信賴區間不是「有95%機率策略有效」，也不是「剩下5%是運氣」。這裡沒有指定能代表「無能力」的完整行情／交易生成模型，沒有可據以計算的「純運氣機率」。不能用50%硬幣勝率檢定，因為贏輸金額不同；也不能打亂相同交易順序後用不變的總損益當獲利檢定。

方法參考：[SciPy bootstrap 官方說明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html) 說明重抽樣與percentile區間；本次以NumPy自行實作週群集，並非呼叫SciPy。[arch 時間序列 bootstrap 官方說明](https://arch.readthedocs.io/en/latest/bootstrap/timeseries-bootstraps.html) 提供保留時間依賴的block方法，與本次週群集不是同一個實作；此處據以指出跨週依賴仍需處理。[NIST 信賴區間說明](https://www.itl.nist.gov/div898/handbook/prc/section1/prc14.htm) 解釋重複抽樣涵蓋率及小樣本限制。

### 17.7 下一步應如何分辨可重複優勢

1. 先固定策略程式／模型／參數hash與倉位規則，將各版本帳本分開，事前決定評估窗口，完整保留不交易時段及全部成本；不要在結果出來後只選最佳版本。
2. 補齊每筆原始訊號、初始停損、風險額度及當時可知行情，才能比較等R、等曝險，而不是直接用不同lot的美元損益比較模型。
3. 用相同窗口、方向限制、持倉時間、曝險與成本的基準，區分金價／市場狀態有利和真正選時能力；現有帳本欠缺反事實行情及完整訊號，無法完成這個比較。
4. 之後由使用者按專案手動流程啟動正式歷史驗證，並以前瞻未見資料確認；記錄所有失敗候選，評估多次選模與時間相依。此次沒有啟動這類工作，也不修改策略。

**目前判定**：V8曾賺錢是事實，證據高度依賴大贏單與倉位、有效日曆樣本短；現行Gemini常有贏單也是事實，但全期帳面為負。兩者都不能支持「已確認穩定會贏」。證據不足與純運氣不是同一個結論。


## 18. 有沒有更接近穩定獲利的方式？證據盤點與研究選擇（2026-12-06）

研究時間：2026-12-06，台北時間。範圍：唯讀檢查既有程式、已保存實驗及截至2026-12-03的成交帳本，並查閱原作者／官方研究。未新跑策略回測、訓練或交易。本文提出研究優先順序，不登記新假說、不解除既有停止決策、不更改晉級規則。

**直接判斷：目前還沒有找到可以稱為「穩定獲利」的 XM 黃金策略。有值得驗證的路線，但不能把候選說成答案。我的首選是先查清倉位與執行是否破壞收益，再以新資訊驅動的機制作為後續方向；現階段不追加同類價格指標、模型替換或參數搜尋。**

### 18.1 先把目標定清楚

「穩定」應指扣除實際成本後，在未見資料有正期望值、風險及最大回撤可承受、不同時段不只靠一個幸運區間；不代表每天或每月必賺。觀察到虧損月份不能單獨否定策略，觀察到高勝率也不能單獨證明有效。

每筆淨期望值可寫成 `p × 平均贏單 − (1−p) × 平均輸單絕對值`，這裡平均盈虧已含帳務記載費用，不重複扣費。若以未扣費價格變動建模，才另外扣 spread、commission、swap 和 slippage。判斷新方法時要分清它改善的是訊號、出場、執行，還是只降低曝險。

### 18.2 已有證據指向什麼

| 路線 | 已保存證據 | 本次判斷 |
|---|---|---|
| 現行Gemini | 第17節：215筆−172.91 USD、勝率57.21%、平均贏14.91／平均輸21.81 USD | 贏單多仍無正淨額；不能優先放大交易頻率或風險 |
| V8的正收益 | 110筆+139.49 USD；一筆V8_RAMPAGE +265.30，其餘109筆−125.81 | 不是可直接沿用的穩定贏家；不把一個magic當成單一固定版本 |
| M1加濾網、改TP／SL | 研究紀錄§3、§8.1：原回放PF0.93；改門檻、加寬出場未解決 | 不再用相同資料重找最佳組合；負期望子群仍可能有優勢，但未證實可事前辨識 |
| H1 C | RESEARCH_MEMORY O-009：樣本外2024+殘差+0.083R，CI −0.05～0.21，同月隨機15%不輸它 | 尚不能和噪音分開；2018–2023和其訓練／選門檻區間重疊，不能當樣本外 |
| H1 EMA突破、組合策略 | 研究紀錄§4–5：正表現集中近年；策略由看過規則結果後提出；資料與成本有修正 | 不能重新包裝為未試過的新方案，也不能憑原表就晉級 |
| 12月2日參數搜尋 | 保存report與metrics記載2,080組、品質通過0組，開發期最高PF0.763；本次核對現存腳本SHA與metrics一致 | 只是該OOF、期間及模擬假設下的保存結果，不是所有參數皆不可能贏的證明；沒有重跑或完整獨立稽核其引擎 |

12月2日報告中的「−515%」是每筆2%風險乘R後的**單利加總**，不是可持續執行的複利帳戶報酬；不能用它推定帳戶真的虧超過全部資本。OOF也不能消除後續挑參數的選擇偏誤，且該模擬未包含全部現行meta條件。這份結果只支持降低繼續同類搜尋的優先度。

### 18.3 我的具體方案：先拆清楚，再只驗證一個有機制的方向

**第一優先：做倉位與風險歸因，而不是直接修改lot。**

第17節把Gemini損益按 `淨額÷原lot×0.01` 重加權會得到+12.14 USD，實際卻是−172.91 USD。這是一個值得查的差異，並未證明固定lot有正期望。初始風險、停損距離、帳戶餘額、lot取整、風控倍率及進場時點，可能一起影響結果。

應針對已保存紀錄逐筆對齊 `position_id → entry order metadata → run_id → 程式／模型hash → initial_risk → lot與風控倍率`，比較現行與舊版是否混雜，再檢查大額損失是否集中在較大實際初始風險。沒有初始SL或實際fill風險的交易，R必須Unknown，仍保留其美元損益；不能拿事後ATR或計畫風險補出假R。

`gemini.py`目前明文設定 `RISK_PER_TRADE=0.02`，foundation文件則記載另一基線為0.014、門檻0.70；現存程式門檻為0.65。這顯示必須按實際run凍結設定，不能把某份文件當作所有舊交易的設定。檔案現值也不證明目前執行中的程序已載入該版本。

單純等比例減倉只能縮小同一組交易的金額波動，不能把負的每單位風險期望變正。若依事前可知訊號調整倉位，可能改變收益構成，但這本身就是需要獨立驗證的策略。第一階段只查明原因，不據此新增風控參數或停機規則。

**第二優先：以「資訊何時進入價格」取代「再換一種價格指標」作為後續研究方向。**

專案已有H-024：美國總經數據的實際值與當時預期值偏離後，金價是否仍有可交易的延遲反應。它有清楚經濟機制，與只用事件時間或技術指標不同；但**目前停在資料資格，完整候選未通過，不具執行資格，更沒有獲利結果**。

IMF作者研究發現黃金會對部分總經公布產生反應；金屬期貨的原始論文摘要也強調反應快速。這只支持「資訊可能影響價格」，**沒有證明等2分鐘後還能扣成本賺錢**。快速反應反而是延遲漂移假說的重要反證風險。來源：[IMF作者工作論文](https://www.imf.org/en/publications/wp/issues/2016/12/31/the-effects-of-economic-news-on-commodity-prices-is-gold-just-another-commodity-23068)、[Elder等金屬期貨研究](https://www.sciencedirect.com/science/article/pii/S0378426611001968)（本次只取得原始搜尋摘要，出版頁開啟失敗，未讀全文）。

應沿用既有固定候選與停止結論：不刪Unknown事件湊成績、不重開已收斂的來源重試，也不把目前新版預期值當成當時可知預期。只有新的、可確認發布版本與時間的資料來源出現，且A映射、B資格、tick覆蓋等閘門全通過，才值得提出一次正式驗證。否則本方向保持停止，不把「補資料」變成無限工作。

**第三優先：如果願意擴大XM範圍，先比較交易工具的成本與資料資格，再談分散化趨勢。**

多市場趨勢有長期學術歷史證據；但文獻通常涉及多種期貨／遠期市場，不能直接推成XM單一黃金CFD會賺。[AQR作者研究](https://www.aqr.com/Insights/Research/Journal-Article/A-Century-of-Evidence-on-Trend-Following-Investing)可作機制背景，不能當本專案驗證。

專案已做過16商品日線趨勢和12商品組合移植，因此「多商品」本身不是新點子。若重訪，必須有實質改變：不同可取得工具的可驗證全成本、可靠歷史資料、合約／轉倉與保證金限制，以及跨市場相依。若工具及成本無改變，就不要重做已失敗的同一條路。目前不推薦特定券商、產品、槓桿或資金配置。

另須修正舊解讀：研究紀錄開頭與RESEARCH_MEMORY O-016已指出此Demo帳戶實際swap為0；第16節639筆帳本swap加總本次也重數為0.00。不能再把舊表「過夜利息吃光收益」當作此Demo已確認原因；反過來，真實帳戶也不能假定免swap。舊成本情境不是改幾個文字就變成重算績效。

### 18.4 這次不建議投入的方向

- 再換PPO／LSTM／LightGBM，或追加RSI、均線和TP／SL格點，而沒有新資訊、可信標籤或不同經濟機制：歷史已大量嘗試，且價格短線family有停止決策D-001。
- 因固定lot重加權轉正就改實際程式，或看過輸家後新增「避開這些交易」的濾網：兩者都把事後觀察誤當可執行優勢。
- 以馬丁、逆勢攤平或提高槓桿達成穩定：不提供可驗證的新預測來源，會讓尾端風險與可用資金問題更重要。
- 用更漂亮的總回測或較高勝率取代樣本外、成本與版本對照。候選試得多，最佳結果會有選擇偏誤；[PBO原作者論文](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf)與[Deflated Sharpe原作者論文](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf)提供相應統計方法。方法本身不是獲利訊號，本次也未估PBO或DSR。

### 18.5 交給Claude的下一份可驗收交付

沿用`修改意見.md`同一份需求紀錄，回覆仍寫入`修改回覆.md`。先交**唯讀風險與版本對照表／資料可行性結論**，不要先寫新策略或發動參數搜尋：

1. 對639筆position建立可追查來源映射，列出可確認run、模型、版本、初始R的筆數與缺失原因；保留未知，不能推猜歸屬。
2. 若現有日誌可完整對齊，做描述性美元／實際初始R／曝險差異歸因，列出所有分組和未知部分；如需新策略反事實模擬則另按手動政策處理，不混稱帳務重算。
3. 檢查H-024是否有**相較v10真正新增**的資料來源或資格證據；沒有就記「仍無可執行的新證據」，不重複找同一來源，不縮減事件集合。
4. 一頁列出「支持投資研究時間／應停止／仍缺資料」，引用原始路徑與行號，給出否定自身方案的條件，不用高回測數字當結論。

正式研究未來若有合格候選，須先固定規則、參數、資料版本、基準、成本及觀察期限，再由使用者依專案手動流程啟動。候選要報淨Mean-R、PF、資金曲線與回撤、交易頻率、分期與成本壓力、以及相依抽樣不確定性；仍沿用AGENTS與候選原訂判準，不因這份建議放寬。頻率只在經濟品質通過後比較。不能用最低200筆或某個CI單一條件取代全部驗證。

### 18.6 本次可重查的本機證據

以下路徑相對`D:\XM\數據`；行號以本輪UTF-8原檔計數。12月2日產物原先未追蹤，本次只讀取並保存小型報告副本，不執行或修改其程式。

- `presentation/_rl_audit/saved_trade_outcomes_20261205.json`：`by_opening_magic.20260514`、`by_opening_magic.20260410`；完整方法與限制見第17節。
- `presentation/_rl_audit/broker_closed_positions_20261203.csv`，第2–640行：639筆完整position，swap加總0.00。
- `gemini.py`，L103–150：magic、模型、meta、門檻、風險、TP／SL、點差及持倉規則；`DEMO_TRADING_RESEARCH_FOUNDATION_V1.md`，L18–26：另一基線的設定記錄，不可跨run套用。
- `STRATEGY_RESEARCH_2026_11.md`，L3–7（成本更正）、L68–143（歷史結果與限制）、L215–233（停止／新機制）、L793起（H-024閘門）；本次沒有重算舊表。
- `RESEARCH_MEMORY.md`，L21–22（O-009）、L29–30（O-016）、L210起（停止決策）；此檔是專案保存紀錄，不取代原實驗。
- [12月2日參數搜尋報告副本](_rl_audit/gemini_sweep_report_20261202.md)、[metrics副本](_rl_audit/gemini_sweep_metrics_20261202.json)：原檔在`training_runs/20261202T081926Z_gemini_param_sweep_v1/`；metrics內有`oof_sha256`、`cache_sha256`與`script_sha256`。本次確認現存腳本SHA符合保存值，但未載入OOF、未重算績效。
- `training_runs/20261005T163507Z_gold_s4_trade_economics_v1/research_result.json`：`NO_POSITIVE_EXPECTANCY_FOUND`，另一條研究線未找到正期望的保存結果；不跨資料集混算。

**本次交付的價值是縮小下一步投入範圍，不是宣稱找到穩賺策略。具體優先順序：倉位與版本歸因 → 新資訊機制是否真的具備資料條件 → 才考慮新的正式驗證。**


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

## 附錄 E. 全部 639 筆實際完整交易（UTC）

以下直接來自本次已保存 broker 快照，依進場時間排序；BUY／SELL 是進場方向。每筆淨損益包含該 position 的 profit＋commission＋swap＋fee；人工出場仍歸回原始進場 magic。交易 ID、完整價格、每個 deal 的費用與時間可在前述 CSV 追查。這是 Demo 實際成交紀錄，不是回測。

| 序號 | Position ID | 商品 | 進場 magic | 方向 | 進場 UTC | 平倉 UTC | 手數 | 淨損益 USD | 原始進場註解 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 602733093 | GOLD# | 234000 | BUY | 2025-12-30T08:35:01.456000+00:00 | 2025-12-30T08:36:29.238000+00:00 | 0.01 | -5.03 | Auto Bot |
| 2 | 603250045 | GOLD# | 234000 | BUY | 2025-12-30T15:50:00.570000+00:00 | 2025-12-30T16:46:44.647000+00:00 | 0.01 | -20.14 | Auto Bot |
| 3 | 603250049 | GOLD# | 234000 | BUY | 2025-12-30T15:50:00.831000+00:00 | 2025-12-30T16:46:44.647000+00:00 | 0.01 | -20.16 | Auto Bot |
| 4 | 603855608 | GOLD# | 234000 | SELL | 2025-12-31T01:02:00.152000+00:00 | 2025-12-31T03:44:19.884000+00:00 | 0.2 | -501.20 | H1 MACD Bot |
| 5 | 604114744 | GOLD# | 234000 | SELL | 2025-12-31T07:00:02.002000+00:00 | 2025-12-31T19:44:29.947000+00:00 | 0.2 | 140.80 | H1 MACD Bot |
| 6 | 605154087 | GOLD# | 0 | SELL | 2025-12-31T19:50:21.770000+00:00 | 2025-12-31T19:56:02.307000+00:00 | 0.01 | 4.09 |  |
| 7 | 605154330 | GOLD# | 0 | SELL | 2025-12-31T19:50:52.947000+00:00 | 2025-12-31T19:56:02.310000+00:00 | 0.01 | 5.35 |  |
| 8 | 605154666 | GOLD# | 0 | SELL | 2025-12-31T19:51:09.060000+00:00 | 2025-12-31T19:56:02.313000+00:00 | 0.01 | 5.33 |  |
| 9 | 681066182 | GOLD# | 999888 | BUY | 2026-02-24T18:11:03.121000+00:00 | 2026-02-24T18:11:33.395000+00:00 | 0.4 | -138.80 | M1_HF_Trader |
| 10 | 681066878 | GOLD# | 999888 | BUY | 2026-02-24T18:11:33.765000+00:00 | 2026-02-24T18:12:16.702000+00:00 | 0.3 | 87.60 | M1_HF_Trader |
| 11 | 681068202 | GOLD# | 999888 | BUY | 2026-02-24T18:12:17.482000+00:00 | 2026-02-24T18:15:21.387000+00:00 | 0.3 | 96.00 | M1_HF_Trader |
| 12 | 681073240 | GOLD# | 999888 | SELL | 2026-02-24T18:15:22.524000+00:00 | 2026-02-24T18:16:36.553000+00:00 | 0.4 | 140.00 | M1_HF_Trader |
| 13 | 681074839 | GOLD# | 999888 | BUY | 2026-02-24T18:16:37.496000+00:00 | 2026-02-24T18:17:23.366000+00:00 | 0.5 | 57.50 | M1_HF_Trader |
| 14 | 681075370 | GOLD# | 999888 | SELL | 2026-02-24T18:17:24.199000+00:00 | 2026-02-24T18:17:50.927000+00:00 | 0.5 | -92.50 | M1_HF_Trader |
| 15 | 681077535 | GOLD# | 999888 | SELL | 2026-02-24T18:19:59.077000+00:00 | 2026-02-24T18:20:18.397000+00:00 | 0.4 | 143.20 | M1_HF_Trader |
| 16 | 681080474 | GOLD# | 999888 | BUY | 2026-02-24T18:21:00.979000+00:00 | 2026-02-24T18:23:18.469000+00:00 | 0.5 | 23.50 | M1_HF_Trader |
| 17 | 681082814 | GOLD# | 999888 | BUY | 2026-02-24T18:23:30.182000+00:00 | 2026-02-24T18:30:47.692000+00:00 | 0.6 | -223.20 | M1_HF_Trader |
| 18 | 681089745 | GOLD# | 999888 | BUY | 2026-02-24T18:30:48.708000+00:00 | 2026-02-24T18:33:13.263000+00:00 | 0.5 | 131.50 | M1_HF_Trader |
| 19 | 681093682 | GOLD# | 999888 | SELL | 2026-02-24T18:33:14.465000+00:00 | 2026-02-24T18:33:53.905000+00:00 | 0.6 | 168.00 | M1_HF_Trader |
| 20 | 681095193 | GOLD# | 999888 | BUY | 2026-02-24T18:33:55.157000+00:00 | 2026-02-24T18:33:58.827000+00:00 | 0.7 | -236.60 | M1_HF_Trader |
| 21 | 681096129 | GOLD# | 999888 | SELL | 2026-02-24T18:33:59.452000+00:00 | 2026-02-24T18:35:42.416000+00:00 | 0.5 | -165.50 | M1_HF_Trader |
| 22 | 681099183 | GOLD# | 999888 | SELL | 2026-02-24T18:35:42.684000+00:00 | 2026-02-24T18:37:18.403000+00:00 | 0.4 | -154.40 | M1_HF_Trader |
| 23 | 681101163 | GOLD# | 999888 | BUY | 2026-02-24T18:37:18.851000+00:00 | 2026-02-24T18:37:55.799000+00:00 | 0.3 | 85.80 | M1_HF_Trader |
| 24 | 681103338 | GOLD# | 999888 | SELL | 2026-02-24T18:37:56.508000+00:00 | 2026-02-24T18:40:36.937000+00:00 | 0.3 | -112.80 | M1_HF_Trader |
| 25 | 681108098 | GOLD# | 999888 | SELL | 2026-02-24T18:40:37.274000+00:00 | 2026-02-24T18:43:00.104000+00:00 | 0.2 | 81.40 | M1_HF_Trader |
| 26 | 681112197 | GOLD# | 999888 | SELL | 2026-02-24T18:43:00.916000+00:00 | 2026-02-24T18:46:48.302000+00:00 | 0.2 | 86.60 | M1_HF_Trader |
| 27 | 681117780 | GOLD# | 999888 | SELL | 2026-02-24T18:46:52.395000+00:00 | 2026-02-24T18:49:01.049000+00:00 | 0.3 | 136.80 | M1_HF_Trader |
| 28 | 681121733 | GOLD# | 999888 | BUY | 2026-02-24T18:49:01.976000+00:00 | 2026-02-24T18:51:43.187000+00:00 | 0.4 | -135.20 | M1_HF_Trader |
| 29 | 681127839 | GOLD# | 999888 | SELL | 2026-02-24T18:51:43.778000+00:00 | 2026-02-24T18:54:22.246000+00:00 | 0.3 | -158.70 | M1_HF_Trader |
| 30 | 681132373 | GOLD# | 999888 | BUY | 2026-02-24T18:54:22.589000+00:00 | 2026-02-24T18:59:32.338000+00:00 | 0.2 | 81.60 | M1_HF_Trader |
| 31 | 681138215 | GOLD# | 999888 | SELL | 2026-02-24T18:59:32.943000+00:00 | 2026-02-24T19:01:02.437000+00:00 | 0.3 | -110.10 | M1_HF_Trader |
| 32 | 681140865 | GOLD# | 999888 | SELL | 2026-02-24T19:01:03.122000+00:00 | 2026-02-24T19:04:27.423000+00:00 | 0.2 | -70.20 | M1_HF_Trader |
| 33 | 681145502 | GOLD# | 999888 | SELL | 2026-02-24T19:04:28.505000+00:00 | 2026-02-24T19:07:14.200000+00:00 | 0.2 | -61.60 | M1_HF_Trader |
| 34 | 681149848 | GOLD# | 999888 | BUY | 2026-02-24T19:07:15.416000+00:00 | 2026-02-24T19:10:06.195000+00:00 | 0.2 | 54.40 | M1_HF_Trader |
| 35 | 681154346 | GOLD# | 999888 | BUY | 2026-02-24T19:10:07.353000+00:00 | 2026-02-24T19:11:59.143000+00:00 | 0.2 | 58.00 | M1_HF_Trader |
| 36 | 681160107 | GOLD# | 999888 | SELL | 2026-02-24T19:13:08.364000+00:00 | 2026-02-24T19:17:36.233000+00:00 | 0.3 | -90.30 | M1_HF_Trader |
| 37 | 681165257 | GOLD# | 999888 | SELL | 2026-02-24T19:18:00.512000+00:00 | 2026-02-24T19:20:25.719000+00:00 | 0.2 | -54.00 | M1_HF_Trader |
| 38 | 681171630 | GOLD# | 999888 | BUY | 2026-02-24T19:23:00.852000+00:00 | 2026-02-24T19:25:01.669000+00:00 | 0.2 | -52.40 | M1_HF_Trader |
| 39 | 681175487 | GOLD# | 999888 | BUY | 2026-02-24T19:25:24.511000+00:00 | 2026-02-24T19:26:13.278000+00:00 | 0.1 | 25.10 | M1_HF_Trader |
| 40 | 681176841 | GOLD# | 999888 | BUY | 2026-02-24T19:26:20.385000+00:00 | 2026-02-24T19:40:50.464000+00:00 | 0.2 | 44.60 | M1_HF_Trader |
| 41 | 681187899 | GOLD# | 999888 | SELL | 2026-02-24T19:40:51.401000+00:00 | 2026-02-24T19:50:47.632000+00:00 | 0.3 | 64.20 | M1_HF_Trader |
| 42 | 681193783 | GOLD# | 999888 | SELL | 2026-02-24T19:50:48.458000+00:00 | 2026-02-24T19:55:41.208000+00:00 | 0.3 | -60.90 | M1_HF_Trader |
| 43 | 681196266 | GOLD# | 999888 | BUY | 2026-02-24T19:55:41.630000+00:00 | 2026-02-24T19:57:46.743000+00:00 | 0.3 | 44.40 | M1_HF_Trader |
| 44 | 681197784 | GOLD# | 999888 | BUY | 2026-02-24T19:57:47.131000+00:00 | 2026-02-24T19:59:54.229000+00:00 | 0.3 | 46.50 | M1_HF_Trader |
| 45 | 681200091 | GOLD# | 999888 | SELL | 2026-02-24T19:59:59.696000+00:00 | 2026-02-24T20:00:13.448000+00:00 | 0.4 | -78.80 | M1_HF_Trader |
| 46 | 681201702 | GOLD# | 999888 | SELL | 2026-02-24T20:00:14.108000+00:00 | 2026-02-24T20:02:49.600000+00:00 | 0.3 | -55.50 | M1_HF_Trader |
| 47 | 681204709 | GOLD# | 999888 | SELL | 2026-02-24T20:02:49.946000+00:00 | 2026-02-24T20:05:34.269000+00:00 | 0.2 | -41.20 | M1_HF_Trader |
| 48 | 681208516 | GOLD# | 999888 | SELL | 2026-02-24T20:06:00.161000+00:00 | 2026-02-24T20:12:35.553000+00:00 | 0.2 | 43.80 | M1_HF_Trader |
| 49 | 681214519 | GOLD# | 999888 | SELL | 2026-02-24T20:13:56.204000+00:00 | 2026-02-24T20:14:48.493000+00:00 | 0.2 | 42.80 | M1_HF_Trader |
| 50 | 681215632 | GOLD# | 999888 | BUY | 2026-02-24T20:14:49.028000+00:00 | 2026-02-24T20:19:53.423000+00:00 | 0.2 | -49.00 | M1_HF_Trader |
| 51 | 681221357 | GOLD# | 999888 | BUY | 2026-02-24T20:19:54.385000+00:00 | 2026-02-24T20:19:58.786000+00:00 | 0.2 | -50.60 | M1_HF_Trader |
| 52 | 681221777 | GOLD# | 999888 | BUY | 2026-02-24T20:19:59.701000+00:00 | 2026-02-24T20:24:09.176000+00:00 | 0.1 | -26.60 | M1_HF_Trader |
| 53 | 681225749 | GOLD# | 999888 | SELL | 2026-02-24T20:24:09.494000+00:00 | 2026-02-24T20:26:19.526000+00:00 | 0.1 | -25.20 | M1_HF_Trader |
| 54 | 681227643 | GOLD# | 999888 | SELL | 2026-02-24T20:26:20.106000+00:00 | 2026-02-24T20:27:49.163000+00:00 | 0.1 | 30.70 | M1_HF_Trader |
| 55 | 681229733 | GOLD# | 999888 | SELL | 2026-02-24T20:27:50.287000+00:00 | 2026-02-24T20:30:03.089000+00:00 | 0.1 | -27.70 | M1_HF_Trader |
| 56 | 681231735 | GOLD# | 999888 | SELL | 2026-02-24T20:30:03.923000+00:00 | 2026-02-24T20:34:04.934000+00:00 | 0.1 | 28.90 | M1_HF_Trader |
| 57 | 681234004 | GOLD# | 999888 | SELL | 2026-02-24T20:34:05.630000+00:00 | 2026-02-24T20:38:13.490000+00:00 | 0.1 | -26.50 | M1_HF_Trader |
| 58 | 681237539 | GOLD# | 999888 | SELL | 2026-02-24T20:38:14.391000+00:00 | 2026-02-24T20:48:03.569000+00:00 | 0.1 | 27.80 | M1_HF_Trader |
| 59 | 681242983 | GOLD# | 999888 | SELL | 2026-02-24T20:48:04.465000+00:00 | 2026-02-24T20:49:40.472000+00:00 | 0.1 | -24.20 | M1_HF_Trader |
| 60 | 681243987 | GOLD# | 999888 | SELL | 2026-02-24T20:49:41.720000+00:00 | 2026-02-24T20:52:07.117000+00:00 | 0.1 | -27.20 | M1_HF_Trader |
| 61 | 681245641 | GOLD# | 999888 | SELL | 2026-02-24T20:52:07.444000+00:00 | 2026-02-24T21:00:58.720000+00:00 | 0.1 | 19.60 | M1_HF_Trader |
| 62 | 681252162 | GOLD# | 999888 | SELL | 2026-02-24T21:00:59.029000+00:00 | 2026-02-24T21:02:00.321000+00:00 | 0.1 | 27.10 | M1_HF_Trader |
| 63 | 681253859 | GOLD# | 999888 | BUY | 2026-02-24T21:02:01.960000+00:00 | 2026-02-24T21:05:16.914000+00:00 | 0.1 | -25.00 | M1_HF_Trader |
| 64 | 681256029 | GOLD# | 999888 | BUY | 2026-02-24T21:05:41.433000+00:00 | 2026-02-24T21:09:29.353000+00:00 | 0.1 | -24.30 | M1_HF_Trader |
| 65 | 681257866 | GOLD# | 999888 | BUY | 2026-02-24T21:09:29.976000+00:00 | 2026-02-24T21:09:44.534000+00:00 | 0.1 | -23.10 | M1_HF_Trader |
| 66 | 681258455 | GOLD# | 999888 | BUY | 2026-02-24T21:09:45.396000+00:00 | 2026-02-24T21:10:01.758000+00:00 | 0.1 | -27.90 | M1_HF_Trader |
| 67 | 681407728 | GOLD# | 999888 | BUY | 2026-02-25T02:51:53.990000+00:00 | 2026-02-25T02:56:34.065000+00:00 | 0.5 | 177.00 | M1_HF_Trader |
| 68 | 681409155 | GOLD# | 999888 | SELL | 2026-02-25T02:56:35.126000+00:00 | 2026-02-25T02:57:20.457000+00:00 | 0.7 | -238.00 | M1_HF_Trader |
| 69 | 681410018 | GOLD# | 999888 | SELL | 2026-02-25T02:57:20.830000+00:00 | 2026-02-25T02:59:00.873000+00:00 | 0.6 | -203.40 | M1_HF_Trader |
| 70 | 681411000 | GOLD# | 999888 | SELL | 2026-02-25T02:59:02.121000+00:00 | 2026-02-25T02:59:56.559000+00:00 | 0.5 | 159.00 | M1_HF_Trader |
| 71 | 681411595 | GOLD# | 999888 | SELL | 2026-02-25T02:59:56.893000+00:00 | 2026-02-25T03:00:01.446000+00:00 | 0.6 | -192.60 | M1_HF_Trader |
| 72 | 681411780 | GOLD# | 999888 | SELL | 2026-02-25T03:00:02.204000+00:00 | 2026-02-25T03:00:06.712000+00:00 | 0.4 | 144.40 | M1_HF_Trader |
| 73 | 681411894 | GOLD# | 999888 | SELL | 2026-02-25T03:00:07.493000+00:00 | 2026-02-25T03:00:09.983000+00:00 | 0.5 | -172.50 | M1_HF_Trader |
| 74 | 681411956 | GOLD# | 999888 | SELL | 2026-02-25T03:00:10.781000+00:00 | 2026-02-25T03:00:20.109000+00:00 | 0.4 | 120.00 | M1_HF_Trader |
| 75 | 681412162 | GOLD# | 999888 | BUY | 2026-02-25T03:00:21.125000+00:00 | 2026-02-25T03:00:25.435000+00:00 | 0.5 | 144.50 | M1_HF_Trader |
| 76 | 681412286 | GOLD# | 999888 | SELL | 2026-02-25T03:00:26.425000+00:00 | 2026-02-25T03:00:30.815000+00:00 | 0.5 | 184.00 | M1_HF_Trader |
| 77 | 681412376 | GOLD# | 999888 | BUY | 2026-02-25T03:00:31.728000+00:00 | 2026-02-25T03:00:41.403000+00:00 | 0.6 | -15.60 | M1_HF_Trader |
| 78 | 681412526 | GOLD# | 999888 | SELL | 2026-02-25T03:00:42.083000+00:00 | 2026-02-25T03:00:44.109000+00:00 | 0.6 | 49.20 | M1_HF_Trader |
| 79 | 681412969 | GOLD# | 999888 | SELL | 2026-02-25T03:01:21.823000+00:00 | 2026-02-25T03:02:10.886000+00:00 | 0.7 | 274.40 | M1_HF_Trader |
| 80 | 681413838 | GOLD# | 999888 | BUY | 2026-02-25T03:02:11.150000+00:00 | 2026-02-25T03:02:46.821000+00:00 | 0.8 | 323.20 | M1_HF_Trader |
| 81 | 681414774 | GOLD# | 999888 | SELL | 2026-02-25T03:02:47.763000+00:00 | 2026-02-25T03:03:00.759000+00:00 | 0.9 | -373.50 | M1_HF_Trader |
| 82 | 681415192 | GOLD# | 999888 | SELL | 2026-02-25T03:03:01.131000+00:00 | 2026-02-25T03:03:38.414000+00:00 | 0.7 | -278.60 | M1_HF_Trader |
| 83 | 681416244 | GOLD# | 999888 | SELL | 2026-02-25T03:03:38.727000+00:00 | 2026-02-25T03:05:07.925000+00:00 | 0.5 | -248.00 | M1_HF_Trader |
| 84 | 681419260 | GOLD# | 999888 | SELL | 2026-02-25T03:05:08.940000+00:00 | 2026-02-25T03:07:43.148000+00:00 | 0.4 | -182.80 | M1_HF_Trader |
| 85 | 681422167 | GOLD# | 999888 | SELL | 2026-02-25T03:07:43.715000+00:00 | 2026-02-25T03:09:11.288000+00:00 | 0.3 | -153.30 | M1_HF_Trader |
| 86 | 681424228 | GOLD# | 999888 | SELL | 2026-02-25T03:09:11.804000+00:00 | 2026-02-25T03:11:02.321000+00:00 | 0.2 | 120.20 | M1_HF_Trader |
| 87 | 681426525 | GOLD# | 999888 | SELL | 2026-02-25T03:11:03.159000+00:00 | 2026-02-25T03:14:00.803000+00:00 | 0.2 | -131.60 | M1_HF_Trader |
| 88 | 681429693 | GOLD# | 999888 | SELL | 2026-02-25T03:14:01.197000+00:00 | 2026-02-25T03:15:01.183000+00:00 | 0.2 | -114.60 | M1_HF_Trader |
| 89 | 681432361 | GOLD# | 999888 | SELL | 2026-02-25T03:15:02.040000+00:00 | 2026-02-25T03:19:01.645000+00:00 | 0.1 | -61.00 | M1_HF_Trader |
| 90 | 681437694 | GOLD# | 999888 | BUY | 2026-02-25T03:19:02.682000+00:00 | 2026-02-25T03:21:24.440000+00:00 | 0.1 | 21.00 | M1_HF_Trader |
| 91 | 681441684 | GOLD# | 999888 | BUY | 2026-02-25T03:21:24.710000+00:00 | 2026-02-25T03:21:25.238000+00:00 | 0.1 | 3.90 | M1_HF_Trader |
| 92 | 681441736 | GOLD# | 999888 | BUY | 2026-02-25T03:21:25.977000+00:00 | 2026-02-25T03:23:24.333000+00:00 | 0.1 | -52.20 | M1_HF_Trader |
| 93 | 681444770 | GOLD# | 999888 | BUY | 2026-02-25T03:24:00.745000+00:00 | 2026-02-25T03:28:19.707000+00:00 | 0.1 | 46.30 | M1_HF_Trader |
| 94 | 681447817 | GOLD# | 999888 | BUY | 2026-02-25T03:28:20.480000+00:00 | 2026-02-25T03:36:06.099000+00:00 | 0.2 | 87.80 | M1_HF_Trader |
| 95 | 681453696 | GOLD# | 999888 | SELL | 2026-02-25T03:36:07.314000+00:00 | 2026-02-25T03:36:48.415000+00:00 | 0.2 | 79.40 | M1_HF_Trader |
| 96 | 681454181 | GOLD# | 999888 | BUY | 2026-02-25T03:36:48.970000+00:00 | 2026-02-25T03:37:07.423000+00:00 | 0.2 | -95.20 | M1_HF_Trader |
| 97 | 681454654 | GOLD# | 999888 | SELL | 2026-02-25T03:37:08.401000+00:00 | 2026-02-25T03:42:30.266000+00:00 | 0.2 | -80.40 | M1_HF_Trader |
| 98 | 681457620 | GOLD# | 999888 | SELL | 2026-02-25T03:42:30.867000+00:00 | 2026-02-25T03:43:20.661000+00:00 | 0.2 | 74.60 | M1_HF_Trader |
| 99 | 681458092 | GOLD# | 999888 | SELL | 2026-02-25T03:43:21.583000+00:00 | 2026-02-25T03:48:38.719000+00:00 | 0.2 | -79.40 | M1_HF_Trader |
| 100 | 681461152 | GOLD# | 999888 | SELL | 2026-02-25T03:48:38.998000+00:00 | 2026-02-25T03:52:23.924000+00:00 | 0.2 | 72.60 | M1_HF_Trader |
| 101 | 681463416 | GOLD# | 999888 | SELL | 2026-02-25T03:52:24.348000+00:00 | 2026-02-25T03:53:52.545000+00:00 | 0.3 | -105.00 | M1_HF_Trader |
| 102 | 681464372 | GOLD# | 999888 | SELL | 2026-02-25T03:53:53.497000+00:00 | 2026-02-25T03:56:06.536000+00:00 | 0.2 | 67.00 | M1_HF_Trader |
| 103 | 681465918 | GOLD# | 999888 | BUY | 2026-02-25T03:56:07.049000+00:00 | 2026-02-25T03:57:42.832000+00:00 | 0.2 | -68.60 | M1_HF_Trader |
| 104 | 681467003 | GOLD# | 999888 | SELL | 2026-02-25T03:57:43.312000+00:00 | 2026-02-25T04:00:56.409000+00:00 | 0.2 | -79.00 | M1_HF_Trader |
| 105 | 681469456 | GOLD# | 999888 | BUY | 2026-02-25T04:00:57.364000+00:00 | 2026-02-25T04:01:30.250000+00:00 | 0.1 | 30.10 | M1_HF_Trader |
| 106 | 681470234 | GOLD# | 999888 | SELL | 2026-02-25T04:01:30.889000+00:00 | 2026-02-25T04:02:42.496000+00:00 | 0.1 | 34.40 | M1_HF_Trader |
| 107 | 681471162 | GOLD# | 999888 | BUY | 2026-02-25T04:02:42.827000+00:00 | 2026-02-25T04:05:00.278000+00:00 | 0.2 | 64.00 | M1_HF_Trader |
| 108 | 681472669 | GOLD# | 999888 | SELL | 2026-02-25T04:05:00.563000+00:00 | 2026-02-25T04:10:04.322000+00:00 | 0.2 | -67.60 | M1_HF_Trader |
| 109 | 681476172 | GOLD# | 999888 | SELL | 2026-02-25T04:10:04.936000+00:00 | 2026-02-25T04:13:44.273000+00:00 | 0.2 | 74.80 | M1_HF_Trader |
| 110 | 681479254 | GOLD# | 999888 | SELL | 2026-02-25T04:13:45.407000+00:00 | 2026-02-25T04:14:04.293000+00:00 | 0.2 | -64.00 | M1_HF_Trader |
| 111 | 681479603 | GOLD# | 999888 | SELL | 2026-02-25T04:14:04.843000+00:00 | 2026-02-25T04:14:54.875000+00:00 | 0.2 | -60.80 | M1_HF_Trader |
| 112 | 681480458 | GOLD# | 999888 | SELL | 2026-02-25T04:14:55.614000+00:00 | 2026-02-25T04:16:41.481000+00:00 | 0.1 | -37.20 | M1_HF_Trader |
| 113 | 681483396 | GOLD# | 999888 | SELL | 2026-02-25T04:17:01.101000+00:00 | 2026-02-25T04:20:53.692000+00:00 | 0.1 | 30.30 | M1_HF_Trader |
| 114 | 681486831 | GOLD# | 999888 | SELL | 2026-02-25T04:20:57.793000+00:00 | 2026-02-25T04:22:32.482000+00:00 | 0.2 | 60.20 | M1_HF_Trader |
| 115 | 681488632 | GOLD# | 999888 | SELL | 2026-02-25T04:22:33.038000+00:00 | 2026-02-25T04:25:16.487000+00:00 | 0.2 | -58.60 | M1_HF_Trader |
| 116 | 681491066 | GOLD# | 999888 | SELL | 2026-02-25T04:25:16.909000+00:00 | 2026-02-25T04:35:54.012000+00:00 | 0.1 | 30.80 | M1_HF_Trader |
| 117 | 681496967 | GOLD# | 999888 | SELL | 2026-02-25T04:35:55.245000+00:00 | 2026-02-25T04:50:12.407000+00:00 | 0.2 | 53.20 | M1_HF_Trader |
| 118 | 681509186 | GOLD# | 999888 | SELL | 2026-02-25T04:50:12.986000+00:00 | 2026-02-25T04:50:17.227000+00:00 | 0.2 | 52.40 | M1_HF_Trader |
| 119 | 681509796 | GOLD# | 999888 | SELL | 2026-02-25T04:50:18.277000+00:00 | 2026-02-25T04:51:00.982000+00:00 | 0.3 | 85.50 | M1_HF_Trader |
| 120 | 681511105 | GOLD# | 999888 | SELL | 2026-02-25T04:51:01.944000+00:00 | 2026-02-25T04:51:03.056000+00:00 | 0.3 | 146.70 | M1_HF_Trader |
| 121 | 681511830 | GOLD# | 999888 | SELL | 2026-02-25T04:51:04.228000+00:00 | 2026-02-25T04:51:37.522000+00:00 | 0.3 | -119.40 | M1_HF_Trader |
| 122 | 681513258 | GOLD# | 999888 | SELL | 2026-02-25T04:51:37.832000+00:00 | 2026-02-25T04:51:50.753000+00:00 | 0.3 | -125.10 | M1_HF_Trader |
| 123 | 681513930 | GOLD# | 999888 | SELL | 2026-02-25T04:51:51.219000+00:00 | 2026-02-25T04:57:52.629000+00:00 | 0.2 | -83.80 | M1_HF_Trader |
| 124 | 681518727 | GOLD# | 999888 | SELL | 2026-02-25T04:57:53.010000+00:00 | 2026-02-25T05:00:35.330000+00:00 | 0.1 | -44.10 | M1_HF_Trader |
| 125 | 681521241 | GOLD# | 999888 | SELL | 2026-02-25T05:00:35.839000+00:00 | 2026-02-25T05:00:57.501000+00:00 | 0.1 | -48.90 | M1_HF_Trader |
| 126 | 681522089 | GOLD# | 999888 | SELL | 2026-02-25T05:00:58.302000+00:00 | 2026-02-25T05:04:38.500000+00:00 | 0.1 | 56.60 | M1_HF_Trader |
| 127 | 681524892 | GOLD# | 999888 | SELL | 2026-02-25T05:04:39.709000+00:00 | 2026-02-25T05:54:48.394000+00:00 | 0.1 | 47.40 | M1_HF_Trader |
| 128 | 681554764 | GOLD# | 999888 | SELL | 2026-02-25T05:54:48.768000+00:00 | 2026-02-25T05:55:26.884000+00:00 | 0.2 | -47.80 | M1_HF_Trader |
| 129 | 681555468 | GOLD# | 999888 | SELL | 2026-02-25T05:55:27.391000+00:00 | 2026-02-25T05:59:26.966000+00:00 | 0.2 | -62.80 | M1_HF_Trader |
| 130 | 681557456 | GOLD# | 999888 | BUY | 2026-02-25T05:59:28.040000+00:00 | 2026-02-25T06:01:25.980000+00:00 | 0.1 | -26.10 | M1_HF_Trader |
| 131 | 681558477 | GOLD# | 999888 | SELL | 2026-02-25T06:01:28.627000+00:00 | 2026-02-25T06:04:50.698000+00:00 | 0.9 | -205.20 | M1_HF_Trader |
| 132 | 681560369 | GOLD# | 999888 | SELL | 2026-02-25T06:04:51.880000+00:00 | 2026-02-25T06:06:19.394000+00:00 | 0.6 | 109.20 | M1_HF_Trader |
| 133 | 681561035 | GOLD# | 999888 | BUY | 2026-02-25T06:06:20.041000+00:00 | 2026-02-25T06:08:00.638000+00:00 | 0.7 | -187.60 | M1_HF_Trader |
| 134 | 681562183 | GOLD# | 999888 | SELL | 2026-02-25T06:08:01.355000+00:00 | 2026-02-25T06:08:38.721000+00:00 | 0.6 | 124.20 | M1_HF_Trader |
| 135 | 681563446 | GOLD# | 999888 | BUY | 2026-02-25T06:08:40.012000+00:00 | 2026-02-25T06:10:20.562000+00:00 | 0.7 | -238.70 | M1_HF_Trader |
| 136 | 681565842 | GOLD# | 999888 | BUY | 2026-02-25T06:10:21.338000+00:00 | 2026-02-25T06:11:02.493000+00:00 | 0.4 | 87.20 | M1_HF_Trader |
| 137 | 681566620 | GOLD# | 999888 | SELL | 2026-02-25T06:11:08.109000+00:00 | 2026-02-25T06:11:46.539000+00:00 | 0.5 | -137.00 | M1_HF_Trader |
| 138 | 681567254 | GOLD# | 999888 | SELL | 2026-02-25T06:11:46.804000+00:00 | 2026-02-25T06:12:23.591000+00:00 | 0.4 | -114.00 | M1_HF_Trader |
| 139 | 681568236 | GOLD# | 999888 | SELL | 2026-02-25T06:12:24.437000+00:00 | 2026-02-25T06:17:41.128000+00:00 | 0.3 | -87.90 | M1_HF_Trader |
| 140 | 681572384 | GOLD# | 999888 | SELL | 2026-02-25T06:17:41.983000+00:00 | 2026-02-25T06:20:10.468000+00:00 | 0.2 | 6.40 | M1_HF_Trader |
| 141 | 681574099 | GOLD# | 999888 | BUY | 2026-02-25T06:20:13.801000+00:00 | 2026-02-25T07:27:30.468000+00:00 | 0.1 | 133.90 | M5_HighWin_Trade |
| 142 | 681616745 | GOLD# | 999888 | BUY | 2026-02-25T07:27:31.371000+00:00 | 2026-02-25T07:40:05.660000+00:00 | 0.1 | 16.50 | M5_HighWin_Trade |
| 143 | 681682945 | GOLD# | 999888 | BUY | 2026-02-25T08:17:46.374000+00:00 | 2026-02-25T11:03:46.559000+00:00 | 0.1 | -169.00 | M5_HighWin_Trade |
| 144 | 681847903 | GOLD# | 999888 | SELL | 2026-02-25T11:30:02.806000+00:00 | 2026-02-25T11:37:01.494000+00:00 | 0.2 | -131.60 | EMA_Aggressive |
| 145 | 681861693 | GOLD# | 999888 | BUY | 2026-02-25T11:51:07.887000+00:00 | 2026-02-25T12:15:36.190000+00:00 | 0.1 | -70.60 | EMA_Aggressive |
| 146 | 682526816 | GOLD# | 999888 | BUY | 2026-02-25T21:09:50.237000+00:00 | 2026-02-25T21:12:58.992000+00:00 | 0.02 | 11.56 | M5_Standard_Trad |
| 147 | 685849649 | GOLD# | 999888 | BUY | 2026-03-02T02:53:03.692000+00:00 | 2026-03-02T03:00:02.793000+00:00 | 0.01 | -9.89 | M5_Standard_Trad |
| 148 | 686332638 | GOLD# | 999888 | BUY | 2026-03-02T10:43:44.579000+00:00 | 2026-03-02T10:48:29.245000+00:00 | 0.01 | 11.04 | M5_Standard_Trad |
| 149 | 686981007 | GOLD# | 999888 | SELL | 2026-03-02T17:31:12.640000+00:00 | 2026-03-02T17:56:31.243000+00:00 | 0.01 | 17.82 | M5_Standard_Trad |
| 150 | 687112858 | GOLD# | 999888 | SELL | 2026-03-02T18:26:37.077000+00:00 | 2026-03-02T18:35:36.039000+00:00 | 0.01 | 21.52 | M5_Standard_Trad |
| 151 | 687176797 | GOLD# | 999888 | SELL | 2026-03-02T19:07:08.863000+00:00 | 2026-03-02T21:02:13.437000+00:00 | 0.01 | -13.26 | M5_Standard_Trad |
| 152 | 687397085 | GOLD# | 999888 | BUY | 2026-03-02T22:58:23.714000+00:00 | 2026-03-02T23:31:42.273000+00:00 | 0.01 | -7.26 | M5_Standard_Trad |
| 153 | 687410712 | GOLD# | 999888 | BUY | 2026-03-02T23:32:28.159000+00:00 | 2026-03-02T23:52:21.002000+00:00 | 0.01 | -5.24 | M5_Standard_Trad |
| 154 | 687433381 | GOLD# | 999888 | BUY | 2026-03-03T01:23:21.346000+00:00 | 2026-03-03T01:50:13.041000+00:00 | 0.01 | 8.29 | M5_Standard_Trad |
| 155 | 687486806 | GOLD# | 999888 | BUY | 2026-03-03T02:54:08.317000+00:00 | 2026-03-03T03:00:32.240000+00:00 | 0.01 | 9.36 | M5_Standard_Trad |
| 156 | 687525772 | GOLD# | 999888 | BUY | 2026-03-03T03:44:35.488000+00:00 | 2026-03-03T03:46:43.938000+00:00 | 0.01 | -8.29 | M5_Standard_Trad |
| 157 | 687629545 | GOLD# | 999888 | BUY | 2026-03-03T05:52:02.531000+00:00 | 2026-03-03T06:21:37.143000+00:00 | 0.01 | 6.73 | M5_Standard_Trad |
| 158 | 687667493 | GOLD# | 999888 | BUY | 2026-03-03T06:46:27.516000+00:00 | 2026-03-03T06:54:00.341000+00:00 | 0.02 | -8.56 | M5_Standard_Trad |
| 159 | 688123690 | GOLD# | 999888 | SELL | 2026-03-03T12:27:40.639000+00:00 | 2026-03-03T12:32:42.831000+00:00 | 0.01 | 11.92 | M5_Standard_Trad |
| 160 | 688370186 | GOLD# | 999888 | SELL | 2026-03-03T14:06:13.761000+00:00 | 2026-03-03T14:11:42.393000+00:00 | 0.01 | -18.56 | M5_Standard_Trad |
| 161 | 688421651 | GOLD# | 999888 | SELL | 2026-03-03T14:37:43.764000+00:00 | 2026-03-03T14:56:21.889000+00:00 | 0.01 | -18.22 | M5_Standard_Trad |
| 162 | 688624214 | GOLD# | 999888 | SELL | 2026-03-03T16:08:13.791000+00:00 | 2026-03-03T16:17:50.239000+00:00 | 0.01 | 23.94 | M5_Standard_Trad |
| 163 | 688909237 | GOLD# | 999888 | SELL | 2026-03-03T17:38:00.897000+00:00 | 2026-03-03T17:52:34.943000+00:00 | 0.01 | -17.69 | M5_Standard_Trad |
| 164 | 688977079 | GOLD# | 999888 | SELL | 2026-03-03T18:11:12.558000+00:00 | 2026-03-03T18:22:51.994000+00:00 | 0.01 | -13.15 | M5_Standard_Trad |
| 165 | 689175652 | GOLD# | 999888 | SELL | 2026-03-03T20:01:14.685000+00:00 | 2026-03-03T20:11:34.294000+00:00 | 0.01 | -11.18 | M5_Standard_Trad |
| 166 | 689266984 | GOLD# | 999888 | BUY | 2026-03-03T21:10:16.222000+00:00 | 2026-03-03T21:12:52.744000+00:00 | 0.01 | -10.32 | M5_Standard_Trad |
| 167 | 689351175 | GOLD# | 999888 | BUY | 2026-03-03T22:33:21.848000+00:00 | 2026-03-03T22:41:19.552000+00:00 | 0.01 | -7.72 | M5_Standard_Trad |
| 168 | 689479214 | GOLD# | 999888 | BUY | 2026-03-04T02:01:36.017000+00:00 | 2026-03-04T02:02:44.143000+00:00 | 0.01 | -7.46 | M5_Standard_Trad |
| 169 | 689571466 | GOLD# | 999888 | BUY | 2026-03-04T03:34:15.399000+00:00 | 2026-03-04T03:44:41.891000+00:00 | 0.01 | 19.41 | M5_Standard_Trad |
| 170 | 689626707 | GOLD# | 999888 | BUY | 2026-03-04T04:33:53.478000+00:00 | 2026-03-04T04:35:30.243000+00:00 | 0.01 | -8.13 | M5_Standard_Trad |
| 171 | 689711594 | GOLD# | 999888 | BUY | 2026-03-04T06:19:04.967000+00:00 | 2026-03-04T06:40:51.144000+00:00 | 0.01 | -6.60 | M5_Standard_Trad |
| 172 | 689837603 | GOLD# | 999888 | SELL | 2026-03-04T08:34:39.818000+00:00 | 2026-03-04T09:00:05.842000+00:00 | 0.01 | -11.38 | M5_Standard_Trad |
| 173 | 689921798 | GOLD# | 999888 | BUY | 2026-03-04T10:03:21.282000+00:00 | 2026-03-04T10:04:08.243000+00:00 | 0.01 | -5.09 | M5_Standard_Trad |
| 174 | 689996970 | GOLD# | 999888 | BUY | 2026-03-04T10:59:19.195000+00:00 | 2026-03-04T11:06:48.043000+00:00 | 0.01 | -6.58 | M5_Standard_Trad |
| 175 | 690104579 | GOLD# | 999888 | BUY | 2026-03-04T12:33:26.790000+00:00 | 2026-03-04T13:12:23.189000+00:00 | 0.01 | 10.50 | M5_Standard_Trad |
| 176 | 690178411 | GOLD# | 999888 | BUY | 2026-03-04T13:42:29.186000+00:00 | 2026-03-04T14:02:54.890000+00:00 | 0.01 | 7.14 | M5_Standard_Trad |
| 177 | 690210819 | GOLD# | 999888 | BUY | 2026-03-04T14:16:04.387000+00:00 | 2026-03-04T14:16:46.244000+00:00 | 0.01 | -5.74 | M5_Standard_Trad |
| 178 | 690284273 | GOLD# | 999888 | SELL | 2026-03-04T15:01:07.724000+00:00 | 2026-03-04T15:09:53.300000+00:00 | 0.01 | -7.00 | M5_Standard_Trad |
| 179 | 690578487 | GOLD# | 999888 | SELL | 2026-03-04T17:35:02.590000+00:00 | 2026-03-04T17:41:54.290000+00:00 | 0.01 | 13.76 | M5_Standard_Trad |
| 180 | 690908442 | GOLD# | 999888 | SELL | 2026-03-04T21:00:30.706000+00:00 | 2026-03-04T21:10:41.144000+00:00 | 0.01 | 7.13 | M5_Standard_Trad |
| 181 | 690936534 | GOLD# | 999888 | SELL | 2026-03-04T21:48:12.997000+00:00 | 2026-03-04T21:55:39.443000+00:00 | 0.01 | -4.58 | M5_Standard_Trad |
| 182 | 691147959 | GOLD# | 999888 | BUY | 2026-03-05T05:30:17.886000+00:00 | 2026-03-05T05:33:55.490000+00:00 | 0.01 | 5.77 | M5_Standard_Trad |
| 183 | 691315949 | GOLD# | 999888 | SELL | 2026-03-05T08:40:33.913000+00:00 | 2026-03-05T08:56:30.245000+00:00 | 0.01 | -7.05 | M5_Standard_Trad |
| 184 | 691450826 | GOLD# | 999888 | SELL | 2026-03-05T10:36:01.604000+00:00 | 2026-03-05T10:41:57.499000+00:00 | 0.01 | -6.73 | M5_Standard_Trad |
| 185 | 691521603 | GOLD# | 999888 | BUY | 2026-03-05T11:32:36.286000+00:00 | 2026-03-05T11:39:57.093000+00:00 | 0.01 | -9.15 | M5_Standard_Trad |
| 186 | 692145932 | GOLD# | 999888 | SELL | 2026-03-05T17:59:45.312000+00:00 | 2026-03-05T18:05:59.289000+00:00 | 0.01 | 13.27 | M5_Standard_Trad |
| 187 | 692275604 | GOLD# | 999888 | SELL | 2026-03-05T19:05:03.729000+00:00 | 2026-03-05T19:28:59.141000+00:00 | 0.01 | 10.52 | M5_Standard_Trad |
| 188 | 692607710 | GOLD# | 999888 | BUY | 2026-03-06T01:53:35.398000+00:00 | 2026-03-06T02:00:10.547000+00:00 | 0.01 | -7.20 | M5_Standard_Trad |
| 189 | 692824101 | GOLD# | 999888 | BUY | 2026-03-06T06:25:36.122000+00:00 | 2026-03-06T06:33:07.042000+00:00 | 0.02 | 6.98 | M5_Standard_Trad |
| 190 | 692842385 | GOLD# | 999888 | BUY | 2026-03-06T06:57:55.953000+00:00 | 2026-03-06T07:00:20.144000+00:00 | 0.02 | -6.82 | M5_Standard_Trad |
| 191 | 692976501 | GOLD# | 999888 | SELL | 2026-03-06T09:27:04.201000+00:00 | 2026-03-06T09:28:37.873000+00:00 | 0.01 | 6.41 | M5_Standard_Trad |
| 192 | 693755659 | GOLD# | 999888 | BUY | 2026-03-06T17:50:52.240000+00:00 | 2026-03-06T18:40:05.488000+00:00 | 0.02 | -21.76 | M5_Standard_Trad |
| 193 | 693828233 | GOLD# | 999888 | BUY | 2026-03-06T18:40:06.262000+00:00 | 2026-03-06T18:43:24.343000+00:00 | 0.03 | 31.92 | M5_Standard_Trad |
| 194 | 693910983 | GOLD# | 999888 | BUY | 2026-03-06T19:46:00.429000+00:00 | 2026-03-06T20:01:22.989000+00:00 | 0.04 | 32.44 | M5_Standard_Trad |
| 195 | 694006777 | GOLD# | 999888 | BUY | 2026-03-06T21:38:07.643000+00:00 | 2026-03-06T22:04:52.698000+00:00 | 0.12 | -55.80 | M5_Standard_Trad |
| 196 | 694598058 | GOLD# | 999888 | SELL | 2026-03-09T03:14:13.953000+00:00 | 2026-03-09T04:10:42.339000+00:00 | 0.01 | -21.09 | M5_Standard_Trad |
| 197 | 694788830 | GOLD# | 999888 | BUY | 2026-03-09T06:46:44.996000+00:00 | 2026-03-09T06:59:43.193000+00:00 | 0.05 | 24.80 | M5_Standard_Trad |
| 198 | 694910325 | GOLD# | 999888 | BUY | 2026-03-09T08:36:09.548000+00:00 | 2026-03-09T08:43:26.790000+00:00 | 0.03 | -20.25 | M5_Standard_Trad |
| 199 | 695153800 | GOLD# | 999888 | BUY | 2026-03-09T11:42:54.877000+00:00 | 2026-03-09T11:44:54.041000+00:00 | 0.02 | -16.72 | M5_Standard_Trad |
| 200 | 696087763 | GOLD# | 999888 | BUY | 2026-03-10T01:44:55.792000+00:00 | 2026-03-10T02:01:00.091000+00:00 | 0.04 | -21.88 | M5_Standard_Trad |
| 201 | 696258234 | GOLD# | 999888 | BUY | 2026-03-10T04:56:17.698000+00:00 | 2026-03-10T04:59:05.538000+00:00 | 0.03 | -17.22 | M5_Standard_Trad |
| 202 | 696397522 | GOLD# | 999888 | BUY | 2026-03-10T08:28:43.314000+00:00 | 2026-03-10T08:29:23.942000+00:00 | 0.05 | 26.00 | M5_Standard_Trad |
| 203 | 696539889 | GOLD# | 999888 | BUY | 2026-03-10T11:00:30.769000+00:00 | 2026-03-10T11:12:26.740000+00:00 | 0.03 | 24.03 | M5_Standard_Trad |
| 204 | 696905326 | GOLD# | 999888 | BUY | 2026-03-10T15:46:05.176000+00:00 | 2026-03-10T15:56:36.744000+00:00 | 0.02 | 30.14 | M5_Standard_Trad |
| 205 | 697222170 | GOLD# | 999888 | BUY | 2026-03-10T19:18:41.720000+00:00 | 2026-03-10T19:29:06.240000+00:00 | 0.04 | 28.32 | M5_Standard_Trad |
| 206 | 697380531 | GOLD# | 999888 | SELL | 2026-03-10T21:23:09.561000+00:00 | 2026-03-10T21:30:20.989000+00:00 | 0.04 | 34.60 | M5_Standard_Trad |
| 207 | 697570010 | GOLD# | 999888 | BUY | 2026-03-11T03:58:30.030000+00:00 | 2026-03-11T04:01:14.894000+00:00 | 0.05 | -28.95 | M5_Standard_Trad |
| 208 | 697617012 | GOLD# | 999888 | BUY | 2026-03-11T05:23:09.191000+00:00 | 2026-03-11T05:27:12.219000+00:00 | 0.07 | -21.84 | M5_Standard_Trad |
| 209 | 697714852 | GOLD# | 999888 | SELL | 2026-03-11T08:12:04.163000+00:00 | 2026-03-11T08:13:26.139000+00:00 | 0.06 | -21.12 | M5_Standard_Trad |
| 210 | 707722441 | GOLD# | 999888 | BUY | 2026-03-20T03:00:47.104000+00:00 | 2026-03-20T03:03:05.488000+00:00 | 0.03 | 31.77 | M5_Standard_Trad |
| 211 | 711546265 | GOLD# | 999888 | SELL | 2026-03-23T18:15:01.286000+00:00 | 2026-03-23T20:43:40.491000+00:00 | 0.01 | -77.53 | M5_Pullback |
| 212 | 711832718 | GOLD# | 999888 | SELL | 2026-03-23T21:06:58.672000+00:00 | 2026-03-24T00:06:12.689000+00:00 | 0.01 | 57.55 | M5_Pullback |
| 213 | 711941191 | GOLD# | 999888 | SELL | 2026-03-24T00:06:13.347000+00:00 | 2026-03-24T00:52:32.242000+00:00 | 0.01 | -54.18 | M5_Pullback |
| 214 | 711992659 | GOLD# | 999888 | SELL | 2026-03-24T01:40:41.851000+00:00 | 2026-03-24T02:27:43.691000+00:00 | 0.01 | 41.15 | M5_Pullback |
| 215 | 712139832 | GOLD# | 999888 | SELL | 2026-03-24T04:25:00.597000+00:00 | 2026-03-24T04:30:32.886000+00:00 | 0.01 | -19.67 | M5_Pullback |
| 216 | 712174443 | GOLD# | 999888 | SELL | 2026-03-24T05:02:06.477000+00:00 | 2026-03-24T08:22:09.588000+00:00 | 0.01 | -30.30 | M5_Pullback |
| 217 | 712572150 | GOLD# | 999888 | SELL | 2026-03-24T10:00:26.561000+00:00 | 2026-03-24T12:55:58.645000+00:00 | 0.01 | -32.61 | M5_Pullback |
| 218 | 712823599 | GOLD# | 999888 | SELL | 2026-03-24T13:01:35.538000+00:00 | 2026-03-24T13:01:41.698000+00:00 | 0.01 | 33.45 | M5_Pullback |
| 219 | 712838830 | GOLD# | 999888 | SELL | 2026-03-24T13:06:45.216000+00:00 | 2026-03-24T15:34:22.641000+00:00 | 0.01 | 54.09 | M5_Pullback |
| 220 | 713457835 | GOLD# | 999888 | SELL | 2026-03-24T17:10:43.609000+00:00 | 2026-03-24T22:24:00.318000+00:00 | 0.01 | -38.40 | M5_Pullback |
| 221 | 714006753 | GOLD# | 999888 | SELL | 2026-03-25T00:32:52.997000+00:00 | 2026-03-25T01:16:20.590000+00:00 | 0.01 | -32.87 | M5_Pullback |
| 222 | 714214961 | GOLD# | 999888 | BUY | 2026-03-25T05:00:12.559000+00:00 | 2026-03-25T05:03:45.149000+00:00 | 0.03 | -19.56 | M5_Pullback |
| 223 | 714297099 | GOLD# | 999888 | BUY | 2026-03-25T06:56:32.030000+00:00 | 2026-03-25T07:17:33.690000+00:00 | 0.02 | -16.62 | M5_Pullback |
| 224 | 714609802 | GOLD# | 999888 | BUY | 2026-03-25T11:35:39.678000+00:00 | 2026-03-25T11:38:12.141000+00:00 | 0.03 | -18.30 | M5_Pullback |
| 225 | 714655854 | GOLD# | 999888 | BUY | 2026-03-25T12:00:49.709000+00:00 | 2026-03-25T14:31:43.690000+00:00 | 0.01 | -31.56 | M5_Pullback |
| 226 | 714916324 | GOLD# | 999888 | BUY | 2026-03-25T15:03:21.059000+00:00 | 2026-03-25T16:06:07.150000+00:00 | 0.01 | -9.60 | M5_Pullback |
| 227 | 716231187 | GOLD# | 888888 | SELL | 2026-03-26T11:00:02.050000+00:00 | 2026-03-27T07:34:28.338000+00:00 | 0.01 | -31.18 | V8_Initial |
| 228 | 717677264 | GOLD# | 888888 | SELL | 2026-03-27T09:04:27.367000+00:00 | 2026-03-27T16:03:34.243000+00:00 | 0.01 | -2.05 | V8_Initial |
| 229 | 718243844 | GOLD# | 888888 | SELL | 2026-03-27T16:06:39.290000+00:00 | 2026-03-27T16:12:24.097000+00:00 | 0.01 | -9.85 | V8_Initial |
| 230 | 718454008 | GOLD# | 888888 | BUY | 2026-03-27T17:21:39.716000+00:00 | 2026-03-27T19:27:22.792000+00:00 | 0.01 | -61.88 | V8_Initial |
| 231 | 720005900 | GOLD# | 888888 | BUY | 2026-03-30T14:44:52.486000+00:00 | 2026-03-30T22:00:48.688000+00:00 | 0.01 | -63.74 | V8_Initial |
| 232 | 721051169 | GOLD# | 888888 | BUY | 2026-03-31T04:24:57.370000+00:00 | 2026-04-01T05:36:25.635000+00:00 | 0.01 | 96.71 | V8_Initial |
| 233 | 722576697 | GOLD# | 888888 | BUY | 2026-04-01T02:00:02.886000+00:00 | 2026-04-01T05:36:25.635000+00:00 | 0.01 | 1.19 | V8_Addon |
| 234 | 722622734 | GOLD# | 888888 | BUY | 2026-04-01T03:18:34.161000+00:00 | 2026-04-01T05:36:25.634000+00:00 | 0.01 | -30.55 | V8_Addon |
| 235 | 735816411 | GOLD# | 20260410 | BUY | 2026-04-14T04:07:53.436000+00:00 | 2026-04-14T17:42:56.749000+00:00 | 0.1 | 265.30 | V8_RAMPAGE |
| 236 | 736744145 | GOLD# | 20260410 | BUY | 2026-04-14T17:55:18.363000+00:00 | 2026-04-14T19:33:56.915000+00:00 | 0.01 | 13.59 | V8_LIVE_TP |
| 237 | 736888305 | GOLD# | 20260410 | BUY | 2026-04-14T19:40:49.221000+00:00 | 2026-04-16T17:40:50.912000+00:00 | 0.01 | -41.73 | V8_LIVE_TP |
| 238 | 739694375 | GOLD# | 20260410 | SELL | 2026-04-17T04:12:21.004000+00:00 | 2026-04-17T07:58:53.949000+00:00 | 0.01 | -32.57 | V8_LIVE_TP |
| 239 | 740387266 | GOLD# | 20260410 | BUY | 2026-04-17T16:06:37.177000+00:00 | 2026-04-17T17:54:54.800000+00:00 | 0.01 | 26.48 | V8_LIVE_TP |
| 240 | 742958787 | GOLD# | 20260410 | SELL | 2026-04-21T09:00:07.985000+00:00 | 2026-04-21T17:44:52.791000+00:00 | 0.01 | 33.67 | V8_LIVE_TP |
| 241 | 743666388 | GOLD# | 20260410 | SELL | 2026-04-21T17:44:54.057000+00:00 | 2026-04-21T22:41:57.394000+00:00 | 0.01 | 55.68 | V8_LIVE_TP |
| 242 | 744140002 | GOLD# | 20260410 | SELL | 2026-04-21T22:41:58.319000+00:00 | 2026-04-22T03:00:20.289000+00:00 | 0.01 | -51.88 | V8_LIVE_TP |
| 243 | 745457760 | GOLD# | 20260410 | SELL | 2026-04-23T02:01:26.799000+00:00 | 2026-04-23T03:52:06.695000+00:00 | 0.01 | -29.42 | V8_LIVE_TP |
| 244 | 745749861 | GOLD# | 20260410 | SELL | 2026-04-23T08:30:47.577000+00:00 | 2026-04-23T15:01:43.843000+00:00 | 0.01 | -35.67 | V8_LIVE_TP |
| 245 | 746885997 | GOLD# | 20260410 | SELL | 2026-04-23T20:42:13.640000+00:00 | 2026-04-24T17:05:43.090000+00:00 | 0.01 | -41.33 | V8_LIVE_TP |
| 246 | 749421840 | GOLD# | 20260410 | SELL | 2026-04-27T16:35:25.396000+00:00 | 2026-04-27T16:52:56.005000+00:00 | 0.01 | -3.20 | V8_QUICK_SCALP |
| 247 | 749513682 | GOLD# | 20260410 | SELL | 2026-04-27T17:27:16.342000+00:00 | 2026-04-27T17:36:01.741000+00:00 | 0.01 | -5.53 | V8_HF_FIX |
| 248 | 749567465 | GOLD# | 20260410 | SELL | 2026-04-27T17:53:33.258000+00:00 | 2026-04-27T18:01:38.747000+00:00 | 0.01 | 7.42 | V8_HF_FIX |
| 249 | 749592832 | GOLD# | 20260410 | SELL | 2026-04-27T18:01:39.472000+00:00 | 2026-04-27T18:05:02.390000+00:00 | 0.01 | 7.65 | V8_HF_FIX |
| 250 | 749615434 | GOLD# | 20260410 | SELL | 2026-04-27T18:05:03.190000+00:00 | 2026-04-27T18:10:19.140000+00:00 | 0.01 | -6.45 | V8_HF_FIX |
| 251 | 749711139 | GOLD# | 20260410 | SELL | 2026-04-27T19:00:52.402000+00:00 | 2026-04-27T19:07:20.892000+00:00 | 0.01 | -5.62 | V8_HF_FIX |
| 252 | 749773338 | GOLD# | 20260410 | SELL | 2026-04-27T20:06:01.587000+00:00 | 2026-04-27T20:06:53.476000+00:00 | 0.01 | -1.98 | V8_HF_FIX |
| 253 | 749776256 | GOLD# | 20260410 | SELL | 2026-04-27T20:10:15.030000+00:00 | 2026-04-27T20:18:27.291000+00:00 | 0.01 | 3.56 | V8_HF_FIX |
| 254 | 749785267 | GOLD# | 20260410 | SELL | 2026-04-27T20:18:28.153000+00:00 | 2026-04-27T20:21:19.238000+00:00 | 0.01 | -3.34 | V8_HF_FIX |
| 255 | 749807899 | GOLD# | 20260410 | BUY | 2026-04-27T20:35:01.134000+00:00 | 2026-04-27T20:39:19.041000+00:00 | 0.01 | -3.76 | V8_HF_FIX |
| 256 | 749874401 | GOLD# | 20260410 | SELL | 2026-04-27T22:35:41.378000+00:00 | 2026-04-27T22:35:46.690000+00:00 | 0.01 | -0.40 | V8_HF_FIX |
| 257 | 749903407 | GOLD# | 20260410 | BUY | 2026-04-28T01:05:40.353000+00:00 | 2026-04-28T01:06:07.244000+00:00 | 0.01 | -2.13 | V8_HF_FIX |
| 258 | 749906862 | GOLD# | 20260410 | BUY | 2026-04-28T01:10:01.809000+00:00 | 2026-04-28T01:17:52.442000+00:00 | 0.01 | -1.83 | V8_HF_FIX |
| 259 | 749924232 | GOLD# | 20260410 | BUY | 2026-04-28T02:14:16.759000+00:00 | 2026-04-28T02:35:25.042000+00:00 | 0.01 | 2.66 | V8_HF_FIX |
| 260 | 749929058 | GOLD# | 20260410 | BUY | 2026-04-28T02:35:25.573000+00:00 | 2026-04-28T02:49:26.700000+00:00 | 0.01 | 2.06 | V8_HF_FIX |
| 261 | 749934103 | GOLD# | 20260410 | BUY | 2026-04-28T02:49:26.993000+00:00 | 2026-04-28T02:58:16.740000+00:00 | 0.01 | -1.86 | V8_HF_FIX |
| 262 | 749937871 | GOLD# | 20260410 | BUY | 2026-04-28T03:01:34.193000+00:00 | 2026-04-28T03:05:09.192000+00:00 | 0.01 | 2.54 | V8_HF_FIX |
| 263 | 749940700 | GOLD# | 20260410 | BUY | 2026-04-28T03:05:10.068000+00:00 | 2026-04-28T03:09:40.591000+00:00 | 0.01 | 2.98 | V8_HF_FIX |
| 264 | 749945222 | GOLD# | 20260410 | BUY | 2026-04-28T03:11:13.650000+00:00 | 2026-04-28T03:13:34.240000+00:00 | 0.01 | -2.32 | V8_HF_FIX |
| 265 | 749980150 | GOLD# | 20260410 | SELL | 2026-04-28T04:33:50.754000+00:00 | 2026-04-28T04:37:07.442000+00:00 | 0.01 | -3.71 | V8_HF_FIX |
| 266 | 749990503 | GOLD# | 20260410 | SELL | 2026-04-28T04:50:28.612000+00:00 | 2026-04-28T04:56:02.500000+00:00 | 0.01 | 4.95 | V8_HF_FIX |
| 267 | 749997302 | GOLD# | 20260410 | SELL | 2026-04-28T04:56:03.368000+00:00 | 2026-04-28T04:57:59.643000+00:00 | 0.01 | 4.93 | V8_HF_FIX |
| 268 | 750006304 | GOLD# | 20260410 | SELL | 2026-04-28T05:00:01.227000+00:00 | 2026-04-28T05:05:17.495000+00:00 | 0.01 | -4.69 | V8_HF_FIX |
| 269 | 750045351 | GOLD# | 20260410 | SELL | 2026-04-28T05:56:24.938000+00:00 | 2026-04-28T06:07:24.440000+00:00 | 0.01 | -4.51 | V8_HF_FIX |
| 270 | 750077504 | GOLD# | 20260410 | SELL | 2026-04-28T06:55:05.082000+00:00 | 2026-04-28T07:32:53.479000+00:00 | 0.01 | 0.39 | V8_HF_FIX |
| 271 | 750110458 | GOLD# | 20260410 | SELL | 2026-04-28T08:00:36.073000+00:00 | 2026-04-28T08:03:45.492000+00:00 | 0.01 | 2.76 | V8_HF_FIX |
| 272 | 750122461 | GOLD# | 20260410 | SELL | 2026-04-28T08:06:16.667000+00:00 | 2026-04-28T08:06:19.530000+00:00 | 0.01 | 6.94 | V8_HF_FIX |
| 273 | 750161125 | GOLD# | 20260410 | SELL | 2026-04-28T08:30:18.197000+00:00 | 2026-04-28T08:30:38.096000+00:00 | 0.01 | 5.82 | V8_HF_FIX |
| 274 | 750175615 | GOLD# | 20260410 | SELL | 2026-04-28T08:35:10.627000+00:00 | 2026-04-28T08:40:01.295000+00:00 | 0.01 | 8.13 | V8_HF_FIX |
| 275 | 750186619 | GOLD# | 20260410 | SELL | 2026-04-28T08:40:02.202000+00:00 | 2026-04-28T08:44:45.442000+00:00 | 0.01 | 7.77 | V8_HF_FIX |
| 276 | 750203676 | GOLD# | 20260410 | SELL | 2026-04-28T08:45:43.316000+00:00 | 2026-04-28T08:47:34.189000+00:00 | 0.01 | -6.31 | V8_HF_FIX |
| 277 | 750256651 | GOLD# | 20260410 | SELL | 2026-04-28T09:23:28.773000+00:00 | 2026-04-28T09:27:47.040000+00:00 | 0.01 | -7.34 | V8_HF_FIX |
| 278 | 750292195 | GOLD# | 20260410 | SELL | 2026-04-28T09:52:32.332000+00:00 | 2026-04-28T09:57:01.991000+00:00 | 0.01 | -6.86 | V8_HF_FIX |
| 279 | 750353378 | GOLD# | 20260410 | SELL | 2026-04-28T10:50:50.123000+00:00 | 2026-04-28T10:57:27.563000+00:00 | 0.01 | -4.62 | V8_HF_FIX |
| 280 | 750377762 | GOLD# | 20260410 | SELL | 2026-04-28T11:02:15.888000+00:00 | 2026-04-28T11:29:02.887000+00:00 | 0.01 | -4.15 | V8_HF_FIX |
| 281 | 750471262 | GOLD# | 20260410 | SELL | 2026-04-28T12:20:10.244000+00:00 | 2026-04-28T12:22:31.764000+00:00 | 0.01 | 5.79 | V8_HF_FIX |
| 282 | 750485982 | GOLD# | 20260410 | SELL | 2026-04-28T12:25:44.012000+00:00 | 2026-04-28T12:28:30.438000+00:00 | 0.01 | -5.34 | V8_HF_FIX |
| 283 | 750492683 | GOLD# | 20260410 | SELL | 2026-04-28T12:30:31.311000+00:00 | 2026-04-28T12:57:44.345000+00:00 | 0.01 | 6.58 | V8_HF_FIX |
| 284 | 750535019 | GOLD# | 20260410 | SELL | 2026-04-28T12:57:45.023000+00:00 | 2026-04-28T13:01:15.191000+00:00 | 0.01 | -5.71 | V8_HF_FIX |
| 285 | 750597499 | GOLD# | 20260410 | SELL | 2026-04-28T13:58:17.138000+00:00 | 2026-04-28T14:11:21.443000+00:00 | 0.01 | 5.82 | V8_HF_FIX |
| 286 | 750617504 | GOLD# | 20260410 | SELL | 2026-04-28T14:11:21.995000+00:00 | 2026-04-28T14:31:14.645000+00:00 | 0.01 | 5.19 | V8_HF_FIX |
| 287 | 750651983 | GOLD# | 20260410 | SELL | 2026-04-28T14:31:15.512000+00:00 | 2026-04-28T14:36:06.452000+00:00 | 0.01 | 6.26 | V8_HF_FIX |
| 288 | 750664437 | GOLD# | 20260410 | SELL | 2026-04-28T14:36:07.082000+00:00 | 2026-04-28T14:37:08.987000+00:00 | 0.01 | 7.27 | V8_HF_FIX |
| 289 | 750684927 | GOLD# | 20260410 | SELL | 2026-04-28T14:40:30.193000+00:00 | 2026-04-28T14:49:14.240000+00:00 | 0.01 | 8.11 | V8_HF_FIX |
| 290 | 750711397 | GOLD# | 20260410 | SELL | 2026-04-28T14:49:15.265000+00:00 | 2026-04-28T15:04:01.289000+00:00 | 0.01 | -7.86 | V8_HF_FIX |
| 291 | 750920996 | GOLD# | 20260410 | SELL | 2026-04-28T16:31:47.379000+00:00 | 2026-04-28T16:33:47.488000+00:00 | 0.01 | -9.60 | V8_HF_FIX |
| 292 | 750981363 | GOLD# | 20260410 | SELL | 2026-04-28T17:02:30.546000+00:00 | 2026-04-28T17:17:37.926000+00:00 | 0.01 | -6.33 | V8_HF_FIX |
| 293 | 751035796 | GOLD# | 20260410 | SELL | 2026-04-28T17:36:20.714000+00:00 | 2026-04-28T17:55:51.135000+00:00 | 0.01 | -2.65 | V8_HF_FIX |
| 294 | 751145579 | GOLD# | 20260410 | BUY | 2026-04-28T18:49:20.914000+00:00 | 2026-04-28T19:17:09.165000+00:00 | 0.01 | -1.02 | V8_HF_FIX |
| 295 | 751198969 | GOLD# | 20260410 | BUY | 2026-04-28T19:45:49.808000+00:00 | 2026-04-28T19:52:15.192000+00:00 | 0.01 | 5.08 | V8_HF_FIX |
| 296 | 751207087 | GOLD# | 20260410 | BUY | 2026-04-28T19:52:16.178000+00:00 | 2026-04-28T20:16:45.287000+00:00 | 0.01 | -4.38 | V8_HF_FIX |
| 297 | 751238145 | GOLD# | 20260410 | BUY | 2026-04-28T20:24:46.755000+00:00 | 2026-04-28T20:42:05.891000+00:00 | 0.01 | 5.60 | V8_HF_FIX |
| 298 | 751255376 | GOLD# | 20260410 | BUY | 2026-04-28T20:42:06.904000+00:00 | 2026-04-28T20:52:03.544000+00:00 | 0.01 | -4.99 | V8_HF_FIX |
| 299 | 751332325 | GOLD# | 20260410 | BUY | 2026-04-28T22:39:38.891000+00:00 | 2026-04-28T22:48:14.558000+00:00 | 0.01 | -2.12 | V8_HF_FIX |
| 300 | 751352914 | GOLD# | 20260410 | SELL | 2026-04-28T23:20:30.422000+00:00 | 2026-04-28T23:23:19.469000+00:00 | 0.01 | -0.49 | V8_HF_FIX |
| 301 | 751356052 | GOLD# | 20260410 | SELL | 2026-04-28T23:25:39.088000+00:00 | 2026-04-28T23:29:09.041000+00:00 | 0.01 | -2.56 | V8_HF_FIX |
| 302 | 751375327 | GOLD# | 20260410 | SELL | 2026-04-29T01:45:23.680000+00:00 | 2026-04-29T01:46:22.140000+00:00 | 0.01 | -2.54 | V8_HF_FIX |
| 303 | 751376086 | GOLD# | 20260410 | SELL | 2026-04-29T01:51:22.786000+00:00 | 2026-04-29T01:53:48.091000+00:00 | 0.01 | -2.42 | V8_HF_FIX |
| 304 | 751377090 | GOLD# | 20260410 | SELL | 2026-04-29T01:57:57.245000+00:00 | 2026-04-29T02:12:31.786000+00:00 | 0.01 | 3.00 | V8_HF_FIX |
| 305 | 751382100 | GOLD# | 20260410 | SELL | 2026-04-29T02:12:32.771000+00:00 | 2026-04-29T02:14:29.357000+00:00 | 0.01 | -2.31 | V8_HF_FIX |
| 306 | 751388677 | GOLD# | 20260410 | SELL | 2026-04-29T02:36:25.170000+00:00 | 2026-04-29T02:45:34.891000+00:00 | 0.01 | -2.34 | V8_HF_FIX |
| 307 | 751398899 | GOLD# | 20260410 | BUY | 2026-04-29T03:00:54.087000+00:00 | 2026-04-29T03:00:55.328000+00:00 | 0.01 | -0.40 | V8_HF_FIX |
| 308 | 751405086 | GOLD# | 20260410 | BUY | 2026-04-29T03:05:41.686000+00:00 | 2026-04-29T03:17:54.444000+00:00 | 0.01 | -3.38 | V8_HF_FIX |
| 309 | 751441746 | GOLD# | 20260410 | SELL | 2026-04-29T04:04:25.543000+00:00 | 2026-04-29T04:04:26.799000+00:00 | 0.01 | -0.38 | V8_HF_FIX |
| 310 | 751446942 | GOLD# | 20260410 | SELL | 2026-04-29T04:08:03.600000+00:00 | 2026-04-29T04:11:35.839000+00:00 | 0.01 | -5.91 | V8_HF_FIX |
| 311 | 751502364 | GOLD# | 20260410 | BUY | 2026-04-29T05:17:43+00:00 | 2026-04-29T05:39:41.649000+00:00 | 0.01 | -6.67 | V8_HF_FIX |
| 312 | 751533823 | GOLD# | 20260410 | BUY | 2026-04-29T06:13:35.342000+00:00 | 2026-04-29T06:27:14.039000+00:00 | 0.01 | -4.58 | V8_HF_FIX |
| 313 | 751566725 | GOLD# | 20260410 | BUY | 2026-04-29T07:12:20.768000+00:00 | 2026-04-29T07:25:25.416000+00:00 | 0.01 | -2.85 | V8_HF_FIX |
| 314 | 751577545 | GOLD# | 20260410 | BUY | 2026-04-29T07:30:40.902000+00:00 | 2026-04-29T08:03:45.243000+00:00 | 0.01 | 3.58 | V8_HF_FIX |
| 315 | 751595633 | GOLD# | 20260410 | BUY | 2026-04-29T08:03:46.156000+00:00 | 2026-04-29T08:05:02.093000+00:00 | 0.01 | -3.00 | V8_HF_FIX |
| 316 | 751621760 | GOLD# | 20260410 | SELL | 2026-04-29T08:35:55.804000+00:00 | 2026-04-29T08:36:43.588000+00:00 | 0.01 | -1.43 | V8_HF_FIX |
| 317 | 751637608 | GOLD# | 20260410 | SELL | 2026-04-29T08:56:38.559000+00:00 | 2026-04-29T09:01:04.291000+00:00 | 0.01 | -3.63 | V8_HF_FIX |
| 318 | 751656769 | GOLD# | 20260410 | SELL | 2026-04-29T09:11:16.109000+00:00 | 2026-04-29T09:19:14.643000+00:00 | 0.01 | 5.65 | V8_HF_FIX |
| 319 | 751666695 | GOLD# | 20260410 | SELL | 2026-04-29T09:19:15.353000+00:00 | 2026-04-29T10:03:08.178000+00:00 | 0.01 | -1.54 | V8_HF_FIX |
| 320 | 751714186 | GOLD# | 20260410 | SELL | 2026-04-29T10:09:21.506000+00:00 | 2026-04-29T10:25:37.789000+00:00 | 0.01 | 6.05 | V8_HF_FIX |
| 321 | 751735332 | GOLD# | 20260410 | SELL | 2026-04-29T10:25:38.945000+00:00 | 2026-04-29T10:33:07.561000+00:00 | 0.01 | -4.56 | V8_HF_FIX |
| 322 | 751762018 | GOLD# | 20260410 | SELL | 2026-04-29T10:46:23.875000+00:00 | 2026-04-29T11:01:02.187000+00:00 | 0.01 | -4.35 | V8_HF_FIX |
| 323 | 751786105 | GOLD# | 20260410 | SELL | 2026-04-29T11:05:40.249000+00:00 | 2026-04-29T11:20:19.713000+00:00 | 0.01 | -3.32 | V8_HF_FIX |
| 324 | 751819606 | GOLD# | 20260410 | SELL | 2026-04-29T11:33:53.542000+00:00 | 2026-04-29T11:37:44.589000+00:00 | 0.01 | 6.45 | V8_HF_FIX |
| 325 | 751831907 | GOLD# | 20260410 | SELL | 2026-04-29T11:37:45.211000+00:00 | 2026-04-29T11:39:56.790000+00:00 | 0.01 | -5.21 | V8_HF_FIX |
| 326 | 751878886 | GOLD# | 20260410 | BUY | 2026-04-29T12:20:07.668000+00:00 | 2026-04-29T12:20:32.112000+00:00 | 0.01 | -2.08 | V8_HF_FIX |
| 327 | 751901342 | GOLD# | 20260410 | SELL | 2026-04-29T12:39:46.473000+00:00 | 2026-04-29T12:50:12.196000+00:00 | 0.01 | 6.81 | V8_HF_FIX |
| 328 | 751915772 | GOLD# | 20260410 | SELL | 2026-04-29T12:50:13.390000+00:00 | 2026-04-29T13:03:40.242000+00:00 | 0.01 | -4.31 | V8_HF_FIX |
| 329 | 751976543 | GOLD# | 20260410 | BUY | 2026-04-29T13:30:02.948000+00:00 | 2026-04-29T13:34:18.936000+00:00 | 0.01 | -1.24 | V8_HF_FIX |
| 330 | 752034411 | GOLD# | 20260410 | SELL | 2026-04-29T14:30:26.754000+00:00 | 2026-04-29T14:33:50.221000+00:00 | 0.01 | -3.70 | V8_HF_FIX |
| 331 | 752042343 | GOLD# | 20260410 | BUY | 2026-04-29T14:38:18.303000+00:00 | 2026-04-29T14:38:51.859000+00:00 | 0.01 | -2.36 | V8_HF_FIX |
| 332 | 752049917 | GOLD# | 20260410 | SELL | 2026-04-29T14:47:12.424000+00:00 | 2026-04-29T15:02:18.150000+00:00 | 0.01 | -1.63 | V8_HF_FIX |
| 333 | 752095796 | GOLD# | 20260410 | SELL | 2026-04-29T15:30:04.008000+00:00 | 2026-04-29T15:32:24.545000+00:00 | 0.01 | 5.31 | V8_HF_FIX |
| 334 | 752133244 | GOLD# | 20260410 | SELL | 2026-04-29T15:51:54.917000+00:00 | 2026-04-29T15:55:32.842000+00:00 | 0.01 | 6.50 | V8_HF_FIX |
| 335 | 752144809 | GOLD# | 20260410 | SELL | 2026-04-29T15:55:33.436000+00:00 | 2026-04-29T16:00:53.099000+00:00 | 0.01 | -5.50 | V8_HF_FIX |
| 336 | 752187600 | GOLD# | 20260410 | SELL | 2026-04-29T16:20:03.107000+00:00 | 2026-04-29T16:30:20.862000+00:00 | 0.01 | 6.80 | V8_HF_FIX |
| 337 | 752214435 | GOLD# | 20260410 | SELL | 2026-04-29T16:30:22.086000+00:00 | 2026-04-29T16:39:49.048000+00:00 | 0.01 | 8.13 | V8_HF_FIX |
| 338 | 752244424 | GOLD# | 20260410 | SELL | 2026-04-29T16:39:50.079000+00:00 | 2026-04-29T16:43:37.159000+00:00 | 0.01 | 8.79 | V8_HF_FIX |
| 339 | 752259936 | GOLD# | 20260410 | SELL | 2026-04-29T16:43:37.766000+00:00 | 2026-04-29T16:55:30.038000+00:00 | 0.01 | -7.56 | V8_HF_FIX |
| 340 | 752425607 | GOLD# | 20260410 | BUY | 2026-04-29T18:06:37.823000+00:00 | 2026-04-29T18:07:04.282000+00:00 | 0.01 | -1.21 | V8_HF_FIX |
| 341 | 752458736 | GOLD# | 20260410 | BUY | 2026-04-29T18:36:01.185000+00:00 | 2026-04-29T18:40:05.906000+00:00 | 0.01 | 7.66 | V8_HF_FIX |
| 342 | 752468526 | GOLD# | 20260410 | BUY | 2026-04-29T18:40:06.764000+00:00 | 2026-04-29T18:52:35.294000+00:00 | 0.01 | -5.61 | V8_HF_FIX |
| 343 | 761031096 | GOLD# | 20260410 | BUY | 2026-05-07T16:22:58.765000+00:00 | 2026-05-07T16:31:06.976000+00:00 | 0.01 | 3.94 | V8_HF_FIX |
| 344 | 761047048 | GOLD# | 20260410 | BUY | 2026-05-07T16:32:56.533000+00:00 | 2026-05-07T16:35:01.622000+00:00 | 0.01 | 2.12 | V8_HF_FIX |
| 345 | 761108295 | GOLD# | 20260512 | BUY | 2026-05-07T17:00:07.381000+00:00 | 2026-05-07T17:03:31.764000+00:00 | 0.05 | -33.40 | V26.2_PRO |
| 346 | 761138079 | GOLD# | 20260513 | BUY | 2026-05-07T17:17:23.986000+00:00 | 2026-05-07T18:52:02.854000+00:00 | 0.01 | -19.30 | V31_2_MASTER |
| 347 | 761294684 | GOLD# | 20260513 | BUY | 2026-05-07T18:52:04.330000+00:00 | 2026-05-07T19:15:05.265000+00:00 | 0.01 | -18.95 | V31_2_MASTER |
| 348 | 761359229 | GOLD# | 20260513 | SELL | 2026-05-07T19:19:47.456000+00:00 | 2026-05-07T22:49:48.731000+00:00 | 0.01 | -3.36 | V31_2_MASTER |
| 349 | 761616545 | GOLD# | 20260513 | BUY | 2026-05-07T23:00:20.348000+00:00 | 2026-05-07T23:57:10.762000+00:00 | 0.01 | -19.25 | V31_2_MASTER |
| 350 | 761662309 | GOLD# | 20260513 | BUY | 2026-05-08T01:05:45.554000+00:00 | 2026-05-08T06:41:09.622000+00:00 | 0.01 | 36.23 | V31_2_MASTER |
| 351 | 761846485 | GOLD# | 20260513 | BUY | 2026-05-08T07:00:02.592000+00:00 | 2026-05-08T10:25:24.427000+00:00 | 0.01 | -19.21 | V31_2_MASTER |
| 352 | 762020709 | GOLD# | 20260513 | SELL | 2026-05-08T10:27:04.447000+00:00 | 2026-05-08T11:21:41.919000+00:00 | 0.01 | -18.77 | V31_2_MASTER |
| 353 | 762109000 | GOLD# | 20260513 | SELL | 2026-05-08T12:03:24.765000+00:00 | 2026-05-08T15:33:38.182000+00:00 | 0.01 | -0.71 | V31_2_MASTER |
| 354 | 762397754 | GOLD# | 20260513 | BUY | 2026-05-08T15:55:49.074000+00:00 | 2026-05-08T18:13:03.205000+00:00 | 0.01 | -19.28 | V31_2_MASTER |
| 355 | 762690107 | GOLD# | 20260513 | BUY | 2026-05-08T18:23:24.495000+00:00 | 2026-05-11T01:02:00.252000+00:00 | 0.01 | -9.11 | V31_2_MASTER |
| 356 | 763116278 | GOLD# | 20260510 | BUY | 2026-05-11T01:02:01.968000+00:00 | 2026-05-11T01:03:03.635000+00:00 | 0.1 | -137.90 | Gemini AI V3.6 |
| 357 | 763148722 | GOLD# | 20260510 | SELL | 2026-05-11T02:04:01.691000+00:00 | 2026-05-11T02:14:01.881000+00:00 | 0.1 | 37.80 | Gemini AI V3.6 |
| 358 | 763154547 | GOLD# | 20260510 | SELL | 2026-05-11T02:18:01.813000+00:00 | 2026-05-11T02:31:01.593000+00:00 | 0.1 | -34.00 | Gemini AI V3.6 |
| 359 | 763184190 | GOLD# | 20260510 | BUY | 2026-05-11T03:05:01.623000+00:00 | 2026-05-11T03:11:20.790000+00:00 | 0.1 | -65.30 | Gemini AI V3.6 |
| 360 | 763451930 | GOLD# | 20260510 | SELL | 2026-05-11T07:41:02.024000+00:00 | 2026-05-11T07:42:02.230000+00:00 | 0.1 | -8.60 | Gemini AI V3.6 |
| 361 | 763453227 | GOLD# | 20260510 | SELL | 2026-05-11T07:44:01.612000+00:00 | 2026-05-11T07:52:01.510000+00:00 | 0.01 | -2.06 | Gemini AI V3.6 |
| 362 | 763459075 | GOLD# | 20260510 | SELL | 2026-05-11T07:53:01.722000+00:00 | 2026-05-11T08:35:21.051000+00:00 | 0.01 | -6.17 | Gemini AI V3.6 |
| 363 | 763496856 | GOLD# | 20260510 | SELL | 2026-05-11T08:36:01.645000+00:00 | 2026-05-11T08:47:01.819000+00:00 | 0.01 | 16.62 | Gemini AI V3.6 |
| 364 | 763542823 | GOLD# | 20260510 | SELL | 2026-05-11T09:04:01.692000+00:00 | 2026-05-11T09:12:45.021000+00:00 | 0.01 | -9.21 | Gemini AI V3.6 |
| 365 | 763552686 | GOLD# | 20260510 | SELL | 2026-05-11T09:13:01.778000+00:00 | 2026-05-11T09:29:01.884000+00:00 | 0.01 | 1.20 | Gemini AI V3.6 |
| 366 | 763572082 | GOLD# | 20260510 | SELL | 2026-05-11T09:35:01.596000+00:00 | 2026-05-11T09:53:03.851000+00:00 | 0.01 | -9.52 | Gemini AI V3.6 |
| 367 | 763592858 | GOLD# | 20260510 | SELL | 2026-05-11T09:54:01.920000+00:00 | 2026-05-11T10:51:01.548000+00:00 | 0.01 | 12.04 | Gemini AI V3.6 |
| 368 | 763643567 | GOLD# | 20260510 | SELL | 2026-05-11T10:54:01.564000+00:00 | 2026-05-11T11:15:20.591000+00:00 | 0.01 | -4.76 | Gemini AI V3.6 |
| 369 | 763664370 | GOLD# | 20260510 | SELL | 2026-05-11T11:16:01.623000+00:00 | 2026-05-11T12:09:01.563000+00:00 | 0.01 | 5.00 | Gemini AI V3.6 |
| 370 | 763721394 | GOLD# | 20260510 | SELL | 2026-05-11T12:22:01.771000+00:00 | 2026-05-11T12:25:01.659000+00:00 | 0.01 | 5.22 | Gemini AI V3.6 |
| 371 | 763757170 | GOLD# | 20260510 | SELL | 2026-05-11T12:44:01.920000+00:00 | 2026-05-11T13:25:03.668000+00:00 | 0.01 | -4.12 | Gemini AI V3.6 |
| 372 | 763797281 | GOLD# | 20260510 | SELL | 2026-05-11T13:27:01.829000+00:00 | 2026-05-11T14:03:15.281000+00:00 | 0.01 | -4.97 | Gemini AI V3.6 |
| 373 | 763833352 | GOLD# | 20260510 | SELL | 2026-05-11T14:12:01.851000+00:00 | 2026-05-11T14:24:01.504000+00:00 | 0.01 | -1.21 | Gemini AI V3.6 |
| 374 | 763841274 | GOLD# | 20260510 | SELL | 2026-05-11T14:25:01.601000+00:00 | 2026-05-11T14:27:01.731000+00:00 | 0.01 | 0.63 | Gemini AI V3.6 |
| 375 | 763844159 | GOLD# | 20260510 | SELL | 2026-05-11T14:30:01.611000+00:00 | 2026-05-11T15:21:12.807000+00:00 | 0.01 | -5.86 | Gemini AI V3.6 |
| 376 | 763910181 | GOLD# | 20260510 | SELL | 2026-05-11T15:22:01.784000+00:00 | 2026-05-11T15:23:46.197000+00:00 | 0.01 | -10.62 | Gemini AI V3.6 |
| 377 | 763928071 | GOLD# | 20260510 | SELL | 2026-05-11T15:26:01.855000+00:00 | 2026-05-11T15:31:37.151000+00:00 | 0.01 | -8.29 | Gemini AI V3.6 |
| 378 | 763941334 | GOLD# | 20260510 | SELL | 2026-05-11T15:32:01.896000+00:00 | 2026-05-11T15:56:20.355000+00:00 | 0.01 | -0.23 | Gemini AI V3.6 |
| 379 | 763990556 | GOLD# | 20260510 | SELL | 2026-05-11T16:02:01.809000+00:00 | 2026-05-11T16:06:16.759000+00:00 | 0.01 | -9.80 | Gemini AI V3.6 |
| 380 | 764025755 | GOLD# | 20260510 | SELL | 2026-05-11T16:14:01.553000+00:00 | 2026-05-11T16:19:17.593000+00:00 | 0.01 | -10.55 | Gemini AI V3.6 |
| 381 | 764046051 | GOLD# | 20260510 | SELL | 2026-05-11T16:20:01.592000+00:00 | 2026-05-11T16:49:28.987000+00:00 | 0.01 | -8.95 | Gemini AI V3.6 |
| 382 | 764136484 | GOLD# | 20260510 | SELL | 2026-05-11T16:54:01.188000+00:00 | 2026-05-11T17:22:16.195000+00:00 | 0.01 | 7.50 | Gemini AI V4.1 |
| 383 | 764405790 | GOLD# | 20260510 | SELL | 2026-05-11T20:11:01.214000+00:00 | 2026-05-11T22:48:58.126000+00:00 | 0.01 | -12.35 | Gemini AI V4.1 |
| 384 | 764568070 | GOLD# | 20260510 | SELL | 2026-05-12T01:48:01.337000+00:00 | 2026-05-12T02:45:16.295000+00:00 | 0.01 | -3.16 | Gemini AI V4.1 |
| 385 | 764793247 | GOLD# | 20260511 | SELL | 2026-05-12T07:54:00.163000+00:00 | 2026-05-12T07:55:32.439000+00:00 | 0.05 | 25.70 | Sniper V5 |
| 386 | 764849917 | GOLD# | 20260511 | SELL | 2026-05-12T08:53:00.885000+00:00 | 2026-05-12T08:55:54.218000+00:00 | 0.05 | 1.30 | Sniper V5 |
| 387 | 764874389 | GOLD# | 20260511 | SELL | 2026-05-12T09:06:00.480000+00:00 | 2026-05-12T09:15:11.394000+00:00 | 0.05 | 1.55 | Sniper V5 |
| 388 | 764934543 | GOLD# | 20260511 | SELL | 2026-05-12T09:53:00.733000+00:00 | 2026-05-12T09:58:51.270000+00:00 | 0.05 | -6.65 | Sniper V5 |
| 389 | 764945706 | GOLD# | 20260511 | SELL | 2026-05-12T10:02:00.743000+00:00 | 2026-05-12T10:08:51.816000+00:00 | 0.05 | 14.85 | Sniper V5 |
| 390 | 764958989 | GOLD# | 20260511 | SELL | 2026-05-12T10:09:00.129000+00:00 | 2026-05-12T10:11:31.292000+00:00 | 0.05 | -18.95 | Sniper V5 |
| 391 | 764995604 | GOLD# | 20260511 | SELL | 2026-05-12T10:51:00.749000+00:00 | 2026-05-12T10:54:43.290000+00:00 | 0.05 | -11.20 | Sniper V5 |
| 392 | 765001883 | GOLD# | 20260511 | SELL | 2026-05-12T11:00:00.886000+00:00 | 2026-05-12T11:00:23.844000+00:00 | 0.05 | -12.45 | Sniper V5 |
| 393 | 765022809 | GOLD# | 20260511 | SELL | 2026-05-12T11:18:00.636000+00:00 | 2026-05-12T11:18:39.286000+00:00 | 0.05 | -10.50 | Sniper V5 |
| 394 | 765062072 | GOLD# | 20260511 | SELL | 2026-05-12T12:12:00.214000+00:00 | 2026-05-12T12:18:10.221000+00:00 | 0.05 | 2.10 | Sniper V5 |
| 395 | 765067332 | GOLD# | 20260511 | SELL | 2026-05-12T12:19:00.814000+00:00 | 2026-05-12T12:23:12.924000+00:00 | 0.05 | 0.00 | Sniper V5 |
| 396 | 765085770 | GOLD# | 20260511 | SELL | 2026-05-12T12:40:00.317000+00:00 | 2026-05-12T12:44:33.988000+00:00 | 0.05 | 35.80 | Sniper V5 |
| 397 | 765095540 | GOLD# | 20260511 | SELL | 2026-05-12T12:46:00.140000+00:00 | 2026-05-12T12:47:39.238000+00:00 | 0.05 | -14.60 | Sniper V5 |
| 398 | 765097746 | GOLD# | 20260511 | SELL | 2026-05-12T12:48:00.213000+00:00 | 2026-05-12T12:49:55.791000+00:00 | 0.05 | -14.75 | Sniper V5 |
| 399 | 765129375 | GOLD# | 20260511 | SELL | 2026-05-12T13:20:00.156000+00:00 | 2026-05-12T13:21:49.242000+00:00 | 0.05 | -10.35 | Sniper V5 |
| 400 | 765137747 | GOLD# | 20260511 | SELL | 2026-05-12T13:31:00.440000+00:00 | 2026-05-12T13:39:29.902000+00:00 | 0.05 | 29.30 | Sniper V5 |
| 401 | 765160452 | GOLD# | 20260511 | SELL | 2026-05-12T13:43:00.727000+00:00 | 2026-05-12T13:50:44.185000+00:00 | 0.05 | -15.05 | Sniper V5 |
| 402 | 765180885 | GOLD# | 20260511 | SELL | 2026-05-12T14:04:00.994000+00:00 | 2026-05-12T14:06:51.382000+00:00 | 0.05 | -2.35 | Sniper V5 |
| 403 | 765198321 | GOLD# | 20260511 | SELL | 2026-05-12T14:17:00.854000+00:00 | 2026-05-12T14:19:25.289000+00:00 | 0.05 | -17.40 | Sniper V5 |
| 404 | 765206132 | GOLD# | 20260511 | SELL | 2026-05-12T14:25:01.048000+00:00 | 2026-05-12T14:27:28.609000+00:00 | 0.05 | -12.45 | Sniper V5 |
| 405 | 765208330 | GOLD# | 20260511 | SELL | 2026-05-12T14:28:01.072000+00:00 | 2026-05-12T14:28:45.993000+00:00 | 0.05 | -12.10 | Sniper V5 |
| 406 | 765218527 | GOLD# | 20260511 | SELL | 2026-05-12T14:37:00.230000+00:00 | 2026-05-12T14:39:08.540000+00:00 | 0.05 | -11.95 | Sniper V5 |
| 407 | 765221926 | GOLD# | 20260511 | SELL | 2026-05-12T14:40:00.201000+00:00 | 2026-05-12T14:44:02.881000+00:00 | 0.05 | -6.55 | Sniper V5 |
| 408 | 765232007 | GOLD# | 20260511 | SELL | 2026-05-12T14:49:01.007000+00:00 | 2026-05-12T14:51:01.787000+00:00 | 0.05 | -11.05 | Sniper V5 |
| 409 | 765235978 | GOLD# | 20260511 | SELL | 2026-05-12T14:53:00.663000+00:00 | 2026-05-12T14:54:34.805000+00:00 | 0.05 | -9.00 | Sniper V5 |
| 410 | 765237515 | GOLD# | 20260511 | SELL | 2026-05-12T14:55:00.345000+00:00 | 2026-05-12T14:57:41.240000+00:00 | 0.05 | -9.20 | Sniper V5 |
| 411 | 765242652 | GOLD# | 20260511 | SELL | 2026-05-12T14:59:00.269000+00:00 | 2026-05-12T15:06:25.289000+00:00 | 0.05 | 28.45 | Sniper V5 |
| 412 | 765257397 | GOLD# | 20260511 | SELL | 2026-05-12T15:09:00.559000+00:00 | 2026-05-12T15:09:58.937000+00:00 | 0.05 | -10.75 | Sniper V5 |
| 413 | 765258596 | GOLD# | 20260511 | SELL | 2026-05-12T15:10:00.375000+00:00 | 2026-05-12T15:11:01.591000+00:00 | 0.05 | -13.60 | Sniper V5 |
| 414 | 765273461 | GOLD# | 20260511 | SELL | 2026-05-12T15:19:00.706000+00:00 | 2026-05-12T15:20:06.989000+00:00 | 0.05 | -15.75 | Sniper V5 |
| 415 | 765275593 | GOLD# | 20260511 | SELL | 2026-05-12T15:21:01.102000+00:00 | 2026-05-12T15:24:55.957000+00:00 | 0.04 | 29.48 | Sniper V5 |
| 416 | 765285271 | GOLD# | 20260511 | SELL | 2026-05-12T15:25:00.691000+00:00 | 2026-05-12T15:30:06.440000+00:00 | 0.05 | -18.10 | Sniper V5 |
| 417 | 765304155 | GOLD# | 20260511 | SELL | 2026-05-12T15:31:00.609000+00:00 | 2026-05-12T15:33:39.396000+00:00 | 0.05 | -12.40 | Sniper V5 |
| 418 | 765314314 | GOLD# | 20260511 | SELL | 2026-05-12T15:34:00.873000+00:00 | 2026-05-12T15:36:44.761000+00:00 | 0.04 | -3.80 | Sniper V5 |
| 419 | 765321282 | GOLD# | 20260511 | SELL | 2026-05-12T15:37:00.192000+00:00 | 2026-05-12T15:37:22.741000+00:00 | 0.04 | -17.92 | Sniper V5 |
| 420 | 765368870 | GOLD# | 20260511 | SELL | 2026-05-12T15:58:00.597000+00:00 | 2026-05-12T16:00:04.110000+00:00 | 0.04 | -8.08 | Sniper V5 |
| 421 | 765390281 | GOLD# | 20260511 | SELL | 2026-05-12T16:10:00.205000+00:00 | 2026-05-12T16:15:48.340000+00:00 | 0.04 | 45.32 | Sniper V5 |
| 422 | 765415049 | GOLD# | 20260511 | SELL | 2026-05-12T16:19:00.919000+00:00 | 2026-05-12T16:21:54.939000+00:00 | 0.04 | -16.88 | Sniper V5 |
| 423 | 765481981 | GOLD# | 20260511 | SELL | 2026-05-12T16:50:00.194000+00:00 | 2026-05-12T16:53:54.650000+00:00 | 0.03 | -4.86 | Sniper V5 |
| 424 | 765490162 | GOLD# | 20260511 | SELL | 2026-05-12T16:55:00.518000+00:00 | 2026-05-12T16:58:28.939000+00:00 | 0.04 | 44.72 | Sniper V5 |
| 425 | 768668840 | GOLD# | 20260514 | BUY | 2026-05-15T03:26:00.472000+00:00 | 2026-05-15T03:30:54.290000+00:00 | 0.02 | -18.66 | BarrierLive |
| 426 | 768675617 | GOLD# | 20260514 | BUY | 2026-05-15T03:31:00.537000+00:00 | 2026-05-15T03:40:40.489000+00:00 | 0.02 | -17.00 | BarrierLive |
| 427 | 768685713 | GOLD# | 20260514 | BUY | 2026-05-15T03:41:00.370000+00:00 | 2026-05-15T03:45:05.403000+00:00 | 0.03 | 13.47 | BarrierLive |
| 428 | 770490365 | GOLD# | 20260514 | BUY | 2026-05-18T01:35:00.130000+00:00 | 2026-05-18T01:37:52.890000+00:00 | 0.03 | 12.72 | BarrierLive |
| 429 | 770546263 | GOLD# | 20260514 | BUY | 2026-05-18T03:01:00.567000+00:00 | 2026-05-18T03:01:15.242000+00:00 | 0.03 | 10.80 | BarrierLive |
| 430 | 770553261 | GOLD# | 20260514 | BUY | 2026-05-18T03:06:00.418000+00:00 | 2026-05-18T03:24:26.349000+00:00 | 0.02 | -20.90 | BarrierLive |
| 431 | 770593117 | GOLD# | 20260514 | BUY | 2026-05-18T03:35:00.600000+00:00 | 2026-05-18T03:35:44.890000+00:00 | 0.02 | 12.68 | BarrierLive |
| 432 | 770595533 | GOLD# | 20260514 | BUY | 2026-05-18T03:37:00.272000+00:00 | 2026-05-18T03:37:39.539000+00:00 | 0.02 | -21.56 | BarrierLive |
| 433 | 770597405 | GOLD# | 20260514 | BUY | 2026-05-18T03:38:00.224000+00:00 | 2026-05-18T03:40:23.788000+00:00 | 0.02 | -22.60 | BarrierLive |
| 434 | 770602881 | GOLD# | 20260514 | BUY | 2026-05-18T03:42:00.501000+00:00 | 2026-05-18T03:49:06.790000+00:00 | 0.01 | 8.05 | BarrierLive |
| 435 | 770618325 | GOLD# | 20260514 | BUY | 2026-05-18T03:54:00.515000+00:00 | 2026-05-18T03:56:28.143000+00:00 | 0.02 | 10.16 | BarrierLive |
| 436 | 770621971 | GOLD# | 20260514 | BUY | 2026-05-18T03:57:00.395000+00:00 | 2026-05-18T03:59:00.939000+00:00 | 0.02 | 11.22 | BarrierLive |
| 437 | 771588914 | GOLD# | 20260514 | BUY | 2026-05-18T17:02:00.240000+00:00 | 2026-05-18T17:05:53.702000+00:00 | 0.04 | -34.00 | BarrierLive |
| 438 | 771602186 | GOLD# | 20260514 | BUY | 2026-05-18T17:07:00.334000+00:00 | 2026-05-18T17:10:21.941000+00:00 | 0.04 | 17.48 | BarrierLive |
| 439 | 771655691 | GOLD# | 20260514 | BUY | 2026-05-18T17:36:00.388000+00:00 | 2026-05-18T17:37:21.449000+00:00 | 0.04 | 18.00 | BarrierLive |
| 440 | 771659880 | GOLD# | 20260514 | BUY | 2026-05-18T17:38:00.242000+00:00 | 2026-05-18T17:40:24.946000+00:00 | 0.04 | -32.36 | BarrierLive |
| 441 | 771666849 | GOLD# | 20260514 | BUY | 2026-05-18T17:41:00.325000+00:00 | 2026-05-18T17:42:59.191000+00:00 | 0.03 | 15.09 | BarrierLive |
| 442 | 773761294 | GOLD# | 20260514 | BUY | 2026-05-20T01:17:00.472000+00:00 | 2026-05-20T01:24:09.239000+00:00 | 0.07 | 12.18 | BarrierLive |
| 443 | 773779880 | GOLD# | 20260514 | BUY | 2026-05-20T01:54:00.340000+00:00 | 2026-05-20T01:56:13.189000+00:00 | 0.06 | 12.18 | BarrierLive |
| 444 | 773809294 | GOLD# | 20260514 | BUY | 2026-05-20T03:09:00.365000+00:00 | 2026-05-20T03:10:29.341000+00:00 | 0.03 | 13.02 | BarrierLive |
| 445 | 773818051 | GOLD# | 20260514 | BUY | 2026-05-20T03:21:00.425000+00:00 | 2026-05-20T03:24:33.788000+00:00 | 0.03 | 15.57 | BarrierLive |
| 446 | 774788339 | GOLD# | 20260514 | BUY | 2026-05-20T17:20:00.400000+00:00 | 2026-05-20T17:21:35.138000+00:00 | 0.02 | 14.06 | BarrierLive |
| 447 | 774796944 | GOLD# | 20260514 | BUY | 2026-05-20T17:22:00.400000+00:00 | 2026-05-20T17:30:13.795000+00:00 | 0.02 | 16.12 | BarrierLive |
| 448 | 774829214 | GOLD# | 20260514 | BUY | 2026-05-20T17:31:00.589000+00:00 | 2026-05-20T17:54:24.337000+00:00 | 0.02 | 17.12 | BarrierLive |
| 449 | 779689280 | GOLD# | 20260514 | BUY | 2026-05-26T03:02:00.397000+00:00 | 2026-05-26T03:14:45.766000+00:00 | 0.05 | 13.10 | BarrierLive |
| 450 | 779704985 | GOLD# | 20260514 | BUY | 2026-05-26T03:19:00.520000+00:00 | 2026-05-26T03:19:09.890000+00:00 | 0.05 | 9.95 | BarrierLive |
| 451 | 780963400 | GOLD# | 20260514 | BUY | 2026-05-27T01:04:00.433000+00:00 | 2026-05-27T01:57:50.345000+00:00 | 0.02 | 12.98 | BarrierLive |
| 452 | 783871644 | GOLD# | 20260514 | BUY | 2026-05-29T01:15:00.458000+00:00 | 2026-05-29T01:29:29.548000+00:00 | 0.07 | 17.08 | BarrierLive |
| 453 | 787674811 | GOLD# | 20260514 | BUY | 2026-06-02T17:22:00.631000+00:00 | 2026-06-02T17:30:37.038000+00:00 | 0.06 | 24.42 | BarrierLive |
| 454 | 787678086 | GOLD# | 20260514 | BUY | 2026-06-02T17:23:00.593000+00:00 | 2026-06-02T17:25:25.661000+00:00 | 0.06 | 23.40 | BarrierLive |
| 455 | 787685241 | GOLD# | 20260514 | BUY | 2026-06-02T17:26:00.141000+00:00 | 2026-06-02T17:34:05.295000+00:00 | 0.06 | 24.48 | BarrierLive |
| 456 | 788047660 | GOLD# | 20260514 | BUY | 2026-06-03T01:46:00.347000+00:00 | 2026-06-03T01:47:39.088000+00:00 | 0.08 | 16.32 | BarrierLive |
| 457 | 788048039 | GOLD# | 20260514 | BUY | 2026-06-03T01:47:00.366000+00:00 | 2026-06-03T01:47:39.088000+00:00 | 0.08 | 19.44 | BarrierLive |
| 458 | 791185591 | GOLD# | 20260514 | BUY | 2026-06-05T01:51:00.548000+00:00 | 2026-06-05T01:54:16.380000+00:00 | 0.09 | -27.63 | BarrierLive |
| 459 | 791186457 | GOLD# | 20260514 | BUY | 2026-06-05T01:52:00.238000+00:00 | 2026-06-05T01:58:59.941000+00:00 | 0.09 | -27.09 | BarrierLive |
| 460 | 791190248 | GOLD# | 20260514 | BUY | 2026-06-05T01:57:00.233000+00:00 | 2026-06-05T02:02:10.689000+00:00 | 0.09 | -26.55 | BarrierLive |
| 461 | 791191724 | GOLD# | 20260514 | BUY | 2026-06-05T01:59:00.425000+00:00 | 2026-06-05T02:01:10.137000+00:00 | 0.09 | 17.28 | BarrierLive |
| 462 | 793708979 | GOLD# | 20260514 | BUY | 2026-06-08T04:13:00.345000+00:00 | 2026-06-08T04:15:08.339000+00:00 | 0.03 | -26.76 | BarrierLive |
| 463 | 793714931 | GOLD# | 20260514 | BUY | 2026-06-08T04:16:00.497000+00:00 | 2026-06-08T04:19:04.838000+00:00 | 0.04 | -35.68 | BarrierLive |
| 464 | 793717206 | GOLD# | 20260514 | BUY | 2026-06-08T04:18:00.588000+00:00 | 2026-06-08T04:21:17.490000+00:00 | 0.04 | -36.40 | BarrierLive |
| 465 | 793720783 | GOLD# | 20260514 | BUY | 2026-06-08T04:20:00.445000+00:00 | 2026-06-08T04:23:09.051000+00:00 | 0.04 | 24.92 | BarrierLive |
| 466 | 793727582 | GOLD# | 20260514 | BUY | 2026-06-08T04:24:00.200000+00:00 | 2026-06-08T04:28:12.839000+00:00 | 0.02 | -18.84 | BarrierLive |
| 467 | 793728637 | GOLD# | 20260514 | BUY | 2026-06-08T04:25:00.480000+00:00 | 2026-06-08T04:28:31.289000+00:00 | 0.02 | -19.58 | BarrierLive |
| 468 | 795223972 | GOLD# | 20260514 | BUY | 2026-06-08T23:02:00.544000+00:00 | 2026-06-08T23:04:49.737000+00:00 | 0.09 | 21.51 | BarrierLive |
| 469 | 797119990 | GOLD# | 20260514 | BUY | 2026-06-10T01:07:00.550000+00:00 | 2026-06-10T01:10:50.592000+00:00 | 0.05 | 16.00 | BarrierLive |
| 470 | 797123059 | GOLD# | 20260514 | BUY | 2026-06-10T01:11:00.131000+00:00 | 2026-06-10T01:37:59.826000+00:00 | 0.05 | -26.30 | BarrierLive |
| 471 | 797148572 | GOLD# | 20260514 | BUY | 2026-06-10T01:42:00.592000+00:00 | 2026-06-10T01:45:25.341000+00:00 | 0.05 | -21.35 | BarrierLive |
| 472 | 797149496 | GOLD# | 20260514 | BUY | 2026-06-10T01:43:00.533000+00:00 | 2026-06-10T01:45:36.093000+00:00 | 0.05 | -22.50 | BarrierLive |
| 473 | 797155147 | GOLD# | 20260514 | BUY | 2026-06-10T01:46:00.364000+00:00 | 2026-06-10T01:47:11.447000+00:00 | 0.04 | -22.40 | BarrierLive |
| 474 | 797163554 | GOLD# | 20260514 | BUY | 2026-06-10T01:50:00.377000+00:00 | 2026-06-10T01:52:14.238000+00:00 | 0.03 | -21.00 | BarrierLive |
| 475 | 797167540 | GOLD# | 20260514 | BUY | 2026-06-10T01:52:00.508000+00:00 | 2026-06-10T02:00:45.550000+00:00 | 0.03 | 15.06 | BarrierLive |
| 476 | 797172745 | GOLD# | 20260514 | BUY | 2026-06-10T01:56:00.603000+00:00 | 2026-06-10T02:02:50.890000+00:00 | 0.03 | 14.19 | BarrierLive |
| 477 | 797253286 | GOLD# | 20260514 | BUY | 2026-06-10T03:33:00.389000+00:00 | 2026-06-10T03:43:41.190000+00:00 | 0.03 | -24.96 | BarrierLive |
| 478 | 797265096 | GOLD# | 20260514 | BUY | 2026-06-10T03:41:00.338000+00:00 | 2026-06-10T03:56:42.640000+00:00 | 0.02 | 11.02 | BarrierLive |
| 479 | 902068312 | GOLD# | 20260514 | BUY | 2026-06-12T11:31:00.249000+00:00 | 2026-06-12T11:38:50.292000+00:00 | 0.03 | 18.66 | BarrierLive |
| 480 | 905053376 | GOLD# | 20260514 | BUY | 2026-06-15T17:13:00.600000+00:00 | 2026-06-15T17:16:37.145000+00:00 | 0.05 | 21.05 | BarrierLive |
| 481 | 905056559 | GOLD# | 20260514 | BUY | 2026-06-15T17:14:00.422000+00:00 | 2026-06-15T17:27:22.700000+00:00 | 0.05 | 22.85 | BarrierLive |
| 482 | 905515009 | GOLD# | 20260514 | BUY | 2026-06-15T23:14:00.380000+00:00 | 2026-06-15T23:17:06.703000+00:00 | 0.16 | -33.44 | BarrierLive |
| 483 | 905521052 | GOLD# | 20260514 | BUY | 2026-06-15T23:22:00.623000+00:00 | 2026-06-15T23:35:43.542000+00:00 | 0.08 | -23.52 | BarrierLive |
| 484 | 905528108 | GOLD# | 20260514 | BUY | 2026-06-15T23:36:00.309000+00:00 | 2026-06-15T23:52:53.743000+00:00 | 0.1 | -32.60 | BarrierLive |
| 485 | 905537065 | GOLD# | 20260514 | BUY | 2026-06-15T23:56:00.558000+00:00 | 2026-06-16T01:02:02.042000+00:00 | 0.13 | 19.89 | BarrierLive |
| 486 | 905551911 | GOLD# | 20260514 | BUY | 2026-06-16T01:28:00.119000+00:00 | 2026-06-16T01:34:13.995000+00:00 | 0.05 | 15.45 | BarrierLive |
| 487 | 906908145 | GOLD# | 20260514 | BUY | 2026-06-16T23:03:00.156000+00:00 | 2026-06-16T23:40:24.591000+00:00 | 0.07 | 14.00 | BarrierLive |
| 488 | 915796876 | GOLD# | 20260514 | BUY | 2026-06-23T23:06:00.448000+00:00 | 2026-06-23T23:15:22.691000+00:00 | 0.09 | -35.55 | BarrierLive |
| 489 | 915806098 | GOLD# | 20260514 | BUY | 2026-06-23T23:24:00.160000+00:00 | 2026-06-23T23:29:09.061000+00:00 | 0.12 | 24.84 | BarrierLive |
| 490 | 915824806 | GOLD# | 20260514 | BUY | 2026-06-24T01:21:00.588000+00:00 | 2026-06-24T01:26:30.798000+00:00 | 0.08 | 16.32 | BarrierLive |
| 491 | 915830406 | GOLD# | 20260514 | BUY | 2026-06-24T01:31:00.283000+00:00 | 2026-06-24T01:33:57.290000+00:00 | 0.04 | -20.64 | BarrierLive |
| 492 | 915832885 | GOLD# | 20260514 | BUY | 2026-06-24T01:34:00.519000+00:00 | 2026-06-24T01:46:06.863000+00:00 | 0.04 | 13.96 | BarrierLive |
| 493 | 919834914 | GOLD# | 20260514 | BUY | 2026-06-26T01:50:00.440000+00:00 | 2026-06-26T02:23:59.730000+00:00 | 0.04 | 15.72 | BarrierLive |
| 494 | 921337158 | GOLD# | 20260514 | BUY | 2026-06-26T23:10:00.601000+00:00 | 2026-06-26T23:22:30.979000+00:00 | 0.08 | 15.04 | BarrierLive |
| 495 | 923196180 | GOLD# | 20260514 | BUY | 2026-06-29T22:15:00.324000+00:00 | 2026-06-29T22:18:12.042000+00:00 | 0.11 | -31.90 | BarrierLive |
| 496 | 923272070 | GOLD# | 20260514 | BUY | 2026-06-30T01:45:00.338000+00:00 | 2026-06-30T01:45:40.079000+00:00 | 0.09 | 15.48 | BarrierLive |
| 497 | 923361828 | GOLD# | 20260514 | BUY | 2026-06-30T03:56:00.509000+00:00 | 2026-06-30T03:56:56.304000+00:00 | 0.05 | -27.70 | BarrierLive |
| 498 | 923368665 | GOLD# | 20260514 | BUY | 2026-06-30T03:58:00.437000+00:00 | 2026-06-30T03:59:01.545000+00:00 | 0.06 | 25.74 | BarrierLive |
| 499 | 923766442 | GOLD# | 20260514 | BUY | 2026-06-30T09:45:00.247000+00:00 | 2026-06-30T09:48:50.041000+00:00 | 0.03 | 22.11 | BarrierLive |
| 500 | 923773214 | GOLD# | 20260514 | BUY | 2026-06-30T09:49:00.409000+00:00 | 2026-06-30T11:05:39.544000+00:00 | 0.03 | 15.24 | BarrierLive |
| 501 | 924847155 | GOLD# | 20260514 | BUY | 2026-06-30T23:22:00.553000+00:00 | 2026-06-30T23:25:07.437000+00:00 | 0.16 | -33.60 | BarrierLive |
| 502 | 924849715 | GOLD# | 20260514 | BUY | 2026-06-30T23:26:00.440000+00:00 | 2026-06-30T23:31:20.689000+00:00 | 0.15 | -34.20 | BarrierLive |
| 503 | 924854190 | GOLD# | 20260514 | BUY | 2026-06-30T23:35:00.369000+00:00 | 2026-06-30T23:55:30.096000+00:00 | 0.14 | -29.68 | BarrierLive |
| 504 | 924861394 | GOLD# | 20260514 | BUY | 2026-06-30T23:57:00.478000+00:00 | 2026-07-01T01:02:00.303000+00:00 | 0.15 | 60.45 | BarrierLive |
| 505 | 924873611 | GOLD# | 20260514 | BUY | 2026-07-01T01:24:00.553000+00:00 | 2026-07-01T01:25:41.943000+00:00 | 0.07 | 15.12 | BarrierLive |
| 506 | 924884598 | GOLD# | 20260514 | BUY | 2026-07-01T01:55:00.295000+00:00 | 2026-07-01T02:05:31.742000+00:00 | 0.09 | 15.12 | BarrierLive |
| 507 | 933128196 | GOLD# | 20260514 | BUY | 2026-07-08T01:08:00.532000+00:00 | 2026-07-08T02:07:44.743000+00:00 | 0.04 | 16.40 | BarrierLive |
| 508 | 933673045 | GOLD# | 20260514 | BUY | 2026-07-08T11:21:00.505000+00:00 | 2026-07-08T11:32:41.193000+00:00 | 0.03 | -32.88 | BarrierLive |
| 509 | 933713559 | GOLD# | 20260514 | BUY | 2026-07-08T11:36:00.438000+00:00 | 2026-07-08T11:40:45.689000+00:00 | 0.02 | -24.66 | BarrierLive |
| 510 | 939921033 | GOLD# | 20260514 | BUY | 2026-07-14T03:08:00.618000+00:00 | 2026-07-14T03:09:31.539000+00:00 | 0.02 | 8.20 | BarrierLive |
| 511 | 939929975 | GOLD# | 20260514 | BUY | 2026-07-14T03:16:00.644000+00:00 | 2026-07-14T03:30:03.987000+00:00 | 0.02 | 10.24 | BarrierLive |
| 512 | 952825982 | GOLD# | 20260514 | BUY | 2026-07-24T03:11:00.429000+00:00 | 2026-07-24T03:14:31.794000+00:00 | 0.06 | -17.82 | BarrierLive |
| 513 | 952831381 | GOLD# | 20260514 | BUY | 2026-07-24T03:17:00.377000+00:00 | 2026-07-24T03:23:16.042000+00:00 | 0.05 | 10.15 | BarrierLive |
| 514 | 952836776 | GOLD# | 20260514 | BUY | 2026-07-24T03:27:00.603000+00:00 | 2026-07-24T03:36:36.792000+00:00 | 0.03 | 6.21 | BarrierLive |
| 515 | 952841133 | GOLD# | 20260514 | BUY | 2026-07-24T03:37:00.269000+00:00 | 2026-07-24T03:47:36.159000+00:00 | 0.06 | 10.32 | BarrierLive |
| 516 | 953712246 | GOLD# | 20260514 | BUY | 2026-07-24T17:11:00.473000+00:00 | 2026-07-24T17:25:40.892000+00:00 | 0.05 | 22.95 | BarrierLive |
| 517 | 1003529592 | GOLD# | 20260514 | BUY | 2026-08-31T04:11:00.477000+00:00 | 2026-08-31T04:17:07.444000+00:00 | 0.01 | 8.03 | BarrierLive |
| 518 | 1007577546 | GOLD# | 20260514 | BUY | 2026-09-02T04:06:00.617000+00:00 | 2026-09-02T04:10:28.695000+00:00 | 0.01 | 7.07 | BarrierLive |
| 519 | 1007588920 | GOLD# | 20260514 | BUY | 2026-09-02T04:13:00.609000+00:00 | 2026-09-02T04:34:06.841000+00:00 | 0.01 | -9.86 | BarrierLive |
| 520 | 1036827290 | GOLD# | 20260514 | BUY | 2026-09-24T19:22:00.319000+00:00 | 2026-09-24T19:42:19.494000+00:00 | 0.01 | 7.95 | BarrierLive |
| 521 | 1053408471 | GOLD# | 20260514 | BUY | 2026-10-12T04:11:00.332000+00:00 | 2026-10-12T04:22:07.690000+00:00 | 0.02 | 10.70 | BarrierLive |
| 522 | 1057921666 | GOLD# | 20260514 | BUY | 2026-10-15T17:01:00.541000+00:00 | 2026-10-15T17:06:48.192000+00:00 | 0.02 | -10.16 | BarrierLive |
| 523 | 1057934387 | GOLD# | 20260514 | BUY | 2026-10-15T17:10:00.525000+00:00 | 2026-10-15T17:11:30.590000+00:00 | 0.02 | -10.02 | BarrierLive |
| 524 | 1057939871 | GOLD# | 20260514 | BUY | 2026-10-15T17:12:00.519000+00:00 | 2026-10-15T17:20:16.289000+00:00 | 0.02 | 8.70 | BarrierLive |
| 525 | 1057956586 | GOLD# | 20260514 | BUY | 2026-10-15T17:22:00.485000+00:00 | 2026-10-15T17:24:46.245000+00:00 | 0.03 | 10.56 | BarrierLive |
| 526 | 1057991640 | GOLD# | 20260514 | BUY | 2026-10-15T17:43:00.544000+00:00 | 2026-10-15T17:43:57.990000+00:00 | 0.03 | -12.78 | BarrierLive |
| 527 | 1057997800 | GOLD# | 20260514 | BUY | 2026-10-15T17:45:00.508000+00:00 | 2026-10-15T17:52:08.191000+00:00 | 0.03 | 9.93 | BarrierLive |
| 528 | 1058010865 | GOLD# | 20260514 | BUY | 2026-10-15T17:54:00.300000+00:00 | 2026-10-15T18:02:08.743000+00:00 | 0.03 | -11.73 | BarrierLive |
| 529 | 1058022810 | GOLD# | 20260514 | BUY | 2026-10-15T18:03:00.314000+00:00 | 2026-10-15T18:06:06.048000+00:00 | 0.03 | -11.07 | BarrierLive |
| 530 | 1058036286 | GOLD# | 20260514 | BUY | 2026-10-15T18:09:00.375000+00:00 | 2026-10-15T18:15:18.595000+00:00 | 0.03 | 8.10 | BarrierLive |
| 531 | 1058048700 | GOLD# | 20260514 | BUY | 2026-10-15T18:17:00.454000+00:00 | 2026-10-15T18:23:05.539000+00:00 | 0.03 | 10.02 | BarrierLive |
| 532 | 1058060277 | GOLD# | 20260514 | BUY | 2026-10-15T18:27:00.282000+00:00 | 2026-10-15T18:36:43.241000+00:00 | 0.03 | -11.10 | BarrierLive |
| 533 | 1058259256 | GOLD# | 20260514 | BUY | 2026-10-15T22:52:00.522000+00:00 | 2026-10-15T23:06:00.092000+00:00 | 0.04 | -12.56 | BarrierLive |
| 534 | 1058353726 | GOLD# | 20260514 | BUY | 2026-10-16T03:47:00.448000+00:00 | 2026-10-16T03:53:34.890000+00:00 | 0.04 | 8.56 | BarrierLive |
| 535 | 1058360529 | GOLD# | 20260514 | BUY | 2026-10-16T04:03:00.337000+00:00 | 2026-10-16T04:05:29.231000+00:00 | 0.05 | 9.90 | BarrierLive |
| 536 | 1058363224 | GOLD# | 20260514 | BUY | 2026-10-16T04:10:00.527000+00:00 | 2026-10-16T04:12:14.241000+00:00 | 0.03 | 8.88 | BarrierLive |
| 537 | 1058366227 | GOLD# | 20260514 | BUY | 2026-10-16T04:14:00.233000+00:00 | 2026-10-16T04:20:26.942000+00:00 | 0.03 | -12.03 | BarrierLive |
| 538 | 1058369121 | GOLD# | 20260514 | BUY | 2026-10-16T04:21:00.330000+00:00 | 2026-10-16T04:27:14.990000+00:00 | 0.03 | -10.14 | BarrierLive |
| 539 | 1058375048 | GOLD# | 20260514 | BUY | 2026-10-16T04:29:00.615000+00:00 | 2026-10-16T04:31:05.191000+00:00 | 0.04 | -11.92 | BarrierLive |
| 540 | 1058380224 | GOLD# | 20260514 | BUY | 2026-10-16T04:36:00.324000+00:00 | 2026-10-16T04:48:18.491000+00:00 | 0.04 | 9.32 | BarrierLive |
| 541 | 1059065399 | GOLD# | 20260514 | BUY | 2026-10-16T17:04:59.981000+00:00 | 2026-10-16T17:10:20.343000+00:00 | 0.02 | 9.58 | BarrierLive |
| 542 | 1059736218 | GOLD# | 20260514 | BUY | 2026-10-19T04:13:00.478000+00:00 | 2026-10-19T04:22:06.643000+00:00 | 0.02 | -10.32 | BarrierLive |
| 543 | 1062324333 | GOLD# | 20260514 | BUY | 2026-10-21T04:10:00.359000+00:00 | 2026-10-21T04:13:04.540000+00:00 | 0.02 | 8.18 | BarrierLive |
| 544 | 1062330575 | GOLD# | 20260514 | BUY | 2026-10-21T04:17:00.211000+00:00 | 2026-10-21T04:25:26.391000+00:00 | 0.02 | 7.82 | BarrierLive |
| 545 | 1063099845 | GOLD# | 20260514 | BUY | 2026-10-21T18:34:00.264000+00:00 | 2026-10-21T18:41:21.022000+00:00 | 0.03 | -11.46 | BarrierLive |
| 546 | 1063108912 | GOLD# | 20260514 | BUY | 2026-10-21T18:42:00.485000+00:00 | 2026-10-21T18:43:04.989000+00:00 | 0.03 | -10.29 | BarrierLive |
| 547 | 1063153101 | GOLD# | 20260514 | BUY | 2026-10-21T19:41:00.574000+00:00 | 2026-10-21T19:44:26.197000+00:00 | 0.03 | 9.66 | BarrierLive |
| 548 | 1063158205 | GOLD# | 20260514 | BUY | 2026-10-21T19:46:00.438000+00:00 | 2026-10-21T20:02:04.095000+00:00 | 0.03 | -12.48 | BarrierLive |
| 549 | 1063265841 | GOLD# | 20260514 | BUY | 2026-10-21T22:05:00.455000+00:00 | 2026-10-21T22:07:12.193000+00:00 | 0.01 | 5.51 | BarrierLive |
| 550 | 1066414105 | GOLD# | 20260514 | BUY | 2026-10-26T03:17:00.443000+00:00 | 2026-10-26T03:25:26.692000+00:00 | 0.01 | -6.45 | BarrierLive |
| 551 | 1076327200 | GOLD# | 20260514 | BUY | 2026-11-05T02:38:00.553000+00:00 | 2026-11-05T02:43:11.238000+00:00 | 0.01 | 4.65 | BarrierLive |
| 552 | 1076354564 | GOLD# | 20260514 | BUY | 2026-11-05T03:10:00.516000+00:00 | 2026-11-05T03:12:24.639000+00:00 | 0.01 | 6.27 | BarrierLive |
| 553 | 1076359987 | GOLD# | 20260514 | BUY | 2026-11-05T03:13:00.354000+00:00 | 2026-11-05T03:14:29.741000+00:00 | 0.01 | 7.07 | BarrierLive |
| 554 | 1076365004 | GOLD# | 20260514 | BUY | 2026-11-05T03:15:00.409000+00:00 | 2026-11-05T03:17:08.041000+00:00 | 0.01 | -9.08 | BarrierLive |
| 555 | 1076370723 | GOLD# | 20260514 | BUY | 2026-11-05T03:18:00.683000+00:00 | 2026-11-05T03:21:36.739000+00:00 | 0.01 | 7.53 | BarrierLive |
| 556 | 1076376395 | GOLD# | 20260514 | BUY | 2026-11-05T03:22:00.579000+00:00 | 2026-11-05T03:26:19.343000+00:00 | 0.01 | -9.29 | BarrierLive |
| 557 | 1076383377 | GOLD# | 20260514 | BUY | 2026-11-05T03:27:00.693000+00:00 | 2026-11-05T03:34:21.740000+00:00 | 0.01 | 8.24 | BarrierLive |
| 558 | 1077194827 | GOLD# | 20260514 | BUY | 2026-11-05T17:05:00.685000+00:00 | 2026-11-05T17:07:23.192000+00:00 | 0.02 | 12.36 | BarrierLive |
| 559 | 1077214193 | GOLD# | 20260514 | BUY | 2026-11-05T17:15:00.570000+00:00 | 2026-11-05T17:17:42.490000+00:00 | 0.02 | 12.40 | BarrierLive |
| 560 | 1077222183 | GOLD# | 20260514 | BUY | 2026-11-05T17:20:00.811000+00:00 | 2026-11-05T17:29:02.589000+00:00 | 0.02 | -17.28 | BarrierLive |
| 561 | 1077241117 | GOLD# | 20260514 | BUY | 2026-11-05T17:30:00.429000+00:00 | 2026-11-05T17:50:18.590000+00:00 | 0.02 | 10.70 | BarrierLive |
| 562 | 1077287882 | GOLD# | 20260514 | BUY | 2026-11-05T17:55:00.779000+00:00 | 2026-11-05T17:56:20.494000+00:00 | 0.02 | 14.04 | BarrierLive |
| 563 | 1077300217 | GOLD# | 20260514 | BUY | 2026-11-05T17:59:00.651000+00:00 | 2026-11-05T18:00:20.089000+00:00 | 0.01 | 8.08 | BarrierLive |
| 564 | 1077318006 | GOLD# | 20260514 | BUY | 2026-11-05T18:08:00.659000+00:00 | 2026-11-05T18:10:09.739000+00:00 | 0.02 | 13.96 | BarrierLive |
| 565 | 1077734030 | GOLD# | 20260514 | BUY | 2026-11-06T03:33:00.748000+00:00 | 2026-11-06T03:34:40.289000+00:00 | 0.04 | 30.76 | BarrierLive |
| 566 | 1079144161 | GOLD# | 20260514 | BUY | 2026-11-09T03:09:00.332000+00:00 | 2026-11-09T03:10:54.291000+00:00 | 0.05 | 30.25 | BarrierLive |
| 567 | 1081286122 | GOLD# | 20260514 | BUY | 2026-11-10T17:59:00.812000+00:00 | 2026-11-10T18:13:05.690000+00:00 | 0.07 | -36.33 | BarrierLive |
| 568 | 1082241559 | GOLD# | 20260514 | BUY | 2026-11-11T17:01:00.422000+00:00 | 2026-11-11T17:07:34.047000+00:00 | 0.1 | 30.50 | BarrierLive |
| 569 | 1082248355 | GOLD# | 20260514 | BUY | 2026-11-11T17:08:01.039000+00:00 | 2026-11-11T17:16:53.563000+00:00 | 0.12 | -38.64 | BarrierLive |
| 570 | 1082258028 | GOLD# | 20260514 | BUY | 2026-11-11T17:17:00.809000+00:00 | 2026-11-11T17:23:17.444000+00:00 | 0.11 | -47.63 | BarrierLive |
| 571 | 1082272276 | GOLD# | 20260514 | BUY | 2026-11-11T17:24:00.747000+00:00 | 2026-11-11T17:29:07.689000+00:00 | 0.1 | -38.60 | BarrierLive |
| 572 | 1082282136 | GOLD# | 20260514 | BUY | 2026-11-11T17:30:00.565000+00:00 | 2026-11-11T17:31:38.144000+00:00 | 0.09 | -38.52 | BarrierLive |
| 573 | 1082291062 | GOLD# | 20260514 | BUY | 2026-11-11T17:33:00.753000+00:00 | 2026-11-11T17:35:42.746000+00:00 | 0.07 | 26.25 | BarrierLive |
| 574 | 1082298157 | GOLD# | 20260514 | BUY | 2026-11-11T17:38:00.889000+00:00 | 2026-11-11T17:41:59.490000+00:00 | 0.08 | -37.36 | BarrierLive |
| 575 | 1082306659 | GOLD# | 20260514 | BUY | 2026-11-11T17:43:00.611000+00:00 | 2026-11-11T18:16:52.692000+00:00 | 0.08 | 28.96 | BarrierLive |
| 576 | 1084002678 | GOLD# | 20260514 | BUY | 2026-11-13T03:23:00.612000+00:00 | 2026-11-13T03:45:17.290000+00:00 | 0.03 | -17.16 | BarrierLive |
| 577 | 1085504463 | GOLD# | 20260514 | BUY | 2026-11-16T01:12:00.653000+00:00 | 2026-11-16T01:16:29.698000+00:00 | 0.02 | -14.48 | BarrierLive |
| 578 | 1085575777 | GOLD# | 20260514 | BUY | 2026-11-16T03:07:00.623000+00:00 | 2026-11-16T04:00:29.189000+00:00 | 0.02 | -18.16 | BarrierLive |
| 579 | 1085820914 | GOLD# | 20260514 | BUY | 2026-11-16T08:01:00.695000+00:00 | 2026-11-16T08:03:35.254000+00:00 | 0.02 | 13.46 | BarrierLive |
| 580 | 1085826313 | GOLD# | 20260514 | BUY | 2026-11-16T08:04:00.431000+00:00 | 2026-11-16T08:04:35.190000+00:00 | 0.02 | 12.26 | BarrierLive |
| 581 | 1085829778 | GOLD# | 20260514 | BUY | 2026-11-16T08:05:00.387000+00:00 | 2026-11-16T08:16:39.188000+00:00 | 0.02 | 12.26 | BarrierLive |
| 582 | 1086851191 | GOLD# | 20260514 | BUY | 2026-11-17T03:13:00.468000+00:00 | 2026-11-17T03:15:39.540000+00:00 | 0.02 | -12.70 | BarrierLive |
| 583 | 1086878897 | GOLD# | 20260514 | BUY | 2026-11-17T03:45:00.431000+00:00 | 2026-11-17T03:53:52.340000+00:00 | 0.03 | -19.35 | BarrierLive |
| 584 | 1086885930 | GOLD# | 20260514 | BUY | 2026-11-17T03:54:00.749000+00:00 | 2026-11-17T04:13:06.740000+00:00 | 0.03 | 15.00 | BarrierLive |
| 585 | 1087716859 | GOLD# | 20260514 | BUY | 2026-11-17T17:43:00.843000+00:00 | 2026-11-17T17:47:17.289000+00:00 | 0.02 | -14.32 | BarrierLive |
| 586 | 1087731817 | GOLD# | 20260514 | BUY | 2026-11-17T17:48:00.472000+00:00 | 2026-11-17T18:04:01.240000+00:00 | 0.02 | -17.92 | BarrierLive |
| 587 | 1088066336 | GOLD# | 20260514 | BUY | 2026-11-18T03:10:00.657000+00:00 | 2026-11-18T03:27:15.690000+00:00 | 0.02 | -13.74 | BarrierLive |
| 588 | 1090271684 | GOLD# | 20260514 | BUY | 2026-11-19T17:01:00.714000+00:00 | 2026-11-19T17:01:59.438000+00:00 | 0.03 | -15.18 | BarrierLive |
| 589 | 1090273525 | GOLD# | 20260514 | BUY | 2026-11-19T17:02:00.348000+00:00 | 2026-11-19T17:14:44.344000+00:00 | 0.03 | -16.47 | BarrierLive |
| 590 | 1090346719 | GOLD# | 20260514 | BUY | 2026-11-19T17:34:00.675000+00:00 | 2026-11-19T17:39:05.741000+00:00 | 0.03 | -16.35 | BarrierLive |
| 591 | 1090377486 | GOLD# | 20260514 | BUY | 2026-11-19T17:49:00.921000+00:00 | 2026-11-19T17:52:53.989000+00:00 | 0.03 | -15.93 | BarrierLive |
| 592 | 1090849916 | GOLD# | 20260514 | BUY | 2026-11-20T02:54:00.690000+00:00 | 2026-11-20T02:58:45.890000+00:00 | 0.02 | 14.96 | BarrierLive |
| 593 | 1090868866 | GOLD# | 20260514 | BUY | 2026-11-20T03:08:00.369000+00:00 | 2026-11-20T03:14:57.989000+00:00 | 0.01 | -11.74 | BarrierLive |
| 594 | 1090878560 | GOLD# | 20260514 | BUY | 2026-11-20T03:16:00.585000+00:00 | 2026-11-20T03:22:28.689000+00:00 | 0.01 | -12.29 | BarrierLive |
| 595 | 1090904271 | GOLD# | 20260514 | BUY | 2026-11-20T03:36:00.528000+00:00 | 2026-11-20T03:41:08.341000+00:00 | 0.01 | -10.91 | BarrierLive |
| 596 | 1091975023 | GOLD# | 20260514 | BUY | 2026-11-20T17:40:00.863000+00:00 | 2026-11-20T17:41:23.890000+00:00 | 0.022 | -17.31 | BarrierLive |
| 597 | 1092740083 | GOLD# | 20260514 | BUY | 2026-11-23T01:03:00.816000+00:00 | 2026-11-23T01:07:41.390000+00:00 | 0.017 | -16.42 | BarrierLive |
| 598 | 1092745019 | GOLD# | 20260514 | BUY | 2026-11-23T01:08:00.633000+00:00 | 2026-11-23T01:14:49.340000+00:00 | 0.014 | 14.45 | BarrierLive |
| 599 | 1092751184 | GOLD# | 20260514 | BUY | 2026-11-23T01:15:00.706000+00:00 | 2026-11-23T01:21:07.340000+00:00 | 0.014 | 13.68 | BarrierLive |
| 600 | 1092825914 | GOLD# | 20260514 | BUY | 2026-11-23T03:06:00.772000+00:00 | 2026-11-23T03:08:49.491000+00:00 | 0.021 | 13.61 | BarrierLive |
| 601 | 1092844904 | GOLD# | 20260514 | BUY | 2026-11-23T03:16:00.857000+00:00 | 2026-11-23T03:17:52.441000+00:00 | 0.014 | 14.39 | BarrierLive |
| 602 | 1092848956 | GOLD# | 20260514 | BUY | 2026-11-23T03:18:00.507000+00:00 | 2026-11-23T03:20:49.145000+00:00 | 0.013 | -15.96 | BarrierLive |
| 603 | 1092852531 | GOLD# | 20260514 | BUY | 2026-11-23T03:21:00.846000+00:00 | 2026-11-23T03:36:19.077000+00:00 | 0.014 | -17.88 | BarrierLive |
| 604 | 1092867895 | GOLD# | 20260514 | BUY | 2026-11-23T03:38:00.411000+00:00 | 2026-11-23T03:42:50.142000+00:00 | 0.02 | 14.32 | BarrierLive |
| 605 | 1094236266 | GOLD# | 20260514 | BUY | 2026-11-24T03:08:00.921000+00:00 | 2026-11-24T03:20:33.491000+00:00 | 0.023 | 15.50 | BarrierLive |
| 606 | 1095583646 | GOLD# | 20260514 | BUY | 2026-11-25T03:01:00.486000+00:00 | 2026-11-25T03:01:18.443000+00:00 | 0.029 | 12.04 | BarrierLive |
| 607 | 1095592962 | GOLD# | 20260514 | BUY | 2026-11-25T03:09:00.554000+00:00 | 2026-11-25T03:35:22.240000+00:00 | 0.024 | 14.14 | BarrierLive |
| 608 | 1095628828 | GOLD# | 20260514 | BUY | 2026-11-25T03:41:00.686000+00:00 | 2026-11-25T04:06:53.642000+00:00 | 0.023 | 14.12 | BarrierLive |
| 609 | 1096655822 | GOLD# | 20260514 | BUY | 2026-11-25T17:17:00.866000+00:00 | 2026-11-25T17:26:34.290000+00:00 | 0.016 | 15.23 | BarrierLive |
| 610 | 1096685519 | GOLD# | 20260514 | BUY | 2026-11-25T17:27:00.339000+00:00 | 2026-11-25T17:36:16.041000+00:00 | 0.015 | 14.39 | BarrierLive |
| 611 | 1096721266 | GOLD# | 20260514 | BUY | 2026-11-25T17:43:00.388000+00:00 | 2026-11-25T18:06:08.040000+00:00 | 0.021 | 15.08 | BarrierLive |
| 612 | 1096904493 | GOLD# | 20260514 | BUY | 2026-11-25T19:23:00.570000+00:00 | 2026-11-25T19:42:41.440000+00:00 | 0.015 | 16.58 | BarrierLive |
| 613 | 1097011013 | GOLD# | 20260514 | BUY | 2026-11-25T20:24:00.742000+00:00 | 2026-11-25T20:29:05.392000+00:00 | 0.023 | 14.77 | BarrierLive |
| 614 | 1097185378 | GOLD# | 20260514 | BUY | 2026-11-25T22:33:00.645000+00:00 | 2026-11-25T22:51:41.140000+00:00 | 0.022 | 15.14 | BarrierLive |
| 615 | 1097383486 | GOLD# | 20260514 | BUY | 2026-11-26T04:46:00.581000+00:00 | 2026-11-26T04:50:50.190000+00:00 | 0.024 | -19.54 | BarrierLive |
| 616 | 1098300268 | GOLD# | 20260514 | BUY | 2026-11-27T04:17:00.812000+00:00 | 2026-11-27T04:30:28.640000+00:00 | 0.02 | 14.88 | BarrierLive |
| 617 | 1099690587 | GOLD# | 20260514 | BUY | 2026-11-30T01:35:00.390000+00:00 | 2026-11-30T01:41:58.540000+00:00 | 0.039 | -35.53 | BarrierLive |
| 618 | 1099746286 | GOLD# | 20260514 | BUY | 2026-11-30T03:01:00.542000+00:00 | 2026-11-30T03:01:47.091000+00:00 | 0.05 | 25.50 | BarrierLive |
| 619 | 1099748141 | GOLD# | 20260514 | BUY | 2026-11-30T03:02:00.576000+00:00 | 2026-11-30T03:05:54.689000+00:00 | 0.046 | -40.71 | BarrierLive |
| 620 | 1099752958 | GOLD# | 20260514 | BUY | 2026-11-30T03:06:00.431000+00:00 | 2026-11-30T03:10:20.440000+00:00 | 0.035 | -36.16 | BarrierLive |
| 621 | 1099763891 | GOLD# | 20260514 | BUY | 2026-11-30T03:13:00.862000+00:00 | 2026-11-30T03:16:46.840000+00:00 | 0.03 | 28.44 | BarrierLive |
| 622 | 1099769876 | GOLD# | 20260514 | BUY | 2026-11-30T03:20:00.797000+00:00 | 2026-11-30T03:35:53.792000+00:00 | 0.046 | -38.78 | BarrierLive |
| 623 | 1099785698 | GOLD# | 20260514 | BUY | 2026-11-30T03:36:00.785000+00:00 | 2026-11-30T03:39:39.689000+00:00 | 0.048 | -36.96 | BarrierLive |
| 624 | 1099791396 | GOLD# | 20260514 | BUY | 2026-11-30T03:40:00.516000+00:00 | 2026-11-30T04:01:10.100000+00:00 | 0.049 | -34.40 | BarrierLive |
| 625 | 1099812333 | GOLD# | 20260514 | BUY | 2026-11-30T04:03:00.717000+00:00 | 2026-11-30T04:03:58.788000+00:00 | 0.027 | 13.72 | BarrierLive |
| 626 | 1099820227 | GOLD# | 20260514 | BUY | 2026-11-30T04:12:00.631000+00:00 | 2026-11-30T04:14:56.391000+00:00 | 0.025 | 14.08 | BarrierLive |
| 627 | 2001004027 | GOLD# | 20260514 | BUY | 2026-12-01T03:10:00.348000+00:00 | 2026-12-01T03:11:54.188000+00:00 | 0.023 | 14.33 | BarrierLive |
| 628 | 2001007020 | GOLD# | 20260514 | BUY | 2026-12-01T03:12:00.329000+00:00 | 2026-12-01T03:15:08.390000+00:00 | 0.021 | -17.22 | BarrierLive |
| 629 | 2001010923 | GOLD# | 20260514 | BUY | 2026-12-01T03:16:00.688000+00:00 | 2026-12-01T03:21:24.740000+00:00 | 0.021 | -17.26 | BarrierLive |
| 630 | 2001016516 | GOLD# | 20260514 | BUY | 2026-12-01T03:22:00.838000+00:00 | 2026-12-01T03:27:39.890000+00:00 | 0.025 | -18.85 | BarrierLive |
| 631 | 2001030783 | GOLD# | 20260514 | BUY | 2026-12-01T03:33:00.655000+00:00 | 2026-12-01T03:34:57.238000+00:00 | 0.023 | 13.87 | BarrierLive |
| 632 | 2001033979 | GOLD# | 20260514 | BUY | 2026-12-01T03:36:00.785000+00:00 | 2026-12-01T03:49:36.540000+00:00 | 0.022 | -17.60 | BarrierLive |
| 633 | 2001891199 | GOLD# | 20260514 | BUY | 2026-12-01T17:05:00.628000+00:00 | 2026-12-01T17:08:18.590000+00:00 | 0.026 | -16.95 | BarrierLive |
| 634 | 2001922121 | GOLD# | 20260514 | BUY | 2026-12-01T17:16:00.663000+00:00 | 2026-12-01T17:16:58.089000+00:00 | 0.023 | -16.72 | BarrierLive |
| 635 | 2001929140 | GOLD# | 20260514 | BUY | 2026-12-01T17:18:00.741000+00:00 | 2026-12-01T17:22:43.739000+00:00 | 0.021 | -16.32 | BarrierLive |
| 636 | 2001941277 | GOLD# | 20260514 | BUY | 2026-12-01T17:23:00.788000+00:00 | 2026-12-01T17:25:20.890000+00:00 | 0.021 | 12.79 | BarrierLive |
| 637 | 2002354795 | GOLD# | 20260514 | BUY | 2026-12-02T03:13:00.650000+00:00 | 2026-12-02T03:26:18.241000+00:00 | 0.023 | 13.62 | BarrierLive |
| 638 | 2003212914 | GOLD# | 20260514 | BUY | 2026-12-02T17:29:00.694000+00:00 | 2026-12-02T17:33:51.239000+00:00 | 0.032 | 12.48 | BarrierLive |
| 639 | 2003547186 | GOLD# | 20260514 | BUY | 2026-12-03T03:58:00.408000+00:00 | 2026-12-03T04:14:29.597000+00:00 | 0.021 | 11.61 | BarrierLive |

**全部 639 筆淨損益合計：−3,489.33 USD。**
