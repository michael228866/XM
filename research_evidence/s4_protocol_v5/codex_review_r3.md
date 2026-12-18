審查固定為 `6e94e53`，已讀取指定 `git show`、差異及前兩輪紀錄。**仍有兩條具體繞過路徑，目前不宜 freeze、建立核准檔或啟動窗口。**

| 第 2 輪項目 | 本輪確認 |
|---|---|
| 缺檔／NaT／帶時區／早於下限時保持關閉 | **已修正**。原碼及記憶體測試均確認拒絕受保護期間計算。見 `parallel_shadow_v1.py:202–230`。 |
| 所有計算入口把關 | **部分修正**。`barrier_frame`、`gemini_account`、`evaluate(gated=False)` 已增加 guard，但交易實際使用期間仍有缺口，詳見第 1 項。 |
| completed＋輸出雜湊、單次評估、已 commit 的失敗紀錄 | **預設 gated 路徑已實作**，見 `parallel_shadow_v1.py:602–635`、`:651–666`；但 `gated=False` 仍可略過正式產物與單次評估限制。 |

必須修正：

1. **`gemini_account()` 只檢查訊號時間，仍能計算窗口內出場與損益。**  
   guard 使用首末 `bar_time`，但實際出場會讀取後續最多 400 根 M1。[parallel_shadow_v1.py:400](/D:/XM/數據/parallel_shadow_v1.py:400)、[parallel_shadow_v1.py:453](/D:/XM/數據/parallel_shadow_v1.py:453)。

   純合成案例：訊號為伺服器時間 `2026-12-20 23:59`，guard 的結束恰為保護下限，因此放行；後續卻產出 `2026-12-21 00:28` 的 SL、`pnl=-49.8101896552`、`status=closed`。案例在**缺少核准檔**時仍成立。這證明程式路徑缺口，未使用真實窗口資料。

   **修正：**依實際可能讀取的行情／出場期間把關；跨保護下限的後續 bars 不得在截止前參與計算。

2. **`evaluate(gated=False)` 可評估非正式產物並重複評估。**  
   completed、來源路徑、輸出雜湊及 `EVALUATED` 檢查全部位於 `if gated` 內。[parallel_shadow_v1.py:644](/D:/XM/數據/parallel_shadow_v1.py:644)、[parallel_shadow_v1.py:645](/D:/XM/數據/parallel_shadow_v1.py:645)、[parallel_shadow_v1.py:675](/D:/XM/數據/parallel_shadow_v1.py:675)。

   記憶體測試模擬時鐘已過合法截止：提供未登記來源摘要、讓 `FINAL_RUN` 不存在且 `EVALUATED` 已存在，呼叫仍進入交易 CSV 讀取。時間 guard 無法保證評估來源唯一。

   **修正：**涉及受保護期間的評估，無論 `gated` 值均須驗證唯一 completed 產物及單次評估；非 gated 路徑僅允許開發期間。

驗證結果：

- 指定原指令已執行，因唯讀沙箱無法建立暫存目錄而失敗：`FileNotFoundError: No usable temporary directory found`。
- 從 `git show 6e94e53:parallel_shadow_v1.py` 載入程式，以記憶體替代暫存檔案操作後，完整 selftest 輸出 **`selftest OK`**。此結果不等同原指令通過。
- 唯一起點計算確認：若凍結與核准均在 `2026-12-21 00:00` 伺服器時間前完成，起點為該時刻，截止為 `2027-06-21 00:00`。[parallel_shadow_v1.py:179](/D:/XM/數據/parallel_shadow_v1.py:179)、[parallel_shadow_v1.py:191](/D:/XM/數據/parallel_shadow_v1.py:191)。
- `snapshot` 靜態路徑未發現策略計算；本輪未連線 MT5、未讀受保護資料、未改檔或再委派。

結論：FAIL；必須修正 Gemini 跨保護下限的出場計算，以及非 gated 評估略過正式產物與單次限制；freeze 前須在可寫暫存環境跑通原始 selftest。
