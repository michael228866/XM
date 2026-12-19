# 本機運行策略盤點（2026-12-20，以實際程序與載入的程式碼為準）

帳戶：XMGlobal-MT5 6，login 309448945，`trade_mode=0`（DEMO），餘額 1,781.01 USD，0 持倉。終端 `D:\XM2\terminal64.exe`。

## 程序與排程

| 名稱 | 類型 | 啟動 | 程式／SHA-256（前 12 碼） | 說明 |
|---|---|---|---|---|
| gemini.py | Demo 實盤下單（magic 20260514） | 2026-12-20 02:17（看門狗重啟；P0 修正於 00:51 部署） | gemini.py `56448ba11a3a` | Python 3.10 |
| codex.py --paper | Paper（不下單，magic 20260609） | 2026-12-15 12:14 | 載入時的 codex.py 為 P0 前版本（只差 live 模式日界）；logger `4d410c5d1934` | 四商品組合 |
| gemini_watchdog_v1.ps1 | Demo 維護 | 工作排程 `XM_gemini_demo_watchdog`（登入時 + 每 5 分鐘；IgnoreNew） | | 2026-12-20 02:17 後曾被外部 Ctrl+C 類訊號終止（0xC000013A），由健康檢查發現；已加 5 分鐘重複觸發 |
| CalendarCaptureV1（EA v1.02） | 資料收集，無交易函式 | 終端設定檔 chart05 | | 日曆、每分鐘點差、事件逐筆 tick |
| parallel_shadow_v1 monitor | S4 v5 監控 | 每日 18:30 | 凍結 | 只報資料健康，不算策略 |
| demo_data_health_v1 | 健康與資料品質 | 每日 09:00 | | 不輸出績效 |
| GOLD-Future-Holdout-Capture-v4 | S4 v4 擷取（已依 v5 終止） | 上次 2026-12-15，排程 Ready | | 未在執行 |

## gemini（Demo 實盤）

| 項目 | 實際設定（gemini.py） |
|---|---|
| 模型 | `gold_long_recent_candidate_xgb.json`，SHA-256 `2dc32e3b3c0e…a755f2`；以 2026-06-01 前資料擬合；原研究 promotion gate **FAIL**（validation 20 筆、test 15 筆） |
| 時間框架 | M1 決策（多時間框架特徵），每根 M1 收盤評分 |
| 方向 | 只做多（`long_binary`） |
| 進場 | buy_prob ≥ 0.65、RSI ≥ 22 且不在 35–45、允許小時 {0–4, 8, 9, 11, 12, 17–20, 22, 23}（伺服器時鐘）、週一至五、點差 ≤ min(45, 0.25×TP) 點、一次一筆 |
| 出場 | TP = max(1.3×ATR, 1.5)、SL = max(1.6×ATR, 0.6)，伺服器端掛單；90 分鐘逾時（P0 後正確計時） |
| 風險 | 0.5% 餘額／筆；Rolling PF（30 筆、至少 18、PF < 1.15 → ×0.5）；每日虧損 −5%（伺服器日）；虧損後 15 分鐘冷卻；最小手數 0.01、步進 0.001 |
| 實盤績效（magic 20260514，2026-05-15..12-04，含 RISK 0.02 時期） | 216 筆已平倉，勝率 57.4%，PF 0.921，淨 −159.23 USD，最大回撤 −447.42 USD |
| P0 部署後 | 0 筆（週末） |

## codex.py --paper（Codex Precious Portfolio v1）

`build_portfolio_configs()` → `four_metal_forward_paper_logger.build_configs()`；權重來自 `four_metal_main_promotion_plan.json`。

| 商品 | 權重 | 時框 | 模型（SHA-256 前 12 碼） | 方向 | 主要參數 |
|---|---:|---|---|---|---|
| GOLD# | 0.35 | M1 | `gold_short_recent_candidate_xgb.json`（`ddb8e0cac47e`） | **short（強制）** | 門檻 0.75、TP 1.3 / SL 1.6 ATR、持有 90、全天 |
| SILVER# | 0.25 | H1 | `silver_h1_regime_selected_xgb.json`（`84a2ed6d354c`） | long | 0.52、TP/SL 6/6 ATR、持有 336 |
| XPTUSD# | 0.20 | H4 | `xpt_h4_fold_coverage_xgb.json`（`c583c9947edd`） | long | 0.52、3.2/4.4 ATR、持有 96 |
| XPDUSD# | 0.20 | H12 | `xpd_h12_alternate_target_xgb.json`（`9615bbb8d273`） | long | 0.46、time_stop 14 |

風險：每訊號 2.8%（paper 只記 R）、每日 −5%、總持倉 ≤ 4、每商品 1。

**GOLD# 方向不一致（已確認）**：promotion plan 指定 `gold_barrier_final_xgb.json`、long；執行載入 short 模型並強制 short。git 中 logger 首次收錄（d741caf，2026-09-01）時就已是 short，找不到變更理由；short 模型自身研究 `promotion_pass=false`（test 36 筆，PF 0.82，PnL −36.2）。實際交易紀錄：最後一筆 long 開倉 2026-08-24，第一筆 short 2026-08-28。

Paper 績效（`codex_trade_log.csv`，action=close 的 reward_r）：

| 商品／方向 | 筆數 | 勝率 | PF | 淨 R | 最大回撤 R | 期間 |
|---|---:|---:|---:|---:|---:|---|
| GOLD# long（舊版） | 7 | 71.4% | 1.64 | +1.53 | −1.40 | 08-20..08-24 |
| GOLD# short | 62 | 46.8% | 0.62 | −16.32 | −19.92 | 08-28..12-18 |
| SILVER# long | 16 | 25.0% | 0.31 | −9.64 | −9.68 | 08-28..12-11 |
| XPDUSD# long | 6 | 16.7% | 0.20 | −2.99 | −2.83 | 09-02..12-02 |
| XPTUSD# long | 15 | 40.0% | 0.49 | −5.00 | −7.20 | 08-21..11-27 |
| 合計 | 106 | 42.5% | 0.55 | −32.42 | −39.21 | 08-20..12-18 |

R 是各筆直接加總，不是帳戶報酬；GOLD 列混了兩個版本。完整稽核：`agent_tasks/precious_metals_paper_audit_v1_codex.md`。

## 其他（已停止）

MT5 歷史中 2026 年的其他 magic（0、888888、999888、20260410、20260510–20260513）都在 2026-05-12 前結束，目前沒有程序使用。
