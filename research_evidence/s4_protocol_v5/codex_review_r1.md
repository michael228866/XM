本次審查發現 **5 項必須修正**，目前不符合啟動條件。全程唯讀，未連線 MT5、未讀取受保護資料、未再委派。

1. **截止前的結果封鎖可繞過。**  
   `run(..., gated=False)` 直接略過新限制；`validate(out, start, end)` 接受任意期間，未限制只能使用開發資料，便開始計算機率、交易與拒絕原因。純記憶體測試已確認兩條路徑都能讓未來窗口進入策略計算。CLI `validate` 的預設歷史期間沒有此問題，但 Python 呼叫介面仍有漏洞。  
   證據：[parallel_shadow_v1.py:473](/D:/XM/數據/parallel_shadow_v1.py:473)、[parallel_shadow_v1.py:678](/D:/XM/數據/parallel_shadow_v1.py:678)。  
   **修正：**共用不可略過的窗口保護；測試例外限於合成資料，歷史驗證明確拒絕與前推窗口重疊。

2. **「完整期間」沒有驗證實際時間與來源。**  
   `run` 依 snapshot manifest 的 `end_server` 判定是否完整；`evaluate` 只檢查 summary 的窗口與 `complete_period`，沒有核對目前時間已過截止，也未驗證來源交易確實由受控完整執行產生。以記憶體提供 2099 年完整窗口摘要，`evaluate` 已通過檢查、進入交易檔讀取。這證明檢查不足，並非表示已產生任何真實未來結果。  
   證據：[parallel_shadow_v1.py:487](/D:/XM/數據/parallel_shadow_v1.py:487)、[parallel_shadow_v1.py:545](/D:/XM/數據/parallel_shadow_v1.py:545)。  
   **修正：**在計算入口強制可信時間已達截止，並驗證 snapshot、來源執行與交易產出的完整性。

3. **沒有強制「第一個星期一」，且冬令時間換算錯誤。**  
   檢查僅要求星期一且晚於凍結與核准；測試中，12/18 完成核准卻選擇翌年 2/1，仍被接受。另固定加三小時：冬令時間 12/20 21:30 UTC 實為伺服器星期日 23:30，合法的 12/21 00:00 卻被拒絕。  
   證據：[GOLD_S4_PROTOCOL_V5.md:19](/D:/XM/數據/GOLD_S4_PROTOCOL_V5.md:19)、[parallel_shadow_v1.py:162](/D:/XM/數據/parallel_shadow_v1.py:162)。  
   **修正：**依已認證的伺服器時區，從凍結與核准的較晚時間唯一計算下一個星期一，要求起點完全相等。

4. **凍結清單確實含有下單呼叫。**  
   副本含 `mt5.order_send`、開倉與平倉呼叫，且 `DRY_RUN=False`；直接執行副本會進入 `live_trading_loop()`。一般 shadow 路徑未發現呼叫這些函式，但仍明確違反協定「凍結模組都不含下單呼叫」的安全條件。  
   證據：[parallel_shadow_v1_gemini.py:78](/D:/XM/數據/parallel_shadow_v1_gemini.py:78)、[parallel_shadow_v1_gemini.py:110](/D:/XM/數據/parallel_shadow_v1_gemini.py:110)、[parallel_shadow_v1_gemini.py:1353](/D:/XM/數據/parallel_shadow_v1_gemini.py:1353)、[GOLD_S4_PROTOCOL_V5.md:63](/D:/XM/數據/GOLD_S4_PROTOCOL_V5.md:63)。  
   **修正：**建立保留相同訊號與特徵邏輯、移除交易能力的研究副本，重新比對與凍結。

5. **新協定未納入凍結，文件仍有衝突。**  
   `pipeline_modules()` 未包含 `GOLD_S4_PROTOCOL_V5.md`，修改協定不會使凍結驗證失敗。登記文件仍允許期間描述報告，並聲稱正式 `gemini.py` 在凍結清單中；此外，「一次 run 加一次 evaluate」沒有執行紀錄或重跑限制。  
   證據：[parallel_shadow_v1.py:132](/D:/XM/數據/parallel_shadow_v1.py:132)、[PARALLEL_SHADOW_REGISTRATION_V1.md:75](/D:/XM/數據/PARALLEL_SHADOW_REGISTRATION_V1.md:75)、[GOLD_S4_PROTOCOL_V5.md:41](/D:/XM/數據/GOLD_S4_PROTOCOL_V5.md:41)。  
   **修正：**凍結協定並統一文件；保存唯一正式執行／揭露紀錄，明訂失敗重試方式。

其餘核對結果：

- v5 明文保留 v4 歷史與受保護資料、不解封，並禁止將已看過期間重新標為獨立證據，符合使用者決策。但「起點以前的所有市場資料可以查看」應明確排除 v4 受保護資料，避免與前文衝突。[GOLD_S4_PROTOCOL_V5.md:8](/D:/XM/數據/GOLD_S4_PROTOCOL_V5.md:8)、[GOLD_S4_PROTOCOL_V5.md:31](/D:/XM/數據/GOLD_S4_PROTOCOL_V5.md:31)。
- 三類資料及實盤監控洩露資訊已有說明；凍結候選與依中途資訊修改的版本亦有區分。[GOLD_S4_PROTOCOL_V5.md:27](/D:/XM/數據/GOLD_S4_PROTOCOL_V5.md:27)、[GOLD_S4_PROTOCOL_V5.md:37](/D:/XM/數據/GOLD_S4_PROTOCOL_V5.md:37)。
- 副本與目前 `HEAD 3c064f9` 的 `gemini.py` **逐位元組相同**，SHA-256 均為 `d773ee3b7e34c812afc8646503c18d47c7e381c31fb6c8c2be79bce00157a7e1`。
- 實際載入清單包含副本、不含正式 `gemini.py`；`shadow_replay_v1.gemini` 確認指向副本。`sizing_risk_ablation_v1` 本身沒有匯入 Gemini。
- 模擬風險使用登記的 `0.005`；副本的 `RISK_PER_TRADE=0.02` 僅在交易迴圈使用，未被所查模擬路徑引用。[parallel_shadow_v1.py:347](/D:/XM/數據/parallel_shadow_v1.py:347)。
- `snapshot` 路徑只抓取行情與產生資料摘要，未發現策略計算。
- 已執行 `.venv\Scripts\python.exe -B parallel_shadow_v1.py selftest`：**通過，輸出 `selftest OK`**。

結論：FAIL；必須修正截止封鎖繞過、截止時間與來源驗證、唯一起點、凍結副本下單能力，以及協定凍結與文件／單次執行規範。

