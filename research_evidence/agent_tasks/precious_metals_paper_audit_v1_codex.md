**四個商品的整體判定均為「不一致」**：GOLD 的模型與方向直接違反 promotion plan；其餘三商品的主要參數相符，但特徵時間對齊與研究不同。歷史研究另有切分邊界洩漏、評估期選參及 PF 彙總問題。

全程唯讀，未修改檔案、連線 MT5、下單或啟停服務，未讀取指定禁區或 2026-12-21 起資料。已用 `Get-Process` 確認 PID 6448 為 Python，啟動時間是 **2026-12-15 12:14:00 台北時間**；命令列查詢遭拒，因此 `--paper` 身分依使用者提供資訊及 paper 紀錄核對。以下 SHA-256 是**目前磁碟檔案**，無法證明等於該 PID 記憶體內載入版本。

**一、設定與研究的對照**

`codex.py` 確實呼叫 logger 的 `build_configs()`，但 promotion plan **只覆寫 role、weight、status，沒有檢查或套用模型、方向與策略參數**。這使 GOLD 的矛盾不會被攔截。[codex.py:182–190](D:/XM/數據/codex.py:182)

| 商品 | 實際設定：threshold／edge；TP／SL ATR；max_hold | 方向、filter、exit_mode | 對照結果 |
|---|---|---|---|
| GOLD# | 0.75／0；1.3／1.6；90 根 M1 | short；無額外 RSI／趨勢 filter；`tp_sl` | **不一致**：plan 指定 `gold_barrier_final_xgb.json`、long，實際使用 short 模型 |
| SILVER# | 0.52／0；6／6；336 根 H1 | long；trend≥0、RSI 0–100、vola≤1、spread/ATR≤0.75；`tp_sl` | metadata 與研究參數相符；特徵與成本口徑不一致 |
| XPTUSD# | 0.52／0；3.2／4.4；96 根 H4 | long；`none`，趨勢／MACD any；`tp_sl` | metadata 與研究參數相符；特徵不一致 |
| XPDUSD# | 0.46／0；1.4／2.8；14 根 H12 | long；`low_vola`≤1.2；`time_stop`，不以 TP 出場 | metadata 與研究參數相符；特徵不一致 |

證據：[logger:215–262](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:215)、[SILVER metadata:15–28](D:/XM/數據/precious_metals_axis_research/silver_h1_regime_selected_xgb.metadata.json:15)、[XPT metadata:15–29](D:/XM/數據/precious_metals_axis_research/xpt_h4_fold_coverage_xgb.metadata.json:15)、[XPD metadata:9–24](D:/XM/數據/precious_metals_axis_research/xpd_h12_alternate_target_xgb.metadata.json:9)。SILVER 的來源研究參數見 [stable_selection:476–490](D:/XM/數據/precious_metals_axis_research/training_profile_stable_selection.json:476)。

**GOLD 何時、為何改成 short：**

- promotion plan 於 commit `21b6a26`，**2026-06-05 08:17:16 +0800** 收錄，指定 long 模型。[plan:13–25](D:/XM/數據/precious_metals_axis_research/four_metal_main_promotion_plan.json:13)
- `git log -p` 顯示 logger 於 commit `d741caf`，**2026-09-01 22:32:12 +0800** 首次收錄時，已指定 short 模型並強制 short；**沒有找到 long→short 的獨立變更提交或理由**。[logger:32–33](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:32)、[logger:227–230](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:227)
- 實際 CSV 最後一筆 long 開倉是 **8/24 18:20:02 UTC**，第一筆 short 開倉是 **8/28 14:31:03 UTC**。因此紀錄可將切換夾在兩者之間，無法確定修改時刻。[trade log:19](D:/XM/數據/codex_trade_log.csv:19)、[trade log:21](D:/XM/數據/codex_trade_log.csv:21)
- short 的依據是 8/25 產生的 `gold_short_recent_walk_forward.json`，但它明確標記 **`research_only`、`promotion_pass=false`**；test 36 筆、PF **0.820970**、PnL **−36.210217**。[研究結果:2–11](D:/XM/數據/gold_short_recent_walk_forward.json:2)、[test／gate:70–95](D:/XM/數據/gold_short_recent_walk_forward.json:70)

可重現 Git 查核：

```powershell
git log --before=2026-12-21 -p -- precious_metals_axis_research/four_metal_forward_paper_logger.py
git log --before=2026-12-21 --all -S gold_short_recent_candidate_xgb -- codex.py precious_metals_axis_research/four_metal_forward_paper_logger.py
```

**二、特徵、機率與時間語義**

**機率方向轉換一致。** GOLD 訓練將原標籤 `2` 轉成 binary positive class，研究再映射成 `[1-p, 0, p]`；Codex 的 `normalize_direction_probs()` 做相同轉換。其他三商品維持三類機率，`direction_from_probs()` 與研究模擬都比較 class 1／2 決定多空，沒有發現類別顛倒。[binary 訓練:139–145](D:/XM/數據/barrier_research_suite.py:139)、[研究映射:169–178](D:/XM/數據/barrier_research_suite.py:169)、[Codex 映射:199–207](D:/XM/數據/codex.py:199)、[方向判斷:411–422](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:411)

**特徵名稱與順序相符，但時間對齊不一致：**

- **GOLD：**研究將包含 TREND 在內的整組特徵再 `shift(1)`；paper 直接取最新已收盤 M1 的基礎特徵，沒有這一列位移。另外 RSI／比例公式的 epsilon 也有差異。[訓練特徵:113–145](D:/XM/數據/gold_recent_walk_forward.py:113)、[paper:330–346](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:330)
- **其餘三商品：**研究先位移各時間框架 TREND，再對**全部特徵**位移一個 base bar；paper 只位移非 TREND 特徵，TREND 另行現算。[研究:129–145](D:/XM/數據/precious_metals_axis_research/axis_timeframe_smoke.py:129)、[paper:371–382](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:371)
- `latest_trend()` 每個時間框架只抓最近 **80 根**，卻以 base bar 的開盤時間篩選。H4／H12 的 M1 等低週期資料可能已不涵蓋該時點，函式便回傳 **0.0**；這是資料不足的替代值，研究端沒有同樣規則。實際影響筆數尚未重建。[logger:313–327](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:313)

**伺服器時間確實被錯標成 UTC。** logger 直接用 `utc=True` 解析 bar epoch，再取 `.dt.hour`；CSV 研究則直接解析未附時區的日期時間。[logger:266–289](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:266)、[CSV loader:74–90](D:/XM/數據/precious_metals_axis_research/axis_symbol_smoke.py:74)

依本題指定的 Athens 時鐘前提，這些是伺服器小時，不能當真實 UTC 小時。12/15 的訊號就出現 `event_time=00:00:03Z`、`bar_time=01:59:00Z`，呈現冬季約兩小時差。[signal log:290420](D:/XM/數據/codex_signal_log.csv:290420)

但應區分：**訓練與 paper 若都使用同一伺服器鐘數值，不會僅因標籤寫 UTC 就自動產生兩小時的模型輸入差異**；真正錯誤是 UTC 解讀、時段／日界及跨來源對齊。GOLD short 所選時段是全天、週一至週五，Codex 的 filter 卻未實作這些 session 欄位。[short params:23–56](D:/XM/數據/gold_short_recent_walk_forward.json:23)、[paper filters:425–468](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:425)

**三、歷史回測與 paper 的主要問題**

| 項目 | 稽核結果與證據 |
|---|---|
| GOLD 訓練／測試切分 | validation 模型使用 4/1 前資料，test 模型使用 6/1 前資料，兩者均刪除尾端 240 列；選參使用 validation，沒有在該程式看到依 test 再選參。[切分:99–106](D:/XM/數據/gold_short_recent_walk_forward.py:99)、[選擇與 test:155–172](D:/XM/數據/gold_short_recent_walk_forward.py:155) |
| SILVER／XPT 標籤跨界 | 先在全序列建立未來 **240 根**標籤，再直接切相鄰 train／test，沒有邊界 purge；訓練尾端標籤會使用測試期價格。[標籤:44–59](D:/XM/數據/barrier_classifier_strategy.py:44)、[SILVER 切分:117–126](D:/XM/數據/precious_metals_axis_research/optimize_training_profiles_silver_xaueur.py:117)、[XPT 切分:196–209](D:/XM/數據/precious_metals_axis_research/optimize_xpt_xpd_extended_timeframes.py:196) |
| XPD 標籤跨界 | 選定標籤是未來第 **8 根 H12 close**；同樣先建標籤再直接切分，未 purge 這 8 根的結果期間。[標籤:120–145](D:/XM/數據/precious_metals_axis_research/xpd_alternate_target_exit.py:120)、[切分:345–359](D:/XM/數據/precious_metals_axis_research/xpd_alternate_target_exit.py:345) |
| 評估期選參 | 三個 axis 商品均使用評估 folds 的績效選策略／模型；這些是開發評估，不是獨立最終 OOS。[SILVER:432–479](D:/XM/數據/precious_metals_axis_research/optimize_training_profiles_silver_xaueur.py:432)、[XPT:222–270](D:/XM/數據/precious_metals_axis_research/refine_xpt_h4_fold_coverage.py:222)、[XPD:547–555](D:/XM/數據/precious_metals_axis_research/xpd_alternate_target_exit.py:547) |
| promotion folds | 未發現刪除不利 fold；但 promotion 改採較寬鬆門檻：PF≥1.10、最低 2 筆，沒有原本的 WR 條件。XPT 原 `strict_coverage_gate=false`，XPD 第一 fold 原 `fold_pass=false`，仍被新 gate 接納。缺乏結果前凍結證據，無法認定為事前標準。[新 gate:18–39](D:/XM/數據/precious_metals_axis_research/build_four_metal_main_promotion.py:18)、[XPT:98–102](D:/XM/數據/precious_metals_axis_research/xpt_h4_fold_coverage_xgb.metadata.json:98)、[XPD:40–50](D:/XM/數據/precious_metals_axis_research/xpd_h12_alternate_target_xgb.metadata.json:40) |
| PF／回撤彙總 | axis 報告 PF 是 **fold PF 的算術平均**，無虧損 fold 還以 999 代替；XPT 的 251.6502 因而不是 pooled PF。報告 DD 也是最差單一 fold，非連續組合回撤。[彙總:353–397](D:/XM/數據/precious_metals_axis_research/optimize_xpt_xpd_extended_timeframes.py:353) |

未發現上述特徵公式直接取未來 bar 作推論輸入；已確認的洩漏主要是**標籤跨 train／test 邊界**。這不等於已量化它對每份歷史績效的影響。

**成本與成交語義：**

- **GOLD short 研究：**固定 spread **30 points＝0.30 USD/oz**，通常另加 **5 points＝0.05**；stress 改為 **10 points＝0.10**。雖然下載了 SPREAD，該評估呼叫沒有傳入逐 bar spread。[固定 spread](D:/XM/數據/drl_trading_v2.py:17)、[額外成本](D:/XM/數據/barrier_final_train.py:41)、[評估呼叫](D:/XM/數據/gold_short_rule_research.py:48)、[stress](D:/XM/數據/gold_short_recent_walk_forward.py:170)
- **其他三商品：**研究使用 CSV SPREAD×point，promotion 宣稱採 **3 倍 spread**；point 預設 SILVER=0.001、XPT／XPD=0.01，除非設定環境變數才查 MT5。[point:35–56](D:/XM/數據/precious_metals_axis_research/cost_aware_xaueur_m5.py:35)、[倍數:72–76](D:/XM/數據/precious_metals_axis_research/readiness_silver_xaueur.py:72)
- **paper：**以已收盤 bar 的 close 作進出價，扣進場處理當下 tick 的 **一倍 spread**；沒有另外扣 swap、commission、slippage 或 **0.085 USD/oz**。研究鏈也未見獨立 0.085 成本項，不能將上述 0.05 說成 0.085。[報價](D:/XM/數據/precious_metals_axis_research/four_metal_forward_paper_logger.py:398)、[paper R](D:/XM/數據/codex.py:268)、[進場](D:/XM/數據/codex.py:349)
- SILVER 的 3x stress 還會改變 spread filter，會連交易集合一起改變；不是同一組 paper 交易只多扣成本。
- 這四條指定研究路徑與 paper 都主要採 **close 檢查出場**，沒有完整重播 intrabar HIGH／LOW first-touch；paper 的 SL 可以超過 −1R，例如實際紀錄 **−1.505376R**。[研究出場](D:/XM/數據/precious_metals_axis_research/optimize_xpt_xpd_extended_timeframes.py:287)、[paper 出場](D:/XM/數據/codex.py:276)、[實例](D:/XM/數據/codex_trade_log.csv:207)
- 單商品一倉的基本限制相符；paper 另限制全組合四倉。研究逐根走資料並在期末強制結算，paper 只處理最新 snapshot，漏過多根 bar 時也只將持倉計數加一，不能保證相同 timeout 路徑。[倉位限制](D:/XM/數據/codex.py:252)、[持倉更新](D:/XM/數據/codex.py:296)、[最新 bar 去重](D:/XM/數據/codex.py:785)、[研究期末結算](D:/XM/數據/precious_metals_axis_research/optimize_xpt_xpd_extended_timeframes.py:310)

**四、可比較績效表**

paper 僅取 `mode=paper`、`action=close` 的 `reward_r`，依 `event_time` 排序。勝率以 R>0 計；PF＝正 R 總和／負 R 絕對總和；最大回撤包含初始淨值 0。期間採**平倉 event_time UTC**，避免使用錯標的 bar 時間。

| 商品 | 模型檔／SHA-256 | 時框／方向 | 研究宣稱：期間；筆數；PF；淨 R | 評估期與訓練期重疊 | paper：筆數；勝率；PF；淨 R；最大回撤 R；期間 | 判定 |
|---|---|---|---|---|---|---|
| GOLD# | `gold_short_recent_candidate_xgb.json`<br>`ddb8e0cac47e7dd6586f2fc3d835d3ba81b32f24fa56cdc87f2b3ab2e8c47865` | M1／short | test 2026/06/01–08/25；36；0.8210；R 未保存，PnL −36.2102 | test：依程式否；validation 4–5 月：納入最終 test 模型訓練 | 69；49.28%；0.6729；−14.7877；20.0704；08/20–12/18 | 不一致 |
| SILVER# | `silver_h1_regime_selected_xgb.json`<br>`84a2ed6d354c06f577c9715e01fa2c3cdfa3d8356bc192cabcbe37996d761628` | H1／long | 2022/03/30–2026/05/14；64；**平均 PF 1.7901**；+17.3148R，3x spread | 最終模型全資料重訓涵蓋評估期；fold 模型另有標籤跨界 | 16；25.00%；0.3100；−9.6401；10.7134；08/28–12/11 | 不一致 |
| XPTUSD# | `xpt_h4_fold_coverage_xgb.json`<br>`c583c9947edd0cbfc7fd9c85dc96a2e1ed5a5dbcd9d0db53db861f8c42f4bf5b` | H4／long | 2023/12/14–2026/04/01；44；**平均 PF 251.6502**；+12.9730R，3x spread | 同上 | 15；40.00%；0.4855；−5.0009；7.1975；08/21–11/27 | 不一致 |
| XPDUSD# | `xpd_h12_alternate_target_xgb.json`<br>`9615bbb8d27344a7012fadec6aa5ede52ae1f80e0870834ff78b50e85624e65f` | H12／long | 2023/12/05–2025/12/02；27；**平均 PF 7.7228**；+9.2231R，3x spread | 同上，fold 標籤跨界為 8 根 | 6；16.67%；0.2045；−2.9914；3.6647；09/02–12/02 | 不一致 |
| 整體組合 | 四模型 | 混合 | 期間與指標口徑不同，不能直接合併成研究組合 PF | — | **106；42.45%；0.5538；−32.4201；39.2128；08/20–12/18** | 不一致 |

研究數字／期間來源：[GOLD](D:/XM/數據/gold_short_recent_walk_forward.json:5)、[SILVER](D:/XM/數據/precious_metals_axis_research/training_profile_stable_selection.json:476)、[XPT](D:/XM/數據/precious_metals_axis_research/xpt_h4_fold_coverage_xgb.metadata.json:32)、[XPD](D:/XM/數據/precious_metals_axis_research/xpd_h12_alternate_target_xgb.metadata.json:27)。最終全資料重訓來源：[SILVER:78–83](D:/XM/數據/precious_metals_axis_research/train_selected_profile_models.py:78)、[XPT:45–59](D:/XM/數據/precious_metals_axis_research/train_four_metal_paper_models.py:45)、[XPD:79–92](D:/XM/數據/precious_metals_axis_research/train_four_metal_paper_models.py:79)。

paper 統計來源是 [codex_trade_log.csv:2–215](D:/XM/數據/codex_trade_log.csv:2)，未發現重複平倉 trade_id。另須注意：

- GOLD 的 69 筆包含 **7 筆舊 long、62 筆 short**；short 單獨為 **−16.3150R、PF 0.6191**。全檔不能視為同一凍結版本。
- 組合 −32.4201R 是各筆交易 R 的直接加總，**不是帳戶報酬率或實際資金回撤**。
- 「最終模型訓練包含舊評估期」不代表歷史 fold 當時全是 in-sample；它表示歷史數字來自不同 fold 模型，不能直接當作目前單一模型的 OOS 成績。

**只看 12/15 啟動之後：**截至現有紀錄，只有 GOLD 平倉 **5 筆、勝率 60%、PF 1.2775、淨 +0.722646R、最大回撤 2.604288R**，期間為 **12/17 02:07:04–12/18 02:09:04 UTC**。其他三商品平倉均為 0，勝率及 PF 無法估計；不能將上表的 106 筆歸給 PID 6448。[五筆來源](D:/XM/數據/codex_trade_log.csv:207)

**最嚴重的三個問題與建議：**

1. **GOLD 執行錯誤研究線，且 short 自身 test 已 FAIL。**建議先明確凍結 paper 研究目的，將模型 hash、方向及完整參數納入設定一致性檢查；查清 short 替換決策紀錄。
2. **四商品特徵未達訓練／推論一致，axis folds 又缺標籤 purge。**建議建立同一決策時間的特徵 parity，修正完整 bar 可用時間與低週期資料覆蓋，按標籤成熟時間切分。
3. **研究證據強度被高估。**建議保留原失敗結果，將既有 folds 標為開發選參證據；以 pooled PF、連續回撤及完整成本重新報告，再於候選凍結後另收新 forward 證據。

本次完成原始碼／Git 稽核、參數比對、四模型雜湊及 CSV 統計，未重跑歷史回測；歷史績效受各問題影響的幅度、PID 實際載入 hash 與 short 替換原因仍無法判定。

結論：四商品目前都未達研究與 paper 完整一致，GOLD 更載入了與 promotion plan 相反且研究測試失敗的 short 模型，現有紀錄不足以支持組合有效性的宣稱。

