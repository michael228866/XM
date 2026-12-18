第 2 輪仍有 **2 項需修正問題，均在②帳本與報表路徑**。①、③、④的主要修正成立。

1. **① 跨夏令期間：目前 GOLD 使用範圍下已解決。**

   [持倉計時](/D:/XM/數據_dailyloss/gemini.py:1036) 已使用還原後的 UTC，兩個跨切換反例均通過。

   我只解析指定 CSV 的日期、時間欄位，得到 **4,204,595 根 M1**；週六、週日各 1 根，分別為 `2014-07-05 00:00`、`2015-03-08 00:00`，均非歐盟夏令切換日。因此，對目前 GOLD 交易時段及 15／120 分鐘窗口，保留伺服器時鐘相減的理由成立，暫無必須增加保護的實證。

   但 [DEPLOY:32](/D:/XM/數據_dailyloss/research_evidence/gemini_server_clock_v1/DEPLOY.md:32) 的「不可能」應限定於目前交易時段。AST 鎖定本身不是正確性理由；若日後允許週末成交或延長窗口，必須改用 UTC。秋季重複小時目前固定採較早偏移，也不能宣稱所有輸入都能唯一還原。

2. **② 帳本：未解決，包含以下兩項問題。**

   **問題 1：跨部署去重會丟掉新增時差，結果依輸入順序改變。**

   [去重邏輯](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:92) 遇到同一 deal 就直接 `continue`，沒有將新觀測的 `server_utc_offset_seconds` 補入舊列；[換算](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:145) 因而可能完全不執行。

   記憶體合成反例：真實進場 `01:17Z`、出場 `01:27Z`，券商原值為 `03:17`、`03:27`；新列另帶 `7200` 秒偏移。

   | 輸入順序 | 帳本出場時間 | UTC `[01:00,02:00)` 筆數 |
   |---|---|---:|
   | 全新列 | 01:27Z | 1 |
   | 舊列＋新列 | 03:27Z | 0 |
   | 新列＋舊列 | 01:27Z | 1 |

   前後兩種混合順序都算出 **2 筆重複、無衝突、complete**。另以「舊 entry＋新 exit」輸入，會因時間倒置變成 `Unknown`。

   `calculate_metrics` 的窗口比較本身正確，但它信任帳本時間。應在去重時合併一致的時差資訊、拒絕互相矛盾的偏移；舊 Gemini 列則需要明確遷移或時間域標記，不能繼續默認為 UTC。

   **問題 2：`forward_test_report_v2` 仍把原始券商時間範圍標成 UTC。**

   [報表時間範圍](/D:/XM/數據_dailyloss/forward_test_report_v2.py:369) 直接解析原始 `deal_time`，沒有套用偏移。上述全新列反例中，帳本正確得到 `01:17Z–01:27Z`，但報表仍輸出：

   ```text
   deal_time_bounds.UTC = 03:17Z–03:27Z
   ```

   應統一換算，或明確標為券商原始時鐘。其他使用帳本結果的窗口、持倉時間與分組路徑，會繼承問題 1。

   已確認正確部分：`deal_time`／`time_msc` 原值保留，毫秒一致性檢查先於換算；[manifest 設定](/D:/XM/數據_dailyloss/gemini.py:48) 也已補齊。

3. **③ 部署：主要問題已解決。**

   實際執行以下唯讀檢查，**exit code 0**：

   ```text
   git -C D:/XM/數據 apply --check D:/XM/數據_dailyloss/research_evidence/gemini_server_clock_v1/gemini_server_clock_v1.patch
   ```

   patch 包含 **4 個檔案**；絕對路徑、三個既有檔案備份、新測試交付及還原方式均已補上。實際部署與回復未執行。

   獨立重做[常數及 AST 比對](/D:/XM/數據_dailyloss/test_demo_trading_foundation_v1.py:626)：正式目錄唯一常數不符確實是預期 `0.02`、實際 `RISK_PER_TRADE=0.005`；8 個鎖定函式均相符。因此 DEPLOY 對這項既有失敗的說明正確。

4. **④ `codex.py` 描述：已解決。**

   [paper 分支](/D:/XM/數據_dailyloss/codex.py:867) 直接開紙上部位，每日損益查詢只在後面的 [live 分支](/D:/XM/數據_dailyloss/codex.py:879)。改稱「潛在 live 風控缺陷」正確。

驗證結果：

- `.venv` 指定四套：**90 項，67 通過、23 errors**；全部 errors 均為無法建立暫存目錄。另將這 67 項獨立重跑，全部通過。
- Python 3.10 新套件：**10 項，9 通過、1 項暫存目錄 error**。
- patch 涉及的 4 個 Python 檔案，記憶體語法編譯全部通過。
- 對方回報的完整 90／90、10／10，本沙箱無法獨立重現。

全程未修改檔案、連線 MT5、停止或重啟程序、下單，亦未讀取受保護資料。

結論：FAIL（2 項）
