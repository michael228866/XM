已核對分支 `exp/e022`、HEAD `86969b6`，工作樹乾淨；E-041／E-042 登記的四個程式雜湊均符合目前檔案。**現況需要修正後再審。**

允許的 `selftest` 通過，但額外合成測試重現以下問題；未執行 `run()`、未計算真實資料報酬，也未讀取受限結果。

必須修正：

1. **限價成交當根可能使用成交前的高低點獲利。**  
   [exp_smc_structure_v1.py:237](/D:/XM/數據_e022/exp_smc_structure_v1.py:237) 將成交整根 M1 交給 `bracket()`。合成多單：限價 100、SL 99、TP 102；當根 O/H/L/C＝102/103/99.5/100，程式判 TP 102。但合法路徑可以是先漲到 103、再下跌成交，成交後完全未碰 TP。  
   必須事前固定成交當根的保守慣例：盤中成交當根可判 SL，但無法證明成交後觸及的 TP 不得計入；開盤已可成交者另行處理。

2. **成交首根停損忽略不利跳空。**  
   [exp_smc_structure_v1.py:73](/D:/XM/數據_e022/exp_smc_structure_v1.py:73) 在 `i == i0` 時強制回傳 SL，丟棄已算出的開盤成交價。合成測試：
   
   | 情境 | 目前出場價 | 登記要求 |
   |---|---:|---:|
   | 多單 SL 99、開盤 bid 95 | 99 | 95 |
   | 空單 SL 101、開盤 ask 105.121 | 101 | 105.121 |

   實際透過 `run_fvg()` 也重現：限價 100、開盤 95，仍記為進場 100／停損 99，少算跳空損失。

3. **H-027 依賴未來出場資料篩選早上的交易。**  
   [exp_smc_structure_v1.py:150](/D:/XM/數據_e022/exp_smc_structure_v1.py:150) 先確認當天有 20:00 後的 bar，才模擬整筆交易。合成交易本來已於 10:00 停損，單純刪掉未來的 20:00 bar，就從 `trade` 變成 `no_exit_bar_same_day`。`power_note` 已記錄有 **14 筆**因此排除。  
   這符合登記中的同日出場限制，但**登記本身仍含未來資料篩選**。應改為進場前已知且固定的交易日曆限制，或保留交易並明定缺少當日 timeout 報價時的出場與 swap；須在看報酬前補登記。

4. **mirror 並非登記要求的同一批成交點，價格也未切換買賣側。**  
   [exp_smc_structure_v1.py:207](/D:/XM/數據_e022/exp_smc_structure_v1.py:207) 重新執行自己的 `busy`，出場不同便改變後續樣本。合成測試原策略兩筆成交，mirror 為一筆成交、一筆 `busy`。  
   此外，直接把原多單 ask 成交價當鏡像空單 bid 賣價，或反過來使用，均給鏡像較有利的進場價。應由原策略固定成交清單產生配對診斷，轉換正確 bid／ask，保存逐筆對照；若鏡像交易重疊，須明示它是配對反事實診斷。

5. **FVG 就緒時間與掛單失效占用不精確。**  
   [exp_smc_structure_v1.py:214](/D:/XM/數據_e022/exp_smc_structure_v1.py:214) 用最後一根「有資料的 M1＋1 分鐘」代替 M15 收盤。合成刪除 09:31–09:44 後，09:30 M15 的就緒時間變成 **09:31，應為 09:45**，連帶提前掛單到期時間。  
   [exp_smc_structure_v1.py:227](/D:/XM/數據_e022/exp_smc_structure_v1.py:227) 又把未成交占用延長到失效後第一根報價，且 `<= busy` 會排除恰於失效時間就緒的新事件。應以固定 M15 收盤與實際失效時刻管理占用，區分盤中出場和開盤 timeout。

6. **壓力重跑放大了登記禁止放大的附加成本。**  
   [exp_smc_structure_v1.py:83](/D:/XM/數據_e022/exp_smc_structure_v1.py:83) 使用 `extra_cost * k_mult`。合成平價交易在 ×1.5 下扣 **0.1275**，登記要求仍扣 **0.085 USD/oz**。這項偏保守，但仍會改變事前判定。

7. **對照組只能提供診斷，尚不足以宣稱結構優勢。**  
   H-027 的 `plain_time_exit` 固定同批進場，能比較出場機制，無法排除進場方向本身的漂移；多空分列也不能單獨識別結構效果。H-028 須先修正 mirror 才能解讀。  
   登記另要求「結果只來自多單時限縮為漂移曝險」，但 [decide():279](/D:/XM/數據_e022/exp_smc_structure_v1.py:279)／報告沒有落實；合成僅有多單的摘要仍回傳 `supported`。應事前明定限縮標準，將「淨報酬支持」與「結構效果證據」分開表述。

已確認正確的部分：

- 亞洲區間與倫敦切塊、正常完整資料下的下一分鐘進場，符合登記；FVG ATR 的 `rolling(...).mean().shift(2)` 確實只使用到 `i−2`。
- 多單以 bid、空單以 ask 判斷 bracket，同 bar 雙觸及優先 SL；**已持倉後**的跳空停損正確。
- 開盤越過 TP 仍以 TP 出場，以及限價跳空仍以中點成交，均是已登記的不給正滑價假設，本身偏保守；問題在上述首根停損與成交前觸價。
- `nights()` 的週三跨週四為 3、週末照計符合登記；多單扣 swap、空單無收入。
- `boot(level=0.975)` 使用 **1.25／98.75 百分位**，符合兩項檢定的 Bonferroni 97.5% 雙尾 CI。`decide()` 的樣本門檻與判定順序也符合登記；`refuted` 只是事前分類，不能解讀為已統計證明負期望。

以下是可直接確定的局部 unified diff；**未套用、未驗證修改後版本**。成交當根慣例、H-027 缺報價政策及 mirror 配對仍須依上述要求補齊，這份差異尚不足以解除阻擋：

```diff
--- a/exp_smc_structure_v1.py
+++ b/exp_smc_structure_v1.py
@@
-            return (px if i > i0 else sl), i, "sl"
+            return px, i, "sl"
@@
-    usd = (exit_px - entry if side > 0 else entry - exit_px) - spec["extra_cost"] * k_mult
+    usd = (exit_px - entry if side > 0 else entry - exit_px) - spec["extra_cost"]
@@
-        t_ready = b.T[e.i_last] + np.timedelta64(1, "m")
+        t_ready = np.datetime64(e.t, "ns") + np.timedelta64(spec["fvg_bar_min"], "m")
@@
-            busy = b.T[min(i1, len(b.T) - 1)]
+            busy = t_ready + wait
```

本次僅確認程式機制與合成反例，未評估問題在真實資料上的損益影響。必修項目為上述 1–7。

結論：revise
