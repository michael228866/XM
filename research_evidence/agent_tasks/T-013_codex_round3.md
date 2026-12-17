**結論：尚不同意標示為「審查通過，核准後即可手動執行」。可以保留在待人工區，但須註明以下缺口。** 本輪為最後一輪，不要求第 4 輪。

已核對 `5ed7e90..633ab4f`，worktree 乾淨。

| 第 2 輪要求 | 本輪判定 |
|---|---|
| 實際日／週／月末棒及下一段首棒，最低 5/5、5/5、3/3 | **部分完成**：列數與實際 bar 抽樣已改；週界仍用週一 key，尚未證明對應原生 W1。 |
| 四種 test 保存未定筆數 | **完成**：[run_slice 與四個呼叫點](D:/XM/數據_trainfix/gold_long_train_v2.py:187)。 |
| 報告揭露選擇規則、標籤、未定筆數及「仿原版閘門」 | **實質完成**：[report_md](D:/XM/數據_trainfix/gold_long_train_v2.py:319)。第 332 行仍殘留「通過原版閘門」，屬文字收尾問題。 |
| 最後 M1 比 end 早超過 3 天就中止 | **完成**：[尾端檢查](D:/XM/數據_trainfix/gold_long_train_v2.py:229)。反例確認超過 3 天停止，剛好 3 天放行。 |

**仍須處理的問題：**

1. **必修：BAT 無法完成它宣稱的封存流程。**

   [BAT 第 45 行](D:/XM/數據_trainfix/RUN_TRAINING_GOLD_LONG_V2.bat:45) 直接執行 finalize/register，但訓練程式只寫模型、候選表、metrics 與 report，沒有填寫 manifest 的資料來源、模型參數、搜尋空間及 registry 等必要資訊。[manifest 初始值](D:/XM/數據_trainfix/training_run_history.py:256) 仍是空值，會被[驗證器](D:/XM/數據_trainfix/training_run_history.py:485) 拒絕。

   另以合成搜尋結果直接送入 `validate_candidates()`，確認缺少 **11 個必要欄位**，包括 `candidate_id`、`fold`、`executable_trades`、`realized_wr`、`cost_stress_result`。

   [提案第 113 行](D:/XM/數據_trainfix/RETRAIN_PROPOSAL_GOLD_LONG_V2.md:113) 宣稱會完成封存，與程式不一致；第 114 行又把獨立審查排在 finalize 之後，與專案要求的順序相反。應先補齊保存資料及審查結果，再 finalize；BAT 也須檢查 finalize／validate 的失敗狀態，避免最後仍印出 `Done`。

2. **週界驗證不足，不能宣稱已驗證原生 W1 換棒。**

   [週 key](D:/XM/數據_trainfix/gold_long_train_v2.py:98) 固定以週一開始；既有[原生 W1 稽核紀錄](D:/XM/數據/research_evidence/gold_future_capture_protocol_adjudication_v1/prior_native_timeframe_audit.json:537) 則保存週日 `2026-08-30 00:00` 起棒。

   合成資料加入週日交易後，目前抽到：

   ```text
   week_last  = 2026-12-06 23:59
   week_first = 2026-12-07 00:00
   ```

   因此漏掉週五至週日的實際週切換。[現有測試](D:/XM/數據_trainfix/test_gold_long_train_v2.py:16) 本身也使用 `W-MON`，無法揭露這個差異。

   **反面證據也保留**：已保存的 153,140 根 M1 快照完全沒有週日 bar，所以不能斷言該快照已抽錯；在這種資料下，週一可能正好是換週後首根。仍缺完整請求期間的 M1／原生 W1 邊界對照。最小修正是依 `higher["Weekly"]` 的實際可用時間抽前後決策列，再補週日起棒測試。

3. **3 天是粗略防護，不能證明資料完整。**

   合成情境中，最後 bar 為 `12/24 20:58`、end 為 `12/28 00:00`，即使整段都是合法休市，也會中止；反之，end 為 `12/12`、資料停在 `12/09 00:00`，整整少 3 天仍放行。

   目前固定 end 為 `2026-12-12`，**尚未證明節假日誤中止會影響這次配置**。可保留此保守防護，但提案應明示它不是交易日曆或完整性驗證，也不檢查區間內缺洞。

**缺少的執行準備證據**是：符合封存 schema 的產物、完整 manifest、先審查再 finalize 的流程，以及原生 W1 邊界對照。這些缺口應記入 T-013 最終交接；不能用前述四項修正大致完成來代表整套入口已可執行。

本輪 **10 項不擬合模型的離線測試全部通過**。未執行第 11 項會擬合模型及寫檔的端對端測試，未連 MT5、未核對券商假日表、未修改檔案、未再委派。
