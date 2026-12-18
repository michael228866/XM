# gold_long_train_v2（研究用重訓，research_only）

證據等級：development (2026-06-01+ test period was already inspected; not untouched)

修正項目：no_row_shift, htf_close_time, live_executor_minutes, stress_plus_10_over_base

特徵與實盤路徑比對：hour_end 通過（100 列）、after_gap 通過（100 列）、day_last 通過（100 列）、day_first 通過（100 列）、week_last 通過（100 列）、week_first 通過（100 列）、month_last 通過（35 列）、month_first 通過（35 列）、any 通過（100 列）

選中：門檻 0.75、TP 0.9、SL 2.0、持有 90 分鐘、時段 current_all_weekdays（20 組符合仿原版資格）

選擇規則：legacy weighted score (gold_long_recent_walk_forward.score) kept to isolate the fixes; PnL/DD here are fixed-risk compounding on R, not the original dollar engine, so the legacy gate is legacy-style, not numerically comparable

標籤：label unchanged: bar-t close, 240 rows, TP1.8/SL1.2 whole-window barrier (not first touch); a proxy target, not the probability of the executed trade winning

結果未定（資料在出場前結束）而排除的交易：validation 0、test 0、test +10 點 0、現行模型 0／0

| 區段 | 筆數 | 筆／日 | 勝率 | PF | 平均 R | 最大回撤 |
|---|---:|---:|---:|---:|---:|---:|
| validation | 16 | 0.262 | 87.5% | 3.150 | +0.2688 | -1.4% |
| test（基準成本） | 28 | 0.144 | 67.9% | 0.950 | -0.0161 | -4.4% |
| test（基準 +10 點） | 28 | 0.144 | 67.9% | 0.950 | -0.0161 | -4.4% |

| 現行模型＋現行規則（test，基準成本） | 381 | 1.964 | 49.9% | 0.806 | -0.0970 | -49.0% |
| 現行模型＋現行規則（test，+10 點） | 377 | 1.943 | 48.8% | 0.773 | -0.1164 | -53.1% |

仿原版閘門（統計方式不同，數值不能和原報告直接比較；validation 符合、test ≥ 20 筆且符合、壓力 PnL > 0 且 PF ≥ 1.05）：未通過
提案閘門（RETRAIN_PROPOSAL_GOLD_LONG_V2.md）：未通過

通過仿原版閘門也只是開發證據；正式替換需要凍結後的新前推資料與使用者授權。
