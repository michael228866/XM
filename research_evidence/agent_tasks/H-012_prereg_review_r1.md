目前尚不可正式登記，需修正 **6 項**。本次僅執行 `.venv/Scripts/python.exe -B exp_h012_v1.py selftest`，輸出 `selftest OK`，但有除法警告；未執行 `run`、未讀取歷史回補結果或指定禁區，未修改檔案。

已確認：

- ATR 使用事件前 14 根 true range；急動、全時段去重及方向只用當下與過去資訊，未發現事件定義前視。[h012_cost_calibration_v1.py:74](D:/XM/數據/h012_cost_calibration_v1.py:74)
- t+1 精確分鐘進場、反向交易、搜尋出場及最多延遲 180 分鐘，符合草稿主要規則。[exp_h012_v1.py:45](D:/XM/數據/exp_h012_v1.py:45)
- 做多付進場、做空付出場，倍數、點數換算及每筆一次 0.085 均一致；報告也明確區分估計成本與歷史 tick 成本。[exp_h012_v1.py:67](D:/XM/數據/exp_h012_v1.py:67)、[exp_h012_v1.py:153](D:/XM/數據/exp_h012_v1.py:153)
- 判定分支順序唯一，S1–S3 未直接參與 outcome；成本依賴標記另行計算。[exp_h012_v1.py:125](D:/XM/數據/exp_h012_v1.py:125)
- 開發起點確實來自逐月 SPREAD 缺失比例規則，沒有使用績效；2018-11 的數值依據沿用已審查 T-024，本次未重算。[h012_cost_calibration_v1.py:192](D:/XM/數據/h012_cost_calibration_v1.py:192)、[AGENT_TASKS.md:1061](D:/XM/數據/AGENT_TASKS.md:1061)

必要修改如下：

1. **判定使用四捨五入後的數值，改變零門檻。**  
   `boot_ci` 先將平均與 CI 四捨五入至四位，再供 outcome、成本依賴標記使用。例如平均淨回補 `+0.00004` 會變成零，被判「推翻」；CI 下界同樣可能由正變零。應以完整精度判定，僅顯示時四捨五入，補正負零附近的 selftest。  
   位置：[exp_h012_v1.py:81](D:/XM/數據/exp_h012_v1.py:81)、[exp_h012_v1.py:128](D:/XM/數據/exp_h012_v1.py:128)。

2. **bootstrap 群集日期與草稿不一致。**  
   草稿指定「事件日」，程式使用進場日。23:59 事件於翌日 00:00 進場，會被分到不同群集，影響 CI。應改用事件 `TIME_DT` 日期；若要用進場日，必須在看結果前明確修訂草稿。  
   位置：[H012_PREREG_DRAFT_V1.md:67](D:/XM/數據/H012_PREREG_DRAFT_V1.md:67)、[exp_h012_v1.py:63](D:/XM/數據/exp_h012_v1.py:63)。

3. **樣本不足與成本缺值的處理尚未閉合。**  
   有效樣本計數只看 +60 出場，但成本缺值會被統計時另行刪除；可能以 200 個有效事件通過樣本門檻，實際淨回補卻僅剩 199 個。須預先固定缺成本時的處置，分列可出場與可估成本樣本數。另 `underpowered` 不在帳本合法 outcome 中，會在正式結果追加時遭拒；應採合法 outcome 並另存樣本不足診斷，或同步修改相關契約。空群組也須明確處理，避免目前 selftest 的警告與 NaN CI。  
   位置：[exp_h012_v1.py:71](D:/XM/數據/exp_h012_v1.py:71)、[exp_h012_v1.py:99](D:/XM/數據/exp_h012_v1.py:99)、[exp_h012_v1.py:126](D:/XM/數據/exp_h012_v1.py:126)、[research_memory_v1.py:58](D:/XM/數據/research_memory_v1.py:58)。

4. **S3 在區間外沒有根時，仍回報為損益兩平倍數。**  
   `f(0)<0` 回傳 0、`f(10)>0` 回傳 10，但這兩者都不代表該處平均淨回補等於零。應回報「零成本倍數下已為負」或「翻轉點大於 10」，只有找到根時才給數值翻轉點；同步補草稿與 selftest。  
   位置：[exp_h012_v1.py:85](D:/XM/數據/exp_h012_v1.py:85)、[H012_PREREG_DRAFT_V1.md:42](D:/XM/數據/H012_PREREG_DRAFT_V1.md:42)。

5. **manifest 的資料範圍與列數不實。**  
   loader 保留所有早於 `data_end` 的資料，包含 2014 年起的暖機資料；manifest 卻把資料起點填成 2018-11，並以全部載入列數充當開發期 `test_rows`。伺服器時間也直接填入 `_utc` 欄位。應分別記錄來源範圍、暖機範圍、事件評估範圍及各自列數，明確處理時區；原始資料留存位置與狀態也應可追溯。  
   位置：[exp_h012_v1.py:30](D:/XM/數據/exp_h012_v1.py:30)、[exp_h012_v1.py:158](D:/XM/數據/exp_h012_v1.py:158)。

6. **尚缺可通過帳本與機械審查的正式登記物件。**  
   必須建立唯一實驗 ID，指定 `hypothesis=H-012`、`module=exp_h012_v1`、`role=exploratory`，完整凍結 spec、evaluation_windows、decision_rule，並雜湊鎖定模組、`add_events` 所在依賴與草稿。[research_memory_v1.py:26](D:/XM/數據/research_memory_v1.py:26)

   同時補齊 `training_window_note`、`claim_scope`、controls、trials_declared、power_note、成本記帳與 data_windows。2018-11 早於細粒度價格的 2019 邊界，須明寫使用者同意範圍與 T-024 依據的 `boundary_exception`。[research_critic_v1.py:33](D:/XM/數據/research_critic_v1.py:33)、[research_memory_v1.py:49](D:/XM/數據/research_memory_v1.py:49)

   現有機械審查預設要求交易指標及 ≥2 倍成本壓力，草稿尚未符合；須事前明確處理事件研究的適用檢查，不能只填欄位卻未實作。最後追加範圍修訂與 formal 授權紀錄，取得正式實驗 ID 下的 mechanical 與獨立審查 approve。本次草稿審查不能取代這兩筆紀錄。[research_critic_v1.py:40](D:/XM/數據/research_critic_v1.py:40)、[research_memory_v1.py:270](D:/XM/數據/research_memory_v1.py:270)

H-012 結論：FAIL（6 項）
