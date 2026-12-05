from pathlib import Path
import json,hashlib,collections,datetime,re,math,subprocess
from urllib.parse import quote
ROOT=Path(r'D:\XM');OUT=Path(__file__).parent;DEST=OUT.parent/'XM_強化學習完整研究歷程與證據.md'
def read(n):return json.loads((OUT/n).read_text(encoding='utf-8'))
inv=read('inventory.json'); market=read('market_inventory.json');models=read('model_detail.json'); curves=read('curves.json');ext=read('extended_coverage.json');git=read('git_inventory.json');unreach=read('unreachable_detail.json');pyc=read('pyc310_analysis.json');shapes=read('policy_shapes.json');extra=read('extra_artifacts.json')
meta={m['path']:m for m in inv['files']}
def link(p,label=None):return f'[{label or p}]({quote("../"+p,safe="/:._-")})'
def ref(p,a=None,b=None):return link(p)+(f'，L{a}'+(f'–L{b}' if b else '') if a else '')
def find(p,pattern):
 lines=(ROOT/p).read_text(encoding='utf-8-sig').splitlines()
 return next(i for i,l in enumerate(lines,1) if pattern in l)
def loc(p,pattern):return ref(p,find(p,pattern))
def table(headers,rows):
 def cell(v):return str(v).replace('|','&#124;').replace('\n','<br>')
 return '\n'.join(['| '+' | '.join(map(cell,headers))+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(cell,r))+' |' for r in rows])+'\n'
tz=datetime.timezone(datetime.timedelta(hours=8));V1='數據/_archive_20260514/legacy_scripts/drl_trading_v1.py';V2='數據/drl_trading_v2.py';C='數據/drl_train_candidate.py';B='數據/drl_backtest.py';RET='數據/_archive_20260514/legacy_scripts/return_regressor_strategy.py'
unique={m['sha256']:m for m in models}; ordered=sorted(unique.values(),key=lambda m:(m['data']['start_time'],m['data']['num_timesteps']))
rid={m['sha256']:f'R{i:02}' for i,m in enumerate(ordered,1)}
starts=sorted({m['data']['start_time'] for m in ordered});tid={s:f'T{i:02}' for i,s in enumerate(starts,1)}
groups={s:[m for m in ordered if m['data']['start_time']==s] for s in starts}
totalsteps=sum(max(m['data']['num_timesteps']-m['data']['_num_timesteps_at_start'] for m in group) for group in groups.values())
scan=read('text_scan.json'); texts=[]
def add(s):texts.append(s.strip()+'\n')
add(f'''# XM 強化學習完整研究歷程與證據

調查日期：2026-12-03（Asia/Taipei）。調查根目錄：`D:\\XM`；唯一發現的研究 Git 儲存庫：`D:\\XM\\數據`。本文件作為公司內部技術分享的考據底稿，保留失敗、反覆修改及尚無答案的部分。

**最重要的新發現：本機封存資料顯示，PPO 的研究與訓練至少已在 2026-05-12 發生；5 月 18 日只是首次納入現存 Git 歷史。** 找到 13 個 PPO ZIP 副本，內容去重後為 9 組權重／檢查點，對應 8 組不同的 `start_time` 訓練工作階段，其中含一次續訓。可重建的新增環境步數合計為 **{totalsteps:,}**。這是保存物的可辨識數量，**不是一生總實驗次數**。

本次也找回 8 份 PPO 資金曲線圖片、4 種不同圖片內容。其中特定退化備份與續訓備份的曲線持平；同一組主模型權重則有不同結果圖片。這些材料留下平倉行為、續訓退化與反覆調整的線索；程式也顯示獎勵與實際盈虧並非同一目標，而模型、專家、退出條件的完整綁定紀錄不足。哪些問題當時確實發生、哪些是本次才看出的靜態風險，下文分別標示。

## 1. 證據規則、調查範圍與限制

### 1.1 三種判斷標籤

- **已確認事實**：目前可讀原始碼、模型 ZIP 的 JSON／文字、權重檔的靜態結構、圖片內容、CSV 實際逐列統計、Git 物件或明確寫出的歷史報告直接支持。
- **合理推論**：由相鄰時間、備份名稱、程式功能或參數變化重建的技術目的。不能當作本人當時說過的話，也不替本人編造感受。
- **缺少證據／待確認**：缺原始版本、訓練 stdout、逐筆結果、配對 manifest、硬體紀錄或主觀決策紀錄。未找到不等於從未發生。

本人提到「2025 年開始取得 Excel 行情資料、使用機器學習，反覆調適後才做強化學習」屬於**本人回憶**。可用檔案支持 2025 年末已留有行情 CSV 與分析程式；目前仍不能把 RL 起始日寫成 2025 年，也不能把現有兩份交易 Excel 當作當年的原始行情 Excel。

### 1.2 本次實際做了什麼

1. 遞迴列舉全部目錄與檔案的路徑、大小、建立與修改時間；未追隨目錄符號連結。清單時間取本機 +08:00。列舉到 **{len(inv['files']):,} 個檔案、{len(inv['directories']):,} 個目錄**；包含虛擬環境、Git 目錄與前次簡報產物的檔案中繼資料。
2. 第三方環境（`.venv`、`node_modules`、`.research_tools` 等）與所有 `presentation/` 產生物不當作獨立研究來源。對其餘可讀文字檔進行內容搜尋：首輪讀取 **{scan['files_read']:,} 份文字檔**；首輪 12 MB 限制之外的 **17 份大型 JSON、共 {sum(m['size'] for m in ext['large_json']):,} bytes**另以串流掃描 RL 關鍵詞。模型 JSON 再讀其結構，避免只憑檔名判定。
3. 開啟全部研究範圍內 ZIP 的目錄；對 SB3 模型讀 `data`、`system_info.txt`、ZIP 時間、內層 `policy.pth` 的 pickle opcode 和 tensor 形狀，**沒有反序列化權重、沒有呼叫 PPO.load、沒有執行 reducer**。324 份 NPZ 只讀陣列標頭／形狀，不載入 object array，也不把預測矩陣算成 RL 訓練。
4. 對行情格式 CSV 逐列統計，不只是讀檔名或 pandas 預覽；檔案 SHA-256 去重。另直接解析兩份 Excel 的 OOXML 工作表與文件屬性。
5. 檢查 **206 個分支／標籤可達 commit、4,218 個歷史物件路徑**，讀取 **474 個不同 Python／Notebook 歷史 blob**，再擴及 **{ext['git_extended_text_blobs_scanned']:,} 個文字程式／文件 blob**；檢查刪檔歷史、reflog 與 `git fsck --full --no-reflogs --unreachable`。另以 BOM 正確解碼補查 48 份 UTF-16 文字與 42 個 Git UTF-16 blob，並查全部 121 份研究 log（含 47 份空檔），未額外找到 PPO 訓練輸出或 GPU 型號。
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
''')
add(f'''## 2. 最早何時開始：把 2025 年的起點與 RL 的起點分開

### 階段 A｜2025 年末：行情整理與規則分析的可見起點

**當時想解決什麼問題**：把黃金行情變成可以計算、找訊號與測試的資料。更早的 Excel 取得與機器學習過程，目前依本人回憶保留。

**原本方法**：根目錄 `爬蟲.py` 明確指定 `GOLD_MICRO.csv`，用 pandas 讀資料，整理時間欄與價格欄，計算技術指標及訊號。程式名稱叫「爬蟲」，但這裡的實際輸入是本機 CSV，不是已證實存在的網路抓取服務。

**為什麼不夠／技術障礙**：目前 CSV 是 UTF-16、無標題列；現存程式預設 `pd.read_csv(filename)` 並嘗試命名欄位。這是可見的格式相容性風險，不能據此倒推當年一定報錯。規則指標與參數本身也尚未提供一個可以學習連續交易決策的環境。

**如何嘗試／結果**：留下 100,000 筆行情，實際首末時間為 `2025.09.17 12:00`–`2025.12.30 17:27`；檔案為 13,579,318 bytes，mtime `2025-12-30 23:27:37+08:00`。分析程式 mtime `2025-12-30 23:24:35+08:00`。這支持「2025 年末已有資料分析工作」，不能證明那時已訓練 RL。

**為何進下一階段**：後續資料顯示繼續做規則回測、參數掃描、監督式學習。從規則轉向 ML 的本人決策、第一次 Excel 與原始訓練腳本仍待補充。

證據：{ref('爬蟲.py',1,35)}；`GOLD_MICRO.csv` 無 header，資料列 1–100,000；本次逐列統計見附錄行情表與 `_rl_audit/market_inventory.json`。

### 階段 B｜2026 年 3–5 月上旬：規則、參數搜尋與監督式模型並行

**問題／原本方法**：根目錄 `回測.py` 是規則策略；`chatgpt.py` 是行情、參數組合與結果彙整工具。檔名含 ChatGPT 不代表它是 RL。`Trading_Records.xlsx` 與 `V8_Trading_Records.xlsx` 是交易紀錄工作簿，不是目前可確認的原始行情 Excel。

**實際留下的結果**：第一份 Excel 的 Sheet1 共 47 列（含標題，46 筆紀錄），第一筆 `2026-03-09 09:14:14`、最後一筆 `2026-03-25 21:03:21`，欄位為時間、商品、Action、Lots、Price、SL、TP、Comment、Profit。V8 工作簿共 16 列（含標題，15 筆），詳見第 12 節；文件屬性與本機修改時間是 2026 年 3–4 月，不能改寫成 2025 年行情來源。

5 月 7 日保存的四個 `.pkl`，以 pickle opcode 靜態檢查都出現 `sklearn.ensemble._forest.RandomForestClassifier` 與 `DecisionTreeClassifier`；不是 PPO、DQN，也不是因為檔名寫 hybrid 就成了 RL。原始訓練資料對應、切分、訓練起迄與準確率無完整配對，不能只憑模型檔補造結果。

5 月 11–12 日另有 XGBoost 舊模型 `gemini_v41_10y.json`、`model_dir_v45.json`、`model_sniper_v45.json`、`sniper_v5_dir.json`、`sniper_v5_win.json`，以及 `backtest_v4.py`。後者實際載入方向／sniper 模型機率並模擬交易。這些是轉入 RL 前後同時保留的監督式研究線。

**為什麼原方法不夠**：預測上漲、下跌或交易成功機率，不等於已決定等待、進場、持有與平倉。這一點可由後續環境明確增加持倉狀態及動作選擇看出，屬於技術上的合理推論；沒有找到本人當時寫下「因為 X 所以轉 RL」的原始文字。

**如何修改／結果／下一階段**：並非把 ML 丟掉；早期 RL 架構直接延用 XGBoost＋LightGBM 當專家，再加 PPO 指揮層。是否因為監督式回測某個具體數字不佳才轉向，仍缺證據。

證據：{ref('回測.py',1,70)}；{ref('chatgpt.py',1,60)}；{ref('數據/_archive_20260514/legacy_scripts/backtest_v4.py',1,24)}、L190–L260；四個 RF 檔案的大小、雜湊、類型與時間列於第 12 節；Excel 直接解析結果見 `_rl_audit/extra_artifacts.json`。

### 階段 C｜2026-05-12 22:23：第一份可見 RL 環境原型

**問題**：讓系統不只輸出方向，而能以持倉和資金狀態做決策。

**原本方法**：`drl_trading_v1.py` 的 `GoldTradingEnv`，Observation 為 `features + 3`，動作是四種：0 觀望／持有、1 開多、2 開空、3 全平；只有平倉時給 `reward = pnl`，餘額加 `pnl * 100`，假設一手。

**不夠與技術障礙**：獎勵稀疏，觀望沒有負獎勵；沒有點差／佣金、停損或最長持有；結束資料時沒有明確結清持倉。空單 observation 也沿用 `(close-entry)/entry`，不是隨持倉方向轉號的浮動報酬。這些是目前原型可見的設計限制，**不是已有訓練日誌證實的故障**。

**修改嘗試**：同一檔案定義 XGBoost／LightGBM 專家，最後提示要把專家預測餵進 Env，再開始 PPO GPU 訓練。

**最終結果**：檔案本身僅為架構展示；沒有實際 `PPO(...)` 建構、`model.learn(...)` 或資料裝載主流程。因此可以確認「已寫 RL 原型」，不能說「這個 v1 腳本已成功訓練」。mtime `2026-05-12 22:23:16+08:00` 是檔案系統時間。

**進下一階段**：當晚模型已變成 9 維 Observation 的專家整合 PPO，顯示另有完成整合的中間程式版本；該早期實際訓練原始碼沒有完整保存。

證據：{ref(V1,12,49)}（狀態／動作）；{ref(V1,51,81)}（reward／結束）；{ref(V1,87,104)}（專家與原型聲明）。此檔位於 `.gitignore` 的 `_archive_*/`，沒有被 5 月 18 日 Git 初始快照保存。

### 階段 D｜2026-05-12 23:23–23:32：最早已保存的 PPO 訓練 T01

**問題／原本方法**：把專家輸出與交易狀態接入 Actor-Critic PPO。R01 模型內部明確記錄 9 維 Box、4 動作、`num_timesteps=1,003,520`、`_n_updates=2450`。不是只有 import。

**與原型的差異**：R01 的 Observation 邊界為 `[0,1]`，而 v1 是無限邊界、維度取決於 features。不能將 R01 直接宣稱為 v1 原碼訓練出的模型；中間整合版本缺失。9 維的精確語義由稍後 v2 可推測為 6 個專家機率＋3 個帳戶狀態，但 R01 本身沒有保存每個欄位名稱，所以該對應是合理推論。

**障礙／結果**：沒有找到這一版的有效訓練 log、交易明細或配對曲線。模型 `system_info` 寫 GPU Enabled True，但 `policy.pth` 的 tensor storage 標記為 `cpu`；只可確定**保存時權重在 CPU**，不能說整段肯定用 CPU 訓練，也不能把 CUDA 可用寫成已用 GPU。

**後續嘗試**：翌日上午仍保留四動作，但 Observation Box 改成無限邊界，並換了 PyTorch／NumPy 版本與 CUDA storage。可確認版本有變，不能補造原始安裝錯誤或升級動機。

證據：R01 ZIP 的 `data` 欄位、`system_info.txt`、內層 `policy.pth` opcode；檔案完整路徑與 SHA 見第 4 節。`start_time` 轉換為 `2026-05-12 23:23:41.433+08:00`，ZIP 存檔 `23:32:08`。這是目前最早保存的訓練工作階段，不是人類研究最初萌芽時間。
''')
add(f'''## 3. 5 月 13 日密集迭代：失敗、續訓、獎勵與候選流程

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

證據：{ref(C,29,39)}（切分／閘門）；{ref(C,146,176)}（score／統計）；{ref(C,207,229)}（callback）；{ref(C,232,322)}（資料、訓練、比較與晉級）；5 月 13 日舊 `.pyc` 的對應函式與目前相同，只有 `format_stats` 後來改過，見第 7 節。
''')
add('## 4. 全部已發現 PPO 模型、訓練工作階段與投入\n\n以下 R 編號按保存的 start_time、step 排序；不是作者原本版本名。每個模型都以完整 SHA-256 識別。')
rows=[]
for m in ordered:
 d=m['data'];start=datetime.datetime.fromtimestamp(d['start_time']/1e9,tz);save=datetime.datetime(*m['ziptime'],tzinfo=tz);diff=(save-start).total_seconds();storage='cuda:0' if 'cuda:0' in m['policy_pickle_strings'] else 'cpu'
 rows.append([rid[m['sha256']],tid[d['start_time']],start.strftime('%m-%d %H:%M:%S'),save.strftime('%m-%d %H:%M:%S'),f"{d['num_timesteps']:,}",f"{d['_num_timesteps_at_start']:,}",f"{d['_n_updates']:,}",d['action_space']['n'],d['learning_rate'],d['ent_coef'],storage,f'{diff/60:.2f} 分'])
add(table(['模型','工作階段','開始 +08','ZIP 存檔重建 +08','累計環境步數','本次開始計數','_n_updates','動作','lr','entropy','保存 storage','保存時間差'],rows))
add('### 4.1 模型身分與所有副本路徑')
for m in ordered:
 copies=[x for x in models if x['sha256']==m['sha256']]
 add(f"#### {rid[m['sha256']]}｜{tid[m['data']['start_time']]}\n\n- ZIP SHA-256：`{m['sha256']}`\n- 內層 policy.pth SHA-256：`{m['policy_sha256']}`\n- 大小：{m['size']:,} bytes。\n- 所有發現位置：\n"+'\n'.join('  - '+link(x['path'])+f"；mtime `{x['mtime']}`" for x in copies))
add(f'''### 4.2 如何算訓練次數與步數

- **13 個檔案副本 ≠ 13 次訓練**。R06 有四個副本，R03 有兩個；按 ZIP 與 policy hash 都只剩 9 組。
- **9 組權重 ≠ 9 次獨立訓練**。R08／R09 共用同一 `start_time`，屬同次 T08 的最佳與最終模型。
- 可辨識 **8 個 learn 工作階段**：7 個從計數 0 開始的階段，另 1 個保留既有步數的續訓階段。這是 artifact 的工作階段計數；不能排除模型被另行載入後重設步數、失敗未存檔、被刪除的更多嘗試。
- T01–T07 每次新增 1,003,520 步，T08 最終新增 503,808 步，合計 **{totalsteps:,} 步**。R04 不能再額外加前一階段 1,003,520，R08 的 300,000 也不能再加進 T08。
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

證據：{ref(V2,333,354)}；{ref(B,150,157)}；每個模型 ZIP 的 `data`、`system_info.txt` 及內層權重 opcode。完整精簡 metadata 列在附錄，不需要重做訓練即可核對。
''')
add(f'''## 5. Observation、動作、Reward 的歷代變化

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

證據：{ref(V2,15,41)}、{ref(V2,209,331)}；{ref(C,262,275)}；第 4 節模型內部欄位。完整關鍵原碼附在文末，行號從原檔計算。
''')
add(f'''## 6. 資料流程、切分與回測：把「模型學到」與「驗證過」分開

### 6.1 實際輸入與輸出鏈

```text
D:\\XM\\數據 根目錄 GOLD#_*.csv（21 週期）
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

這條鏈是靜態程式追蹤；本次沒有呼叫它。v2 路徑是絕對 `D:\\XM\\數據`、只讀該層檔名；`數據集/` 的 GAUCNH、SILVER、XAUEUR、XPDUSD、XPTUSD **不會由這份 PPO loader 遞迴讀進去**。模型保存相對當時 working directory；不能光看今日目錄就保證原執行 cwd，主目錄與封存物相互吻合但缺 run manifest。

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

證據：{ref(V2,92,157)}、{ref(V2,356,405)}；{ref(B,147,285)}；{ref(C,65,176)}、{ref(C,236,247)}。
''')
add('## 7. 舊版 Python、已刪檔與不可達 Git：歷史還原結果')
add('### 7.1 5 月 13 日 `.pyc` 補回了什麼\n\n`.pyc` 是編譯過的程式，不是訓練 log。讀取 code object 也不代表曾執行過該函式。這次使用已有 Python 3.10 做靜態比較，結果如下：')
add(table(['封存 bytecode','header 來源 bytes','與目前來源的函式／常數／opcode 比對','可以支持的結論'],[
 [ref('數據/_archive_20260514/cache/__pycache__/drl_trading_v2.cpython-310.pyc'),'13,931','未發現差異','5/13 留存的 v2 邏輯與現存碼一致；不代表上午每個模型都用此版本'],
 [ref('數據/_archive_20260514/cache/__pycache__/drl_backtest.cpython-310.pyc'),'9,753','未發現差異','5/13 晚間回測邏輯可由現存碼核對'],
 [ref('數據/_archive_20260514/cache/__pycache__/drl_train_candidate.cpython-310.pyc'),'10,339；現存 10,986','只有 format_stats 的 consts／names／opcode 改變','資料切分、PPO 參數、score、callback、AUTO_PROMOTE 邏輯與現存碼一致；後來擴充統計顯示']]))
add('封存 `.pyc` 的本機產生時間為 2026-05-13 20:14:05 左右。header 包含來源 Unix mtime 與檔案大小；這不是首次寫碼日期。根目錄另有 5/17 的候選 `.pyc` 與 9/3 的 Python 3.11 cache，不能把 cache 時間當成又做一次 RL 訓練。靜態反組譯與比對結果分別保存在 `_rl_audit/*_20260513_disassembly.txt`、`pyc310_analysis.json`、`pyc_headers.json`。\n\n比對刻意不宣稱所有 byte-for-byte metadata 一致；主要核對函式樹的 opcode、names 與非 code 常數，並保留原始 line metadata 供追查。沒有執行任何研究 code object。')
add('### 7.2 可達 Git 與實際刪除的檔案\n\n三份根目錄 RL 程式與主 PPO 模型在現存 Git 中的歷史，只有初始快照 commit：\n\n`0e6423dc4436ce091f5ef33628b43e76c84d0591`，author／committer 均為 `2026-05-18T21:05:04+08:00`，訊息 `Initial meta-regime trading system snapshot`。\n\n這是已存多種研究線的共同快照，不是 RL 首次研究日。v1、舊模型、備份與圖在 `_archive_20260514`，被 `.gitignore` 第 27 行 `_archive_*/` 排除；因此只查 Git 或 README 必然漏掉它們。\n\n`git log --all --diff-filter=D` 的已提交刪除紀錄只有 `gold_s4_entry_edge_decomposition_v1_approval.json`（commit `f291768950cd93cc01e9da4aa3b67a022284ec9c`，2026-10-07 22:50:25+08:00）；不是被刪的 RL 版本。歷史中重複出現的 `training_runs/.../source/drl_trading_v2.py` 和候選程式，hash 與根目錄相同，是研究保存副本。不能用這些檔案數量推算 9／10 月又做了 PPO。\n\n歷史 Python 命中的其他檔案，是 `BANNED_MODULES` 裡禁止 stable_baselines3／gymnasium 的認證工具，不是額外 RL 實驗。完整 blob OID、路徑與行號見 `_rl_audit/git_python_rl.json`，原始內容抽出於 `_rl_audit/git_blobs/`。')
add('### 7.3 Reflog、不可達 commit 與 dangling 內容\n\n沒有 checkout、reset、stash pop 或把舊物件還原到研究目錄。只列讀不可達 tree 與 blob。五個不可達 commit 如下；日期全部晚於 5 月，沒有提前 RL 起點的證據。')
add(table(['Commit 與時間／訊息'],[[c] for c in unreach['commits']]))
add('229 個不可達 blob 的可知路徑、大小、內容命中／略過原因已列於 `_rl_audit/unreachable_detail.json`。12 MB 以下文字與 ZIP 檢查未找出額外 RL 版本；唯一函式庫命中仍是認證的禁止匯入清單。大物件主要為多商品歷史 CSV 和結果 JSON，未逐筆解讀所有不可達結果，不能把搜尋未命中說成證明所有遺失版本都不存在。Git garbage collection 已刪掉的物件、外接磁碟、其他電腦、GitHub 遠端已刪 branch、雲端對話與專案外路徑均不在可驗範圍。')
add(f'''## 8. 後續為什麼改方向：沒有證據支持「從此只做 RL」

### 階段 L｜2026-05-13 19:58–22:52：候選訓練後，當晚又做報酬回歸與 barrier 分類

**問題**：讓學習目標更貼近可解釋的交易結果與風險；這是從程式方法重建的技術方向，沒有找到本人正式宣布停止 PPO 的文字。

**原本方法**：PPO 同時要學專家訊號、時機、持倉與平倉，reward 混合多個 shaping。候選流程雖完善，當時留下的績效證據仍不完整。

**如何嘗試**：`return_regressor_strategy.py` 直接以 `CLOSE.shift(-240)-CLOSE` 為 FUTURE_RETURN，用 XGBRegressor 回歸；以預測值 threshold 決定方向，再掃 stop loss、take profit、max hold、cooldown、cross-entry。這不是強化學習：沒有 RL policy 更新，使用的 reward 字樣是回測損益。它沿用 v2 的特徵 loader、候選的 `format_stats` 與 grid-search 的 `summarize`，可以追到前一階段的程式依賴。

**實際結果**：原碼 mtime `2026-05-13 19:58:41+08:00`；封存 `gold_return_xgb.json` mtime `20:00:15+08:00`，3,919,225 bytes。可以確認保存了報酬回歸模型，但未找到可配對完整驗證數字，不能說優於 PPO。

**下一個嘗試**：同晚 `gold_barrier_xgb.json` mtime `22:52:02+08:00`，5,339,487 bytes；barrier 方法依未來區間是否達 TP、是否觸 SL 建分類目標。現存程式有較後來的 first-touch 與風險報酬擴充，因此不能把目前所有函式說成 5/13 第一版就有。舊 barrier 成品的存在與程式主輸入／輸出互相支持監督式路線持續演進。

**為什麼進下一階段**：將「是否有足夠勝出空間」與「怎麼管理部位」分拆，更便於用明確出場條件、樣本切分與成本分析。這是架構演進的合理推論，非已證明找到穩定優勢。

證據：{ref(RET,10,26)}、{ref(RET,144,187)}、{ref(RET,219,269)}；{ref('數據/barrier_classifier_strategy.py',11,60)}；模型本機時間與大小見模型清單。

### 階段 M｜2026-05-14–05-18：barrier 主模型＋meta overlay＋MT5 runner

**問題／原方法**：在 barrier 訊號外增加 meta quality／regime 的倉位調整，並接上實際執行原型。PPO 並沒有成為唯一執行核心。

**修改**：`VERSION_LOG.md` 的 5/18 紀錄明載以 `gold_barrier_final_xgb.json` 加 `gold_meta_regime_xgb.json`／overlay 做部位 sizing，`gemini.py` 載入它們。這是監督式分類器＋meta／風控規則的混合策略，不是 PPO＋MT5 的證據。

**結果與限制**：當時文件保留 baseline 與 overlay 回測數字，但它們不是 PPO 結果，也不是 live 驗證。這次不重跑、不拿其高報酬替 PPO 背書。5/18 Git 快照同時納入 RL 程式、監督式策略與 runner，顯示各條線交錯。

**為何進下一階段**：後續真正有 Git 演進與帳本流程的主軸，是模型選擇、forward、成本與版本追溯。沒有找到 PPO 在 MT5 Demo 下單的專屬 policy hash／magic／model lineage；根目錄兩份早期 Excel 的日期早於這批 PPO，也不能當 PPO 成交紀錄。

證據：{ref('數據/VERSION_LOG.md',3,20)}、L30–L79；初始 commit `0e6423d...`。`gemini.py` 的初始版本可用 `git show 0e6423d:gemini.py` 唯讀取出；現行檔後來已換模型，不能拿現在的常數取代 5 月初版。

### 階段 N｜2026-06–09：監督式 walk-forward、方向專家與驗證治理

**問題／不夠**：初始版本與好看的單段回測不足以支持可持續交易，需要拆清時間、成本、交易筆數、不同市場狀態及原始模型來源。

**嘗試**：6/6 commit `152b05a9e68dbd649ed4b8350d2e2813c5fc9341` 更新 Gemini 交易紀錄；8 月研究 recent、dedicated-long、regime experts、expected-R、event rank 等 XGBoost 路線。這些檔案即使寫 reward／expert，也不會因此變成 RL。

**具體結果**：`gold_long_recent_walk_forward.json` 保存產生時間 `2026-08-25T06:49:39.192110+00:00`，validation 57,752 rows、test 83,911 rows；validation 20 trades、test 15 trades；`promotion_pass=false`。報告寫 promotion FAIL，不能把它日後作為 operational baseline 改說成已通過研究晉級。這是後續監督式研究的結果，不計入 PPO 訓練次數。

**後續修改**：8/30 `8f15e4a36c496291090d25f64f7cf2f981c251d4` 保存相關研究；9/1 `d741caf461f344e998e8b82c824932dc6ff51c9d` 建立目前 dedicated-long 路線與研究歷史工具。9 月大量 `training_runs` 收錄的是新資訊、執行語義、樣本與來源認證，其中保存的 PPO source 副本 hash 未變，不證明又開啟 RL 新訓練。

**進下一階段的原因**：後來重點從「換演算法」移向成本、資料、有效樣本與驗證方法。這個方向在後期研究文件有明確文字支持，不應回填成 5 月每次改 PPO 的本人主觀原因。

證據：{ref('數據/gold_long_recent_walk_forward.json',1,16)}、其中 selected、promotion_pass 欄位；{ref('數據/gold_long_recent_walk_forward.md',1,13)}；對應 Git commit。若只看到同名 `training_runs/source/drl_trading_v2.py`，應回到當次 `training_script.py` 與 manifest 判斷真正執行內容。

### 階段 O｜2026-11：從換模型，轉向成本、機制、對照與研究記憶

**問題**：`STRATEGY_RESEARCH_2026_11.md` 明言，尚未找到各時期穩定賺錢的只用黃金價格短線策略；前段舊結論在文件開頭保留更正，不能混用不同日期的成本假設。

**方法與障礙**：研究含 M1 XGBoost、H1 C、規則組合、成本核對、波動和總經事件；另有 `lstm_h1_v1.py`。該 LSTM 使用 `BCEWithLogitsLoss` 訓練分類，沒有 policy gradient／RL env，因此是監督式 RNN 比較，不是「PPO 換成 LSTM 強化學習」。

**修改**：11/12 架構審計指出同資料反覆試驗、未拆 drift／timing、成本與時間尺度等盲點；後續研究記憶帳本管理假說、觀察、資料缺陷與人工執行邊界。這是有日期的文件事實。

**結果／限制**：後期審計某些用語例如「從來沒有預測報酬分布」與早期 return regressor 並不等同；本次找到的早期封存物顯示曾回歸單一 240-bar future price difference。應說後期審計針對當時主框架的盲點，不能把概括語句當作否定全部歷史旁線。這也是需要跨原碼、模型和文件考古的原因。

**下一階段**：現有證據較支持「研究框架和驗證問題還需解決」，而非「某個 RL 演算法已經證明取勝」。本報告不建議直接恢復訓練或替任何模型晉級。

證據：{ref('數據/STRATEGY_RESEARCH_2026_11.md',1,16)}；{ref('數據/RESEARCH_ARCHITECTURE_AUDIT_V1.md',9,30)}；{ref('數據/lstm_h1_v1.py',41,74)}；{ref('數據/RESEARCH_MEMORY.md',210,230)}。後期文件的交易數／成本屬其特定資料宇宙，不冒充 PPO 實驗數據。
''')
add('## 9. 全部 RL 演算法調查：有使用、有提及與無證據必須分開')
add(table(['項目','調查結果','判讀'],[
 ['PPO','原型、主訓練、候選、9 組模型權重均有直接證據','目前唯一確認實際保存訓練成品的 RL 演算法'],
 ['Actor-Critic','ZIP policy_class=stable_baselines3.common.policies.ActorCriticPolicy，actor／critic tensor 可驗','PPO 使用的政策架構，不另計成另一個獨立演算法實驗'],
 ['A2C','SB3 policy_class 內附共用 docstring 提到 A2C','只是函式庫描述，沒有 A2C 訓練程式／模型；不能當研究過'],
 ['DQN／Double DQN／QRDQN／DDPG／TD3／SAC／TRPO／A3C／REINFORCE／ARS／TQC','現存研究內容、延伸 Git 文字及保存模型未找到可確認的使用證據','缺證據，不宣稱從未在其他地方研究；不拿安裝函式庫的程式當本人實驗'],
 ['RecurrentPPO／MaskablePPO／RLlib／FinRL／ElegantRL／Q-learning','未找到專案實作／訓練成品證據','搜尋 token 清單與範圍保留於調查腳本；自訂別名或專案外資料仍可能遺漏'],
 ['XGBoost／LightGBM 專家＋PPO','v2 及成品支持','混合架構的兩個專家本身是監督式學習'],
 ['RandomForest／XGBRegressor／barrier／meta overlay／H1 LSTM','有監督式程式或模型證據','不是額外 RL；reward、hybrid、expert、LSTM 等字眼本身不足以判定 RL']]))
add('搜尋納入忽略資料夾的遞迴檔案清單、舊 archive、474 個 Git Python blob 與 1131 個延伸文字 blob。前次簡報／portable bundle 整份轉載很多 RL 字眼，因此明確排除其衍生內容作為獨立證據。安裝套件包含其他 RL 類別、模型 docstring 提及其他算法，都不會被算進實驗史。')
add('## 10. 失敗與障礙證據帳本\n\n這一節是公司技術分享最應保留的部分。每個「有風險」不自動升格為「確實發生」；每個「有備份名」也不自動升格為「根因已確定」。')
add(table(['問題','實際證據','當時的嘗試／後續痕跡','最後能下的結論','仍缺什麼'],[
 ['平倉失敗','backup_failed_close 名稱；R02 四動作；R03 三動作','4→3，晚期 0 同時負責 wait／close','曾將一個版本標為 failed_close；具體失敗形式未確認','當時 stdout、action counts、四動作 env 中間原碼'],
 ['續訓後退化','R04 從 1,003,520→2,007,040；regressed 資料夾 C03 持平','保留舊版，接續 balanced-target／supervised reward 試驗','保存結果顯示退化痕跡；多跑步數未有改善證明','續訓前後同專家／同退出規則的完整評估'],
 ['不交易／長期 idle','三份相同 C03 持平圖；候選註解 no-trade 與不足 3 筆懲罰','idle、missed signal、entry bonus、validation 3000 懲罰','有直接處理低交易的設計，圖支持資金不變；尚不能證明全部零交易','逐筆交易、action distribution、未平倉狀態'],
 ['特定 SL 重訓退化','regressed_sl02train 的 R07 不同權重，C03 仍持平','後來 pre_candidate 備份保存回 R06','保留／回用舊模型的推論合理；SL 與退化因果未驗證','重訓當次 env 與 ablation'],
 ['過度交易','未找到 PPO 成交數／動作數實測記錄','開倉成本、持倉扣分等碼存在','不能說確曾過度交易；等待懲罰可能增加周轉只是風險','總交易數、持有分布、成本占比'],
 ['reward 失衡／hacking','原碼混合事後 target、專家加分、價格變化、縮放 PnL','稀疏 reward 變成多項 shaping','可確認目標混合，不足以判定已發生 reward hacking','每項 reward 分解、動作與實際淨 PnL 對照'],
 ['過擬合／選模偏誤','同一末段 test 周邊有多次備份；最佳 checkpoint 早於最終','建立獨立 validation、best model、禁止自動晉級','測試反覆使用風險；不能量化／確認過擬合程度','預先鎖定 untouched test、全 checkpoint 分數、不同種子結果'],
 ['訓練不收斂','無 TensorBoard，無 loss／KL 逐步輸出可驗','調小 lr、加大 entropy 的候選','不能宣稱數值不收斂，也不能由成功存檔宣稱收斂','loss、entropy、KL、梯度／NaN log'],
 ['漂亮曲線掩蓋風險','C04 大幅下滑後跳升；C01／C04 對應同一 PPO hash','嘗試不同退出條件與保留 best_sl02','單圖、最終收益無法歸因或證明穩定；balance 漏浮盈虧','mark-to-market equity、逐筆與當次策略配置'],
 ['模型與專家配對漂移','R03 的複本搭配不同 mtime／hash 專家；v2 續訓前重訓專家','候選開始用同一 RUN_ID 命名專家與 PPO','資料夾存在不保證匹配；觀察分布漂移是靜態風險','每次 run 的三模型 hash manifest'],
 ['GPU／依賴障礙','模型環境 Torch／NumPy 變動，CPU→CUDA 保存；程式 fallback','CUDA 實測後 fallback CPU','能證環境與保存裝置變動；沒有 OOM／驅動錯誤的實測證據','歷史 nvidia-smi、stderr、GPU 型號與資源計時'],
 ['資料／標籤／模擬落差','TARGET 尾端與切分、終端結算、浮盈虧、固定 spread 的原碼','shift 與 expert 90-bar purge；另立 simulate_policy','有部分因果防護，仍有明確待驗風險','當次清理後資料 manifest、邊界樣本與執行語義認證']]))
add('### 10.1 四種原始資金曲線的直接觀察\n\n以下約數來自目視座標，**不是重新跑回測、不是精確數據擷取**。曲線 x 軸寫 Time (Minutes)，實作使用 row index，跨週末／停市不等於等間距日曆分鐘。')
descriptions={1:'大多數區間接近或略低於 10,000，約 53 萬步附近下滑後，跳至約 18,500 並持平。只能確認圖形形狀與大致水準；不能據此填精確 ROI。',2:'先近乎持平，約 24 萬／55 萬附近明顯下跌，後恢復；末段約 13,000。專家與 PPO 配對不完整。',3:'藍色資金線與紅色 10,000 baseline 全程重合。三份內容相同但 mtime 不同；不等於三次獨立零交易實驗已被完全證實。',4:'長段接近 10,000，後段逐步下跌至約 3,000 多，再跳至約 20,000。圖上大幅虧損不應在簡報中略去。'}
for cid in sorted({c['curve_id'] for c in curves}):
 copies=[c for c in curves if c['curve_id']==cid]; first=min(copies,key=lambda c:c['mtime'])
 add(f"#### C{cid:02}｜{len(copies)} 份相同圖片\n\n{descriptions[cid]}\n\nSHA-256：`{first['sha256']}`；大小 {first['size']:,} bytes。\n\n"+'\n'.join('- '+ref(c['path'])+f"；mtime `{c['mtime']}`" for c in copies)+f"\n\n![C{cid:02} 原始曲線]({quote('../'+first['path'],safe='/:._-')})")
add('### 10.2 對前次簡報考據的更正\n\n前次簡報參考資料曾寫「搜尋範圍內沒有找到可配對的 PPO 圖檔／結果」。本次深入 `.gitignore` 排除的 `_archive_20260514/backups` 與 `outputs`，已找到上述 8 張圖、4 種內容，應以本次調查取代舊說法。\n\n新發現仍沒有補回完整逐筆／stdout／每次參數的配對，所以更正為「有原始曲線圖片，但完整、可唯一歸因的績效證據仍不足」。不能從沒有找到變成反向宣稱 PPO 已驗證成功。')
add('## 11. 行情資料實際統計與來源\n\n逐檔計數不含 header、略過完全空白列；列數是檔案內紀錄數，不代表已驗證每列價格有效、時間連續或沒有重複 timestamp。日期依實際欄位首／末值，不用檔名猜。全部選中檔案的時間字串未出現逆序；此項只查字串順序，沒有驗證交易時段、假日與缺 bar。\n\n155 份符合行情格式／名稱的 CSV 中，**3 份是 synthetic_chain 自測樣本，不能算真實行情**。其餘 152 份候選真實行情去掉 21 份內容完全相同的保存副本，為 131 個不同檔案內容；多商品、多週期與重疊區間仍不能視為統計獨立樣本。')
primary=[m for m in market if m['RL_root_input']]
order=['M1','M2','M3','M4','M5','M6','M10','M12','M15','M20','M30','H1','H2','H3','H4','H6','H8','H12','Daily','Weekly','Monthly']
primary.sort(key=lambda m:order.index(Path(m['path']).name.split('_')[1]))
add('### 11.1 PPO loader 會讀的 GOLD# 21 週期\n\n來源判斷：檔案的 `<DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> <VOL> <SPREAD>` 格式與 GOLD# 商品命名符合 MT5 匯出；`爬蟲.py` 原始註解亦提 MT5 匯出。**沒有每份匯出時 terminal／broker／timezone 的獨立 manifest**，因此保留「MT5 匯出格式；精確來源／時區待確認」，不因名稱 XM 就補造 server 身分。日／週／月資料沒有 TIME 欄是正常格式差異。')
add(table(['週期','實際資料筆數','實際第一列時間','實際最後列時間','bytes','MiB','完整路徑'],[[Path(m['path']).name.split('_')[1],f"{m['data_rows']:,}",m['first'],m['last'],f"{m['size']:,}",f"{m['size']/1048576:.3f}",link(m['path'])] for m in primary]))
add('根目錄這 21 份 CSV 的修改時間集中在 2026-05-12 22:03–22:05+08:00；行情起點 2014 並不代表程式自 2014 研究。`historical_training_data/s4_exact/<hash>/` 的 21 份 GOLD# 副本與這批檔案 SHA 完全一致，表示保存副本，不是又取得 21 組新行情，也不證明它們在 9 月被 PPO 重新訓練。\n\n後期研究帳本 D-016／D-017 另指出 2014–2017／2018 H1 型態、2018-10 前 spread 欄等資料品質問題。這些是後來發現的品質背景；不能用「有 420 萬筆 M1」消除品質疑慮，也不能說 5 月本人已知道這些後期結論。')
add('### 11.2 其他行情、跨商品與保存副本完整表\n\n以下是實際發現的全部其他檔案。`數據集/` 有 GAUCNH、SILVER、XAUEUR、XPDUSD、XPTUSD 各 21 週期；它們不在目前 v2 PPO 根目錄 loader 的輸入集合。`untouched_forward` 四份為後來收集資料，來源欄位較完整，不能倒推為 5 月 RL 輸入。synthetic 樣本另標識，不算市場紀錄。')
others=[m for m in market if not m['RL_root_input']]
add(table(['檔案','實際筆數','起','迄','bytes','分類／來源限制'],[[link(m['path']),f"{m['data_rows']:,}",m['first'],m['last'],f"{m['size']:,}",('合成自測；不是實際行情' if 'synthetic_chain' in m['path'] else ('內容相同副本：'+m['duplicate_of'] if m.get('duplicate_of') else ('後期 forward 收集；非 5 月 PPO 輸入' if 'untouched_forward' in m['path'] else ('2025 早期 MT5 匯出註解；UTF-16 無標題' if m['path']=='GOLD_MICRO.csv' else 'MT5 匯出格式；broker／時區待確認；非目前 PPO loader 輸入'))))] for m in others]))
add('### 11.3 數據欄位與統計邊界\n\n- M1 等 intraday：DATE／TIME、OHLC、tick volume、real volume、spread；tick volume 是報價更新量，不直接視為交易所成交量。GOLD_MICRO 無標題，不憑習慣替每欄確定名稱。\n- 日／週／月：DATE＋OHLC／volume／spread；實際取樣數與大週期 bar 不可混算成獨立 tick。\n- forward 表有 bar_open_utc、raw_broker_epoch_seconds、source_symbol、timestamp_basis，與早期裸匯出不同；本次未把它們送回模型。\n- CSV 只統計真實儲存的 rows、首末、大小、encoding、SHA、時間逆序；沒有做全欄位品質認證、連續性認證或外部來源重抓。\n- 所有 SHA-256 與原始 header 留在 `_rl_audit/market_inventory.json`；本文件列出的數字皆由該逐列結果產生。空白／壞時間列檢查與 date 合併邏輯在 `count_market.py` 可讀取。')
add('## 12. 監督式專家、非 RL 模型與 Excel 的原始身分\n\n專家模型是 PPO 的上游，必須一起留證。找到 26 個 XGB／LGB 專家檔案副本，hash 去重為 12 個內容：3 種 XGBoost、9 種 LightGBM。相同 XGB 大小不代表相同模型；本表依完整 hash 判斷。各模型的 feature schema 為 31 維、3 類別；程式各設 500 estimators。')
experts=ext['experts'];ehashes=sorted({e['sha256'] for e in experts});eid={h:f'E{i:02}' for i,h in enumerate(ehashes,1)}
add(table(['專家 ID','檔案／副本','SHA-256','bytes','mtime'],[[eid[e['sha256']],link(e['path']),e['sha256'],f"{e['size']:,}",e['mtime']] for e in experts]))
add('### 12.1 專家改動與配對風險\n\n早期 XGB 的 3-class base_score 是明顯不均衡的 logit；後期另一組接近零。結合 class-balanced sample_weight，可合理推論類別平衡是設計變化之一；base_score 不能還原每個類別的完整原始筆數。\n\n`backup_pre_balanced_target` 裡 PPO 是 10:25 的 R03，專家是 11:10；`backup_continue` 的同一 PPO 則搭配 09:57 專家。LGB hash 不同，且 v2 的 main 在判斷是否續訓之前就會重新 train experts。繼續載入同一 PPO 並不保證上游機率分布相同，這是重要的續訓／配對風險，但沒有受控比較可斷言它就是退化根因。\n\n候選 18:53／18:56 專家檔雖都有，只有後者找到 PPO；缺前者 PPO 不直接等於前者訓練失敗。候選與主模型比較也應使用各自配對專家，程式有設計 `SavedExperts`，屬於改進痕跡。')
add('### 12.2 早期 Random Forest 與其他保存模型')
add(table(['檔案','已確認類型','bytes','mtime','SHA-256'],[[link(m['path']),'RandomForestClassifier（靜態 opcode）',f"{m['size']:,}",m['mtime'],m['sha256']] for m in ext['root_pickles']]))
old=[m for m in inv['files'] if '/_archive_20260514/old_models/' in m['path']]
oldheaders={m['path']:m for m in read('old_model_headers.json')}
add(table(['舊模型路徑','bytes','mtime','JSON objective','feature 數','tree 數'],[[link(m['path']),f"{m['size']:,}",m['mtime'],','.join(oldheaders.get(m['path'],{}).get('objectives',[])),','.join(sorted(set(oldheaders.get(m['path'],{}).get('parameters',{}).get('num_feature',[])))),','.join(sorted(set(oldheaders.get(m['path'],{}).get('parameters',{}).get('num_trees',[]))))] for m in old]))
add('這些舊檔的 learner／objective／num_feature／num_trees 是從原始 JSON 前後各 150 KB 直接讀取，不靠檔名判定。可見不同監督式版本有 12、13、31 個輸入特徵，以及不同樹數；仍不能由樹數推論訓練次數、耗時或績效。完整標頭觀察見 `_rl_audit/old_model_headers.json`。')
add('大型舊 JSON 已串流掃描 RL 標記，未命中；不是每棵樹的權重都逐節人工解讀。這些成品與 5/11–5/13 的程式／時間互相支持監督式與 RL 並行，但缺原始各次訓練 log，無法補上完整 supervised 訓練次數與耗時。本報告重點統計 PPO 有直接 metadata 的工作階段，不虛增其他模型投入。')
add('### 12.3 Excel 直接檢查\n\n以下筆數是工作表 row（含標題／不含標題均明列），不是完整來回交易數。BUY／SELL／CLOSE 可能分列，不能直接換算勝率。')
add(table(['檔案','bytes','Sheet1 列數','可見紀錄時段','文件屬性 modified（UTC）','判讀'],[
 [link('Trading_Records.xlsx'),'7,474','47（46 筆資料）','2026-03-09 09:14:14–2026-03-25 21:03:21','2026-03-25T13:03:21Z','交易紀錄，不能當 2025 Excel 行情'],
 [link('V8_Trading_Records.xlsx'),'5,871','16（15 筆資料）','2026-03-26 17:00:02–'+re.search(r'>(20\d\d-\d\d-\d\d [^<]+)<',extra['V8_Trading_Records.xlsx']['sheets'][0]['last_row']).group(1),'2026-04-01T02:36:26Z','V8 交易紀錄，未見 PPO policy 身分']]))
add('兩份工作簿的欄位、前三列與末列 OOXML、文件屬性及 SHA-256 留於 `_rl_audit/extra_artifacts.json`。原始取得的 2025 Excel 行情、若曾存在的更早 ML Notebook／訓練資料匯出與交易帳戶身分，仍待本人補充。')
add('## 13. 事件總時間線：規則、ML 與 RL 如何交錯')
add(table(['時間／證據種類','規則／資料／執行線','監督式線','RL 線','可說與不可說'],[
 ['2025 起（本人回憶）','開始取得 Excel 行情','用 ML 分析與長期調適','未有同年 RL 證據','保留回憶，不補造月份'],
 ['2025-12-30（本機時間）','GOLD_MICRO 100,000 rows、爬蟲.py','早期 ML 開始日仍待補','無 RL 證據','行情 2025/9 起點不是研究起點'],
 ['2026/3–4（工作簿／程式時間）','規則回測、交易 Excel、參數搜尋','—','—','不是 PPO 成交'],
 ['2026-05-07（RF mtime）','—','四個 RandomForest 保存物','—','只能證保存的模型類型'],
 ['2026-05-11–12（模型 mtime）','backtest_v4','dir／sniper XGB','5/12 22:23 v1 原型','ML 與 RL 交錯，不是完全替代'],
 ['2026-05-12 23:23（模型 start_time）','根目錄 21 週期 GOLD# 已存在','XGB／LGB 31-feature 專家','T01／R01，4 action','目前最早保存的 PPO 訓練'],
 ['2026-05-13 上午','—','續訓前專家也變更','failed_close、4→3、續訓後 regressed','有退化痕跡，根因不完整'],
 ['2026-05-13 中午／下午','退出條件反覆試','balanced 專家','supervised shaping、SL 重訓再退化','同權重異曲線，不拿最終收益證成功'],
 ['2026-05-13 晚間','候選 validation／test 與主模型比較','同晚 return／barrier 模型','T08 best=300k、final=503808','best 與 final 同次訓練'],
 ['2026-05-18（Git）','Gemini MT5 原型','barrier＋meta overlay','RL 舊檔共同進初始快照','不是 RL 首次開始日'],
 ['2026/6–9（Git／報告）','交易紀錄、成本、forward、保存流程','walk-forward、long／regime／expected-R','PPO 原碼複本不等於新訓練','後期訓練資料筆數不可倒填 5 月'],
 ['2026/11（歷史文件）','規則、H1、成本機制與假說帳本','XGB／LSTM 比較與資料治理','沒有新 PPO 成品證據','不把其他模型或不交易閘門當 RL 演算法']]))
add('## 14. 待本人補充的具體問題\n\n下列問題不阻擋本份文件交付；回答後才能把技術推論改成第一人稱經歷。\n\n1. **2025 年原始 Excel**：第一份檔名、來源、約取得月份、是否有其他電腦／雲端備份；當時第一個 ML 程式和模型是哪個？\n2. **第一次想做 RL 的原因**：是交易不出手、平倉／持有難處理、分類準確率與實際 PnL 不一致，還是想試新方法？現有程式只能證明你多做了決策層，不能代替本人動機。\n3. **5/12–5/13 中間原碼／對話**：4→3 action、Box 0–1→±inf、balanced-target、supervised reward、take-profit、SL0.2 各次修改前後檔與當時說明。\n4. **failed_close 到底怎樣失敗**：模型從不選 close、action 對應錯誤、平倉損益未結算，或其他？最好有 stdout、action counts、交易 CSV。\n5. **regressed／flat**：三份位元相同持平圖是真的三次重畫，或保留舊圖？對應模型、專家、資料、exit rule 與交易數是什麼？\n6. **候選分數**：R08 30 萬步的 val／test／主模型比較、R09 最終分數、18:53 那組專家後來是否完成 PPO？零 byte log 之外是否有終端截圖？\n7. **硬體與時間**：當時 GPU 型號、CPU、是否換 CUDA／Torch、是否曾 OOM／停頓、實際 timer／工作管理員或訓練畫面。不能用現在硬體反推。\n8. **是否還有其他 RL 演算法**：DQN、SAC、A2C 或自寫 Q-learning 的程式／雲端 notebook／舊硬碟；目前專案沒有足夠證據。\n9. **何時決定降低 PPO 優先度**：目前只看得出同晚 return／barrier 接續，與後來 runner 採監督式策略；缺「正式決定放棄／暫停 RL」的日期與本人敘述。\n10. **任何 PPO Demo／實盤嘗試**：需要 policy hash、專家 hash、runner 程式、帳本／版本對應；不能拿早期 Excel 或後來 Gemini 交易當作 PPO 實績。')
add('## 15. 供內部技術分享使用的敘事邊界\n\n以下是可直接採用、但不冒充本人未留下感受的第一人稱技術敘事：\n\n> 我在 2025 年開始取得行情並嘗試分析，這個起點有我的回憶；目前找回的 2025 年末 CSV 與程式也支持那時已經做資料工作。到了 2026 年 5 月，我同時留下 Random Forest、XGBoost、LightGBM 和 PPO 的不同研究線。PPO 不是只換一個模型：我需要自己定義狀態、動作、成本、持倉和獎勵。\n>\n> 最早找回的 PPO 訓練是在 5 月 12 日晚間。隔天我反覆改四動作與三動作、專家訊號、獎勵和退出條件，也試過續訓。保存的資料裡有標成退化的版本，以及整段資金不變的圖。多訓練一百萬步沒有留下必然更好的證據；最終模型也不一定是驗證最佳的模型。\n>\n> 同一組權重還出現不同資金曲線，提醒我模型檔本身不夠：專家、資料、退出條件和測試版本都需要一起保存。後來的研究繼續做報酬回歸、barrier、meta overlay、walk-forward、成本和 forward 對帳。這一年多留下的，是不斷把資料、目標、決策、執行和驗證拆清楚的過程，還不能講成已經找到穩定取勝的方法。\n\n不宜用於簡報的說法：「2025 就開始 PPO」、「訓練 13 次」、「200 萬步證明學得更好」、「持平圖證明零交易」、「Torch 有 CUDA 就代表全程 GPU」、「5 月 18 日才開始研究」、「高報酬圖等於策略驗證」、「其他類別出現在函式庫就代表自己研究過」。\n\n若需要呈現數字，優先用可查的 8 個保存工作階段、9 組權重、7,528,448 新增環境步、4 種不同曲線、M1 4,204,595 rows，並在講者備註保留計數與因果限制。')
if (OUT/'gemini_pnl_section_20261203.md').exists():
 add((OUT/'gemini_pnl_section_20261203.md').read_text(encoding='utf-8'))
if (OUT/'saved_trade_outcomes_section_20261205.md').exists():
 add((OUT/'saved_trade_outcomes_section_20261205.md').read_text(encoding='utf-8'))
if (OUT/'stable_profit_research_section_20261206.md').exists():
 add((OUT/'stable_profit_research_section_20261206.md').read_text(encoding='utf-8'))
add('## 附錄 A. 證據索引與可重查位置\n\n路徑均相對 `D:\\XM`。程式行號採原始檔 splitlines 計數；ZIP／Excel 使用內部 entry、JSON key 或 worksheet row，不虛構文字行號。Git blob 行號可由保存的純文字抽出檔重查。')
sources=[
 ('A01','2025 行情分析入口','爬蟲.py',1,35),('A02','規則回測','回測.py',1,70),('A03','參數搜尋與彙整','chatgpt.py',1,60),
 ('A04','早期 XGB 回測','數據/_archive_20260514/legacy_scripts/backtest_v4.py',190,260),('A05','RL 原型',V1,1,104),('A06','v2 設定與資料',V2,15,157),('A07','v2 專家',V2,160,207),('A08','v2 env／reward',V2,209,331),('A09','GPU 與主訓練',V2,333,405),('A10','候選評估／score',C,65,176),('A11','驗證／候選訓練',C,207,322),('A12','PPO 回測',B,147,285),('A13','報酬回歸與 grid',RET,144,269),('A14','barrier 標籤','數據/barrier_classifier_strategy.py',11,60),('A15','初始 meta／runner 紀錄','數據/VERSION_LOG.md',3,79),('A16','8 月 long-model 結果','數據/gold_long_recent_walk_forward.json',1,None),('A17','8 月報告 FAIL','數據/gold_long_recent_walk_forward.md',1,13),('A18','後期監督式 LSTM','數據/lstm_h1_v1.py',41,74),('A19','後期研究審計','數據/RESEARCH_ARCHITECTURE_AUDIT_V1.md',9,30),('A20','後期研究紀錄與更正','數據/STRATEGY_RESEARCH_2026_11.md',1,80),('A21','研究記憶與資料品質限制','數據/RESEARCH_MEMORY.md',210,230),('A22','研究保存登錄','數據/TRAINING_RUNS.md',1,50),('A23','忽略 archive 的規則','數據/.gitignore',27,27)]
add(table(['索引','用途','原始位置','SHA-256（目前檔案）'],[[i,purpose,ref(path,a,b),hashlib.sha256((ROOT/path).read_bytes()).hexdigest()] for i,purpose,path,a,b in sources]))
add('### A.1 數值與二進位來源位置\n\n- 每個 R 模型：外層 ZIP 的 `data` → num_timesteps／_num_timesteps_at_start／_total_timesteps／start_time／_n_updates／spaces／超參數；`system_info.txt` → 環境；`policy.pth` → 內層 ZIP `data.pkl` 的 state_dict key 與 tensor shape／storage opcode。\n- 每個 E 專家：XGB JSON 的 `learner.learner_model_param`／`feature_names`／`objective`／version；LGB 文字前段 `num_class`、`feature_names` 與結尾 parameters。\n- Excel：`xl/worksheets/sheet1.xml` 第 1 列 header，資料從第 2 列開始；`docProps/core.xml` 的 created／modified。\n- CSV：第 11 節全表；有 header 者資料列 1 對應實體第 2 列，GOLD_MICRO 無 header 則資料列等於檔案列；UTF-16 的換行不可拿單純 byte 換行數取代 csv.reader。\n- 圖片：C01–C04 全部原始位置與 hash 見第 10 節；視讀約數均另標示。\n- TensorBoard：遞迴清單未找到研究範圍內 `events.out.tfevents*`／其他 tfevents 檔；模型 tensorboard_log 也均為 null。這是搜尋範圍內缺證據，不否定其他磁碟曾存在。')
add('## 附錄 B. PPO 精簡完整 metadata 與權重架構\n\n以下直接摘錄原始 JSON 中與研究史相關的欄位，省去 base64 序列化函式／陣列和函式庫 docstring，避免將內附 A2C 描述誤認為另外的實驗。可由原始 ZIP 重查；不需要載入模型。')
keep=['verbose','num_timesteps','_total_timesteps','_num_timesteps_at_start','seed','start_time','learning_rate','tensorboard_log','_episode_num','use_sde','sde_sample_freq','_current_progress_remaining','_stats_window_size','_n_updates','n_envs','n_steps','gamma','gae_lambda','ent_coef','vf_coef','max_grad_norm','batch_size','n_epochs','clip_range_vf','normalize_advantage','target_kl','_last_lr','policy_kwargs']
for m in ordered:
 d=m['data'];dim=next(x for x in shapes if x['sha256']==m['sha256'])
 info={k:d[k] for k in keep if k in d};info['start_time_utc']=datetime.datetime.fromtimestamp(d['start_time']/1e9,datetime.timezone.utc).isoformat();info['start_time_plus08']=datetime.datetime.fromtimestamp(d['start_time']/1e9,tz).isoformat();info['zip_data_time_without_timezone']=m['ziptime']
 for k in ['observation_space','action_space','clip_range']:
  info[k]={key:value for key,value in d[k].items() if key!=':serialized:'} if isinstance(d.get(k),dict) else d.get(k)
 info['policy_class']='stable_baselines3.common.policies.ActorCriticPolicy';info['layers']=dim['layers']
 add(f"### {rid[m['sha256']]} metadata\n\n來源：{link(m['path'])}；ZIP SHA `{m['sha256']}`。\n\n```json\n{json.dumps(info,ensure_ascii=False,indent=2)}\n```\n\n```text\n{m['system'].strip()}\n```")
add('## 附錄 C. 關鍵 RL 原始碼行號快照\n\n以下為本次只讀取得的原文，行首數字是原始行號，不是可直接執行的訓練腳本。保留原語言註解與程式字面值。這份附錄提供他台電腦／製作簡報時的可編輯參考；**不是要求執行程式**，也不表示每一份早期模型都已與這份較晚原碼唯一配對。')
for p in [V1,V2,C,B]:
 lines=(ROOT/p).read_text(encoding='utf-8-sig').splitlines();h=hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
 add(f"### {p}\n\nSHA-256：`{h}`；本機 mtime `{meta[p]['mtime']}`。\n\n```text\n"+'\n'.join(f'{i:04} | {l}' for i,l in enumerate(lines,1))+'\n```')
add('## 附錄 D. 本次調查產物與驗證\n\n輔助檔全部放在同目錄 `_rl_audit/`，只讀取原始研究材料，沒有把研究工作包裝成自動執行入口。這些是考古的觀察紀錄，不是新的模型訓練／策略驗證結果。')
items=[('inventory.json','全部檔案、目錄、大小、時間、排除標記與列舉錯誤'),('text_scan.json','首輪文字搜尋行號與研究 source SHA'),('models.json','全部 ZIP entry 與 SB3 模型摘要'),('model_detail.json','13 份模型原始 data、環境、policy strings、hash'),('policy_shapes.json','9 組權重 tensor 形狀／pickle offset'),('curves.json','8 圖、4 個內容的 hash 與時間'),('curves_contact.png','4 種原始曲線縮圖，供人工核對'),('market_inventory.json','155 份行情格式 CSV 的逐列統計／SHA／header'),('git_inventory.json','可達 commit、物件、刪檔、reflog、fsck 輸出'),('git_python_rl.json','474 個 Python／Notebook blob 的 RL 搜尋結果'),('unreachable_detail.json','5 commit、41 tree、229 blob 的進一步唯讀檢查'),('pyc_headers.json','舊 bytecode header 的 magic／source time／size'),('pyc310_analysis.json','舊 3.10 code objects 與現存原碼的靜態差異'),('extended_coverage.json','大型 JSON、1131 Git 文字 blob、26 專家、4 RF、324 NPZ 的額外檢查'),('extra_artifacts.json','Excel OOXML、TensorBoard 搜尋、非 ZIP 壓縮格式清單')]
items.extend([('encoding_followup.json','121 份 log、48 份 UTF-16 文字與 42 個 Git UTF-16 blob 的解碼補查'),('old_model_headers.json','7 份舊 XGBoost JSON 的目標、特徵數與樹數')])
add(table(['調查產物','內容'],[[f'[{n}](_rl_audit/{quote(n)})',desc] for n,desc in items]))
add('調查的可重現邏輯在 `_rl_audit/investigate.py`、`count_market.py`、`inspect_artifacts.py`、`model_detail.py`、`deep_git.py`、`inspect_pyc310.py`、`complete_coverage.py`、`build_report.py`。其中 `inspect_pyc310.py` 只適用現有 Python 3.10；沒有安裝、更新或修改任何環境。\n\n驗證項目：產物存在、Markdown 連結目的地存在、引用行號在原檔範圍內、9 組模型／8 組 start_time／總步數去重邏輯一致、13 份 PPO 原檔 SHA 與讀取時一致、4 份 RL 原碼 SHA 與初始搜尋一致、所有 CSV 的大小與 mtime 未變。結果另見 `_rl_audit/report_validation.json`。\n\n沒有執行研究測試套件、模型預測、訓練、策略評估或回測；它們不屬本次只讀考古的驗證範圍。未能確認的歷史結果依上述限制保留，沒有以新跑的數字冒充舊結果。')
if (OUT/'broker_all_positions_appendix_20261203.md').exists():
 add((OUT/'broker_all_positions_appendix_20261203.md').read_text(encoding='utf-8'))
report_text='\n\n'.join(texts)+'\n'
if (OUT/'gemini_broker_pnl_20261203.json').exists():
 report_text=report_text.replace('## 1. 證據規則、調查範圍與限制','**實際交易損益更新（2026-12-03）**：唯讀查詢既有 Demo 終端後，全帳戶 639 筆完整平倉合計 **淨虧 3,489.33 美元**。明確標記 Gemini AI 舊版加 BarrierLive 的 244 筆合計 **淨虧 444.53 美元**；只算現存 Gemini magic 的 215 筆則為 **淨虧 172.91 美元**。三者是包含關係，不能相加；帳務等式、每版歸屬與月表見第 16 節。\n\n## 1. 證據規則、調查範圍與限制',1)
DEST.write_text(report_text,encoding='utf-8')
print('REPORT',DEST,'bytes',DEST.stat().st_size,'lines',len(DEST.read_text(encoding='utf-8').splitlines()))
