本輪仍有 **2 項問題**：舊交易時間域的誤用尚未解決，另新增異常偏移造成整批帳本中止的錯誤。審查 HEAD 為 `45fd9ee`。

1. **去重修正成立，指定反例均與輸入順序無關。**

   記憶體枚舉結果：

   | 輸入 | 排列數 | 結果 |
   |---|---:|---|
   | 全新列 | 2 | complete，出場 `01:27Z` |
   | 舊＋新 | 24 | complete，出場 `01:27Z` |
   | 新＋舊 | 24 | complete，出場 `01:27Z` |
   | 舊 entry＋新 exit | 2 | Unknown，含 `mixed_server_clock_conversion`，time_basis Unknown |

   前三組 UTC `[01:00,02:00)` 均計入 **1 筆**；矛盾偏移的兩種順序均標記 `conflicting_server_clock_offset` 並判為 Unknown。對應 [去重處理](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:95)、[混合換算檢查](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:166)。

2. **問題 1：新增標記不足以避免舊交易被當成 UTC 統計。**

   [time_basis](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:268) 仍將舊 Gemini 交易標為 UTC；[窗口篩選](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:298) 先使用錯誤時間排除交易，才於 [第 341 行](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:341) 計算缺偏移筆數。

   合成反例：兩筆交易真實出場皆為 `2026-12-06 22:27Z`，其中一筆只有舊紀錄，另一筆有 `7200` 偏移：

   - UTC `[22:00,23:00)` 只計入 **1 筆**，卻回報 `trades_without_server_clock_offset=0`。
   - 無窗口報表把兩筆合併為同一 UTC 分區，卻分到 **12/06、12/07**，週次分到 **W49、W50**，Session 也分到不同時段。
   - 報表的 [選取與時間分區](/D:/XM/數據_dailyloss/forward_test_report_v2.py:270)、[每日／每週](/D:/XM/數據_dailyloss/forward_test_report_v2.py:285)、[Session](/D:/XM/數據_dailyloss/forward_test_report_v2.py:313) 均未使用新標記防止混用。
   - [資料品質檢查](/D:/XM/數據_dailyloss/forward_data_quality_v4.py:154) 也僅以 `time_basis == "UTC"` 判定 `utc_time`。

   同筆交易部分換算已會排除；完整舊交易在固定偏移下的持倉分鐘差仍正確，但無法據此保證其他時間統計安全。應在已知舊 Gemini 來源的消費路徑隔離或排除，並揭露窗口篩選前的未換算交易。

3. **問題 2：新增去重分支會因異常偏移中止整批處理。**

   [第 106 行](/D:/XM/數據_dailyloss/forward_trading_ledger_v1.py:106) 的 `number()` 位於逐列例外處理之外。

   記憶體反例：有效新列後，加入同 deal、`server_utc_offset_seconds="bad"` 的重複觀測：

   ```text
   20c7c92 → complete
   45fd9ee → ValueError: Missing/invalid numeric field
   ```

   同樣異常若出現在非重複列，既有解析會正常標為 Unknown。去重路徑也應捕捉並標記，避免整份帳本／報表中止。

4. **報表 bounds 與部署文件修正成立。**

   [deal_time_bounds](/D:/XM/數據_dailyloss/forward_test_report_v2.py:369) 已驗證：有偏移轉 UTC；無偏移列另列 `UTC_tag_without_server_clock_offset`。但此修正沒有延伸至上述統計路徑。

   [DEPLOY.md](/D:/XM/數據_dailyloss/research_evidence/gemini_server_clock_v1/DEPLOY.md:32) 已限定目前交易時段；備份／回復 **4 個既有檔案**，patch 共 **5 個檔案**。實跑：

   ```text
   git -C D:/XM/數據 apply --check D:/XM/數據_dailyloss/research_evidence/gemini_server_clock_v1/gemini_server_clock_v1.patch
   exit code 0
   ```

驗證：5 個 Python 檔案記憶體語法編譯通過；`.venv` 四套 **90 項：67 通過、23 errors**，全部 errors 均為沙箱無可用暫存目錄；Python 3.10 新套件 **10 項：9 通過、1 個相同暫存目錄 error**。委派方回報的 90／10 項全通過，本沙箱無法完整重現。

全程未修改檔案、連線 MT5、操作程序、下單或讀取受保護資料；未執行實際部署。

結論：FAIL（2 項）
