基準 `392ab7a` 的兩項限定確認均通過，未發現本次修正引入的實質錯誤。

1. **核准時間：PASS**  
   記憶體核准檔實測：缺少、`null`、`"NaT"`、無時區及無效字串均拒絕；合法 UTC／帶 offset 時間放行；晚於起點的核准仍拒絕。見 [parallel_shadow_v1.py:150](/D:/XM/數據/parallel_shadow_v1.py:150)。

2. **保存流程：PASS**  
   在記憶體中執行實際的 report／metrics 寫入運算式、`fill_manifest`、`record_review` 與封存驗證流程。interim、final 兩種情況均通過：
   - 未記錄審查時，驗證器拒絕缺少 `validator_result`。
   - 記錄 PASS 或 FAIL 後，`validate_run` 均為 **0 錯誤**。
   - 記憶體封存後再次驗證，亦為 **0 錯誤**。

   BAT 兩條成功路徑均提示「獨立審查 → record-review → finalize」，見 [第 35 行](/D:/XM/數據/run_parallel_shadow.bat:35)、[第 63 行](/D:/XM/數據/run_parallel_shadow.bat:63)。snapshot 僅本機保存及 `partial` 限制已如實揭露。

指定 `.venv\Scripts\python.exe -B parallel_shadow_v1.py selftest` 回報 `selftest OK`，退出碼 0。

未執行完整策略 run／evaluate、BAT、freeze 或 MT5；未讀受保護資料，未寫入儲存庫或登記表。

結論：PASS
