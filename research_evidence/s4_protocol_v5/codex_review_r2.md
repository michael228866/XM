審查版本：`main / 31ed5f2`。本輪仍有阻擋項，**目前不宜 freeze、建立正式核准檔或啟動窗口**。全程未改檔、未連線 MT5、未讀取受保護資料、未再委派。

| 第 1 輪項目 | 本輪判定 |
|---|---|
| 1. guard 覆蓋所有計算路徑 | **未完成**：仍有放行及未設防入口，詳見下文。 |
| 2. 真實時鐘與正式執行來源 | **部分修正**：預設 `run/evaluate` 已查真實時鐘；正式產物的完整性仍未綁定。 |
| 3. 唯一起點與 Athens 換算 | **已修正**：`first_monday_after` 依 Europe/Athens 計算，要求起點完全相等。[parallel_shadow_v1.py:177](D:/XM/數據/parallel_shadow_v1.py:177)、[189](D:/XM/數據/parallel_shadow_v1.py:189)。 |
| 4. 研究副本移除交易能力 | **已修正**：diff 確認只差檔頭、7 個函式本體及 `__main__`；其餘逐行相同。7 個函式目前直接拋出例外，模擬路徑未呼叫它們。 |
| 5. 協定凍結、文件與單次執行 | **部分修正**：v5 已納入雜湊清單，登記 §13 明定覆蓋舊文；但單次 `evaluate` 與重試追蹤仍未落實。[parallel_shadow_v1.py:141](D:/XM/數據/parallel_shadow_v1.py:141)、[PARALLEL_SHADOW_REGISTRATION_V1.md:233](D:/XM/數據/PARALLEL_SHADOW_REGISTRATION_V1.md:233)。 |

必須修正的反面證據：

1. **guard 仍會在缺少核准檔或無效時間時放行。**  
   `protected_window()` 在核准檔不存在時回傳 `None`，`guard_outcomes()` 隨即返回；`forward_start_server="NaT"` 的比較也不會觸發拒絕。記憶體案例確認兩者均放行。帶 `+02:00` 的起點則拋出 `TypeError`，應統一驗證格式、時區及有限時間值。[parallel_shadow_v1.py:195](D:/XM/數據/parallel_shadow_v1.py:195)、[203](D:/XM/數據/parallel_shadow_v1.py:203)。  
   開發驗證例外應明確限制於允許的歷史期間，不能因核准檔消失而解除窗口保護。

2. **仍有可直接計算結果的未設防入口。**  
   `barrier_frame()` 直接產生模型機率；`gemini_account()`、`gemini_accounts()` 沒有 guard；`evaluate(gated=False)` 也略過時間檢查。[parallel_shadow_v1.py:279](D:/XM/數據/parallel_shadow_v1.py:279)、[373](D:/XM/數據/parallel_shadow_v1.py:373)、[444](D:/XM/數據/parallel_shadow_v1.py:444)、[593](D:/XM/數據/parallel_shadow_v1.py:593)。  
   使用有效的 2099 年未結束窗口與純合成 bars，直接呼叫 `gemini_account()` 已產出一筆 TP 交易。這證明入口缺口，沒有使用真實未來資料。

3. **FINAL_RUN 尚不足以證明評估的是成功完成的唯一正式產物。**  
   鎖檔在計算前建立，只保存 `run_out`、`started_utc`；沒有完成狀態、summary 或交易檔雜湊。[parallel_shadow_v1.py:533](D:/XM/數據/parallel_shadow_v1.py:533)。  
   `evaluate` 只核對來源路徑與 snapshot，隨後直接讀交易 CSV，因此交易檔變更、失敗執行留下的舊產物，均缺少完整性驗證；也沒有單次評估紀錄。[parallel_shadow_v1.py:599](D:/XM/數據/parallel_shadow_v1.py:599)、[614](D:/XM/數據/parallel_shadow_v1.py:614)。  
   應綁定成功完成的 run 與所有受評估產物，並保存評估及失敗重試紀錄。目前「先 commit 失效原因再刪鎖重試」只有文件規定。[GOLD_S4_PROTOCOL_V5.md:43](D:/XM/數據/GOLD_S4_PROTOCOL_V5.md:43)。

其他確認與測試：

- `validate_v4.json` 與 v3 的 **17 個頂層欄位完全一致**：35,847 根 bars、機率差 0、Gemini 106 筆。這是既有 JSON 比對，**本輪未重跑歷史驗證**。[validate_v4.json:7](D:/XM/數據/forward_reports/20261218_parallel_shadow_validation/validate_v4.json:7)。
- 指定 selftest 已實際執行，但於建立暫存目錄時失敗：`FileNotFoundError: No usable temporary directory found`，原因是唯讀沙箱。[parallel_shadow_v1.py:828](D:/XM/數據/parallel_shadow_v1.py:828)。另以記憶體替代暫存檔操作後，完整 selftest 輸出 `selftest OK`；不能將其列為原指令通過。
- 若上述缺口修正，且 freeze／核准均在 **2026-12-21 00:00 伺服器時間之前**完成，程式算出的起點為該時刻，截止為 **2027-06-21 00:00**。目前「窗口內只 snapshot、截止後才 run」的操作安排正確，但不足以抵銷程式入口缺口。

結論：FAIL；必須修正 guard 缺檔／NaT 放行、未設防計算入口，以及正式產物綁定、單次評估與失敗重試紀錄；freeze 前另須在可寫暫存環境跑完原始 selftest。
