# T-016 Codex 最終驗收（v2 第 3 輪修正 1af4ec8，2026-12-17）

提示：見 AGENT_TASKS.md T-016。以下為 Codex 原文。

已唯讀核對 `633ab4f..1af4ec8`，HEAD 為 `1af4ec8`，worktree 乾淨。未修改檔案、未委派、未訓練、未讀受保護資料。12 項測試結果採用 Claude 提供的 `OK`；另執行了不寫檔、不擬合模型的摘要／驗證器反例。

1. **第 3 輪問題修正：FAIL（封存仍有缺口）**
   - **封存流程：FAIL。** 已補 manifest、候選欄位及先審查再 finalize 的流程，但零成交、全勝結果仍無法封存，詳見第 2 項。[manifest 寫入](/D:/XM/數據_trainfix/gold_long_train_v2.py:361)
   - **原生週界：PASS。** 改由 D1／W1／MN1 開盤時間找前後 M1，週日交易反例有明確斷言。[邊界推導](/D:/XM/數據_trainfix/gold_long_train_v2.py:108)、[週日測試](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:76)
   - **三天防護限制：PASS。** 提案已揭露非交易日曆、不檢查中間缺洞及可能誤擋長假。[限制說明](/D:/XM/數據_trainfix/RETRAIN_PROPOSAL_GOLD_LONG_V2.md:158)
   - **報告文字：PASS。** 殘留的「原版閘門」已改為「仿原版閘門」。[報告](/D:/XM/數據_trainfix/gold_long_train_v2.py:447)

2. **修正是否引入錯誤：FAIL**
   - **零成交／全勝無法封存。** 零成交回傳 `profit_factor=None`、`mean_r=None`；全勝回傳 `profit_factor=None`，再直接寫入 registry。驗證器把 `None` 視為必填缺漏。唯讀反例實際得到：
     - 零成交：`missing manifest.registry.pf`、`missing manifest.registry.mean_r`
     - 全勝：`missing manifest.registry.pf`

     證據：[摘要](/D:/XM/數據_trainfix/gold_long_train_v2.py:149)、[registry](/D:/XM/數據_trainfix/gold_long_train_v2.py:401)、[必填判定](/D:/XM/數據/training_run_history.py:160)。應保留未定義指標的真實語義，讓這些合法結果也能封存。
   - **MT5 抓取終點紀錄錯誤。** 呼叫指定四天出場緩衝，實際請求到 `end + 4 天`，新增的 `fetch_end_utc` 卻記成 `end`。本配置實際請求終點為 **2026-12-16**，紀錄為 **2026-12-12**。[紀錄位置](/D:/XM/數據_trainfix/gold_long_train_v2.py:458)、[實際計算](/D:/XM/數據_trainfix/shadow_replay_v1.py:80)
   - boundary 推導、快照 SHA-256 計算、record-review 閘門及 BAT seed 格式未發現其他修正錯誤。[快照](/D:/XM/數據_trainfix/gold_long_train_v2.py:328)、[審查紀錄](/D:/XM/數據_trainfix/gold_long_train_v2.py:406)、[BAT](/D:/XM/數據_trainfix/RUN_TRAINING_GOLD_LONG_V2.bat:28)

3. **測試能否抓到修正被改壞：FAIL**
   
   週日起棒、移除 23:59、舊 shift、缺少審查與正常封存都有真正斷言；子程序失敗也會使測試失敗。[邊界測試](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:63)、[封存斷言](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:187)、[程序斷言](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:209)

   但冒煙測試使用注入資料，且要求有成交，未涵蓋上述零成交／全勝與實際 MT5 抓取紀錄；也未直接斷言原始快照的 manifest 雜湊等於檔案雜湊。[測試設定](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:167)、[成交要求](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:196)

4. **時間序列因果一致性：PASS（靜態檢查範圍）**
   
   validation 模型只使用 validation 前資料；test 模型只使用 test 前資料，兩者各 purge 240 列。候選只按 validation 選擇，validation 出場資料截在 test 起點。[切分與選擇](/D:/XM/數據_trainfix/gold_long_train_v2.py:256)

   尾端超過三天即中止，且在快照與訓練之前檢查；此項僅為已揭露的粗略防護。[尾端檢查](/D:/XM/數據_trainfix/gold_long_train_v2.py:240)

5. **訓練與實盤特徵語義：PASS（離線 parity 範圍）**
   
   訓練列使用 `M1 open + 1 分鐘` 作決策時間，parity 同時將 `ClosedBars.now` 設為該時點，再呼叫實盤特徵函式；沒有整列 shift。主目錄與 worktree 的特徵函式一致，兩份 `gemini.py` 差異僅為風險比例常數。[決策時間](/D:/XM/數據_trainfix/gold_long_train_v2.py:58)、[parity 呼叫](/D:/XM/數據_trainfix/gold_long_train_v2.py:82)、[實盤函式](/D:/XM/數據/gemini.py:704)

   這證明離線重播語義一致；本次未執行完整真實資料 parity 或驗證 MT5 即時換棒延遲。

6. **資料洩漏：PASS（所查程式路徑）**
   
   高階特徵只向後合併已收盤資料；未來價格只用於標籤及交易結果，訓練端有 purge，閾值選擇未使用 test 結果。另有修改未收盤資料、要求當下特徵不變的測試。[特徵合併](/D:/XM/數據_trainfix/gold_long_train_v2.py:66)、[purge](/D:/XM/數據_trainfix/gold_long_train_v2.py:258)、[負對照測試](/D:/XM/數據_trainfix/test_gold_long_train_v2.py:97)

7. **可重現性與 provenance validate：FAIL**
   
   raw bars 已逐時框保存並計算 SHA-256；finalize 會遞迴雜湊保存檔案。BAT seeds 符合 `NAME=VALUE`，環境版本由 create 保存，正常冒煙案例有 finalize／validate 斷言。[raw bars](/D:/XM/數據_trainfix/gold_long_train_v2.py:328)、[封存雜湊](/D:/XM/數據/training_run_history.py:633)、[環境](/D:/XM/數據/training_run_history.py:200)

   剩餘阻擋仍是第 2 項：**合法零成交／全勝結果不能通過 validate，以及 MT5 抓取終點紀錄不符實際請求**。正常案例通過不能涵蓋這兩項。

驗收結論：FAIL
