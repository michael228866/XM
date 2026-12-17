T-013 第 2 輪仍有必改項目；T-015 的重定價公式正確，「影響小」可保留為限定範圍的描述，但驗證與保存不足。

審查版本為 `5ed7e90`，已核對 `8dfb63a..5ed7e90` 差異。全程唯讀，未修改紀錄、未連 MT5、未啟動訓練或再委派。

**A. T-013：六項修正核對**

| 項目 | 判定 | 證據 |
|---|---|---|
| validation 截斷及未定交易計數 | **已修好** | [gold_long_train_v2.py:242](D:/XM/數據_trainfix/gold_long_train_v2.py:242) 使用 `TIME_DT < test_start` 的 `m1_val`，第 244 行確實傳給 `search()`；第 203–206 行排除非有限 R 並保存計數。 |
| parity 實際比較、最低列數、還原及週／月組 | **部分修好，仍有問題** | 第 66–86 行正確計算 `compared`、拒絕缺失／非有限差值，並以 `finally` 還原；第 228–233 行檢查最低列數。但邊界分組有下述問題。 |
| RISK 0.014 與統計不可比揭露 | **已修好，但報告揭露未完整** | 第 31 行已改為 `0.014`；第 279–281 行及提案第 33 行說明統計不可直接比較。產出的 `report.md` 仍未帶入這段說明。 |
| `label_note` | **已修好** | 第 282–283 行與提案第 36 行一致：240 列、整段視窗 barrier、非 first-touch，屬代理目標。 |
| `days_between` | **已修好** | 第 174–178 行使用秒數換算，拒絕零長度／倒置期間；半天及倒置反例驗證通過。 |
| unresolved | **未完全修好** | validation 與候選 test 基準有計數，但壓力與 incumbent 的計數仍被丟棄。 |

仍需處理的問題：

1. **parity 的最低列數沒有配合真實交易時段。**  
   [gold_long_train_v2.py:95](D:/XM/數據_trainfix/gold_long_train_v2.py:95) 將日界限定為 **23:59**，最低要求 5 列。既有真實快照有 **153,140 列、涵蓋 2026-07-13～12-15，23:59 列數為 0**；每日末棒主要是 23:58／23:57。此區間必定無法達標，不能靠降低門檻掩蓋，應改用實際日界前後的有效 bar。

   可重現，在主 repo 執行：

   ```powershell
   @'
   import pandas as pd
   f = pd.read_csv("forward_reports/20261217_125452_t005_gemini_shift_null_v22/m1_bars.csv")
   t = pd.to_datetime(f.TIME_DT, utc=True)
   print(len(t), t.min(), t.max(), ((t.dt.hour == 23) & (t.dt.minute == 59)).sum())
   '@ | .venv/Scripts/python.exe -B -
   ```

   這不能證明完整訓練區間也完全沒有 23:59，但已反證目前門檻具有普遍合理性。

2. **週／月分組尚未充分驗證換棒。**  
   [gold_long_train_v2.py:96](D:/XM/數據_trainfix/gold_long_train_v2.py:96) 的 `week_end` 實際是「下一列相隔超過 24 小時」，會包含非週界長缺口；`month_end` 選的是換月前最後一列。兩者都未強制抽到**換界後第一個決策點**。應依 Weekly／Monthly 的可用時間，明確驗證切換前後；目前只能說增加分組，不能說週／月換棒已驗證。

3. **未定交易仍被部分隱藏。**  
   [gold_long_train_v2.py:255](D:/XM/數據_trainfix/gold_long_train_v2.py:255) 用 `_` 丟掉壓力計數，第 267–269 行取 `[0]` 丟掉 incumbent 兩種成本的計數。這與提案第 31 行「排除並計數，不隱藏」不一致。應分別保存四種 test 情境的計數，並在報告呈現。

4. **報告仍稱「原版閘門」，沒有呈現不可比限制。**  
   [gold_long_train_v2.py:296](D:/XM/數據_trainfix/gold_long_train_v2.py:296) 的 `report_md()` 未輸出 `selection_rule`、`label_note` 或未定筆數，第 315 行仍寫「原版閘門」。提案已承認只能稱「仿原版閘門」，產出報告應一致。

validation 尾端不足現在會成為未定交易並排除，**沒有再讀取 test 價格**；這項截斷本身正確。但 [shadow_replay_v1.py:93](D:/XM/數據_trainfix/shadow_replay_v1.py:93) 只檢查起點前歷史量，未檢查請求區間尾端覆蓋。若資料提早中斷，仍可能以完整期間天數計算頻率。應區分「預期的交界截尾」與「非預期缺資料」。

**B. T-015：公式通過，結論須限縮**

- **出場索引正確。** [strategy_lab_v1.py:63](D:/XM/數據/strategy_lab_v1.py:63) 定義 `after=k+1`，因此 `i+after-1` 正是出場價格列。
- **進場價與 SL 距離一致。** [h1c_gap_fill_check_v1.py:24](D:/XM/數據/h1c_gap_fill_check_v1.py:24) 的 `OPEN + SPREAD*ppp` 與 `first_touch()` 的 long ask 相同；`ATR*spec["sl"]` 也相同。root 與 frozen 的 `strategy_lab_v1.py` SHA-256 一致。
- **`r==-1.0` 沒有漏掉同 bar TP／SL。** `first_touch()` 先判 SL，同 bar 雙觸及會回傳 −1，會進入重定價。timeout 則按最後一根 CLOSE 計價；若其 OPEN 已穿 SL，在有效 OHLC 下早已被判為 SL，因此不需另外重定價 timeout。
- 合成反例驗證通過：同 bar 雙觸及且跳空時，原 −1R 正確改為 **−2.0667R**；一般 timeout 維持原值。

保存的結果支持：開發期差值 **−0.0008R**、前推期 **0R**，均低於事前門檻 0.02R。前推原始統計也和 [既有前推報告](D:/XM/數據/forward_reports/20261217_153902_h1_C_forward/summary.json) 一致：43 筆、−0.163R、PF 0.774。

仍有三項缺口：

1. **前置檢查沒有控制結論。** [h1c_gap_fill_check_v1.py:82](D:/XM/數據/h1c_gap_fill_check_v1.py:82) 只記錄 `dev_reproduced`，即使為 false，第 85 行仍可判「影響小」；也未程式化比對前推報告。應在不符時停止結論。
2. **空資料可能誤判。** 第 84 行略過 `None`，兩段都無交易時 `all([])` 仍為 true。判定前須確認兩段均有有效結果，並用未四捨五入差值比較。
3. **缺逐筆證據。** 輸出目錄只有 summary，沒有兩筆跳空的進場／出場時間、價格、ATR、原始及修正 R，無法從保存資料獨立重算。另應補占比：開發期 **2/160＝1.25% 的 SL，或 2/268＝0.75% 的全部交易**；前推為 0。

[AGENT_TASKS.md:587](D:/XM/數據/AGENT_TASKS.md:587) 建議改為：

> 在本次兩段既定交易集合中，僅將 SL 出場 bar 開盤已穿越停損價的成交重定價，平均 R 變化均低於事前門檻。此結論不涵蓋一般滑價、tick 點差、TP 跳空或其他策略，也不代表 H1 C 已具經濟可行性。

本輪已執行 **9 項離線測試，全部通過**，另驗證 parity 例外還原及上述合成反例。未執行會寫檔、擬合模型的第 10 項端對端測試；未重抓真實資料或重跑研究。
