# XM V3 — Forward Trading Edge Diagnosis

本報告使用已封存V2的同一批Forward交易，不增加樣本、不訓練／回測／搜尋。所有金額為未驗證帳戶幣別的檔案記錄單位。

**Confirmed = 可由保留記錄核對；Supported Hypothesis = 有資料支持但未證實的假說；Insufficient Evidence = 不足以歸因或驗證。**

## 身分、版本與成本證據

```json
{
  "n_trades": 126,
  "account_verified_n": 0,
  "currency_recorded_n": 0,
  "model_version_verified_n": 0,
  "threshold_070_verified_n": 0,
  "threshold_075_verified_n": 0,
  "score_linked_n": 101,
  "initial_risk_valid_n": 0,
  "explicit_cost_fields_complete_deal_n": 252,
  "broker_cost_completeness_verified_n": 0,
  "limitation": "Field presence and mathematically balanced positions are not external broker/account verification."
}
```

- **Confirmed**：封存 manifest 的資料擷取帳戶情境與 seal 相符，但不是逐筆 Forward 成交身分證明。 N=1；來源=account_context_manifest。不得將此擷取情境套用到126筆交易；Demo trade_mode亦未在broker_info中記錄。

```json
{
  "observed_broker_info": {
    "login": 309448945,
    "server": "XMGlobal-MT5 6",
    "currency": "USD"
  },
  "retrieved_at_utc": "2026-09-03T04:46:26.033026Z",
  "trade_identity_coverage_added": 0
}
```

- **Confirmed**：歷史封存成交與V2相同Deal ID的成本／數量欄位可逐筆核對。 N=190；來源=archived_forward_deals。重複封存不是獨立broker statement，不能證明費用完整或交易帳戶。

```json
{
  "matched_deals": 190,
  "equal_cost_volume_deals": 190,
  "rejected": []
}
```

- **Confirmed**：已保留runtime紀錄供核對；僅PID、路徑或模型檔名不足以證明歷史逐筆設定。 N=82；來源=evidence/009_gemini_launcher.log。不由啟動日期或交易結果反推門檻。
- **Confirmed**：已保留runtime紀錄供核對；僅PID、路徑或模型檔名不足以證明歷史逐筆設定。 N=2109；來源=evidence/010_gemini_stdout.log。不由啟動日期或交易結果反推門檻。
- **Insufficient Evidence**：檢查既有工作簿表頭，未形成與本批Deal/Position的可信關聯。 N=0；來源=evidence/011_Trading_Records.xlsx。沒有逐筆ID／帳戶綁定時，不能依Symbol或Profit($)認定來源或Currency。

```json
{
  "header_excerpt": [
    "Time",
    "Symbol",
    "Action",
    "Lots",
    "Price",
    "SL",
    "TP",
    "Comment",
    "Profit ($)",
    "2026-03-09 09:14:14",
    "GOLD#",
    "SELL"
  ]
}
```

- **Insufficient Evidence**：檢查既有工作簿表頭，未形成與本批Deal/Position的可信關聯。 N=0；來源=evidence/012_V8_Trading_Records.xlsx。沒有逐筆ID／帳戶綁定時，不能依Symbol或Profit($)認定來源或Currency。

```json
{
  "header_excerpt": [
    "Time",
    "Symbol",
    "Action",
    "Lots",
    "Price",
    "SL",
    "TP",
    "Profit ($)",
    "Comment",
    "2026-03-26 17:00:02",
    "GOLD#",
    "SELL"
  ]
}
```


### Git設定差異（Confirmed：僅來源歷史；成交歸屬Unknown）

| revision | MODEL_FILE | CONF_THRESHOLD | USE_META_OVERLAY | TP_ATR_MULT | SL_ATR_MULT | MAX_HOLD_MINUTES | RISK_PER_TRADE | fee_getattr_defaults | trade_assignment |
|---|---|---|---|---|---|---|---|---|---|
| 0e6423d | gold_barrier_final_xgb.json | 0.525000 | True | 1.100000 | 2.000000 | 180 | 0.028000 | [] | Unknown |
| 152b05a | gold_barrier_final_xgb.json | 0.525000 | True | 1.300000 | 2.000000 | 180 | 0.028000 | [''] | Unknown |
| d741caf | gold_long_recent_candidate_xgb.json | 0.750000 | False | 1.300000 | 1.600000 | 90 | 0.014000 | ['', 0.0] | Unknown |
| 003c2ff | gold_long_recent_candidate_xgb.json | 0.700000 | False | 1.300000 | 1.600000 | 90 | 0.014000 | ['', 0.0] | Unknown |


Git來源內容只列於source_versions.csv，不能視為runtime部署證明。費用欄全為0的外部原因仍Unknown；舊來源的getattr預設0只證明可能的記錄機制。

### V2記錄內完整性（Confirmed）

```json
{
  "input_deal_rows": 252,
  "unique_deal_ids_by_scope": 252,
  "duplicate_deals": 0,
  "conflicting_cost_duplicates": 0,
  "invalid_numeric_rows": 0,
  "positions": 126,
  "entry_types": {
    "0": 126,
    "1": 126
  },
  "strict_states": {
    "Unknown": 126
  },
  "recorded_accounting_states": {
    "complete": 126
  },
  "issue_counts": {
    "account_scope_unknown": 126,
    "currency_missing": 126
  },
  "raw_unique_sums": {
    "profit": "44.37",
    "commission": "0.0",
    "swap": "0.0",
    "fee": "0.0"
  },
  "raw_unique_net": "44.37",
  "ledger_observed_net": 44.37,
  "reconciliation_difference": "0.00",
  "known_model_versions": 0,
  "unknown_model_versions": 126,
  "score_linked_positions": 101,
  "all_explicit_costs_recorded_zero": true,
  "deal_time_bounds": {
    "UTC": {
      "first": "2026-05-15T08:26:00+00:00",
      "last": "2026-10-26T01:25:26+00:00",
      "rows": 252
    }
  },
  "signal_time_bounds": {
    "recorded_clock_unknown_timezone": {
      "first": "2026-05-18T11:06:00",
      "last": "2026-06-06T03:58:00",
      "rows": 14228
    },
    "UTC": {
      "first": "2026-06-08T00:37:00+00:00",
      "last": "2026-10-27T00:49:00+00:00",
      "rows": 67789
    }
  },
  "claim": "File-internal reconciliation only; not broker statement or account completeness certification"
}
```

## recorded_clock_unknown_timezone

**Confirmed（記錄內描述；版本與幣別未驗證）**

| n | n_wins | n_losses | gross_profit | gross_loss | net_pnl | net_pf | win_rate | break_even_win_rate | wr_minus_break_even | average_win | average_loss | payoff_ratio | net_expectancy_per_trade |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0.000000 | -0.000000 | 0.000000 | Unknown / N/A | Unknown / N/A | Unknown / N/A | Unknown / N/A | Unknown / N/A | Unknown / N/A | Unknown / N/A | Unknown / N/A |

記錄內Commission／Swap／Fee合計=0.0，占正broker profit比=None；完整外部成本未驗證。

已實現現金回撤=None（cash events N=None）；最大連敗=None；記錄交易/日=None。

完整觀測窗=22.0日；有出場紀錄=0日。無紀錄日不等於已確認未交易。Mean-R=None，N=0。

### 虧損集中度（Confirmed）

| top_k | n_losses_in_slice | n_all_losses | loss_amount | share_of_gross_loss |
|---|---|---|---|---|
| 1 | 0 | 0 | -0.000000 | Unknown / N/A |
| 3 | 0 | 0 | -0.000000 | Unknown / N/A |
| 5 | 0 | 0 | -0.000000 | Unknown / N/A |
| 10 | 0 | 0 | -0.000000 | Unknown / N/A |

### 持倉關係（非因果）

```json
{
  "n": 0,
  "pearson_duration_pnl": null,
  "spearman_duration_pnl": null,
  "pearson_duration_pnl_per_lot": null,
  "label": "Insufficient Evidence",
  "limitation": "Association only: outcome/TP/SL determines duration; volume, unversioned models and recorded-clock uncertainty confound it. Per-lot PnL is not R."
}
```

| group | n | net_pnl | net_pf | win_rate |
|---|---|---|---|---|

### 週區塊Bootstrap與限制

```json
{
  "n_trades": 0,
  "calendar_week_blocks": 4,
  "active_week_blocks": 0,
  "repetitions": 2000,
  "seed": 42,
  "empty_resamples": 2000,
  "mean_pnl_95_interval": [
    null,
    null
  ],
  "win_rate_95_interval": [
    null,
    null
  ],
  "pf_95_interval": [
    null,
    null
  ],
  "pf_infinite_resamples": 0,
  "valid_mean_resamples": 0,
  "valid_pf_resamples": 0,
  "label": "Insufficient Evidence",
  "method": "Fixed ISO-calendar-week clusters; draw the same number of weeks with replacement, keeping all trades within each sampled week, including empty observed weeks",
  "limitations": [
    "Within-week dependence is retained; cross-week dependence/regime ordering is not.",
    "Partial boundary weeks are retained; sparse/zero-record weeks are not verified inactivity.",
    "Percentile intervals use nearest order statistics, are descriptive, and are not untouched OOS or proof of alpha.",
    "Unknown accounts, model mixtures and missing costs remain unresolved; empty resamples are excluded and counted.",
    "Infinite PF bounds are null with infinite-resample counts, never silently changed to a finite value."
  ]
}
```

### 月份／Session／分數帶

| group | n | net_pnl | net_pf | win_rate | statistical_assessment |
|---|---|---|---|---|---|

| group | n | net_pnl | net_pf | payoff_ratio | statistical_assessment |
|---|---|---|---|---|---|

Session跨月結果見session_months.csv。月份較佳不代表穩定或可增設過濾條件。

| group | n | net_pnl | net_pf | version_verified_n | label |
|---|---|---|---|---|---|
| below_0.70 | 0 | 0.000000 | Unknown / N/A | 0 | Insufficient Evidence |
| 0.70_to_below_0.75 | 0 | 0.000000 | Unknown / N/A | 0 | Insufficient Evidence |
| 0.75_to_1.00 | 0 | 0.000000 | Unknown / N/A | 0 | Insufficient Evidence |
| Unknown | 0 | 0.000000 | Unknown / N/A | 0 | Insufficient Evidence |

出場分類={}；只證明記錄reason，不以持倉分鐘反推Timeout。

## UTC

**Confirmed（記錄內描述；版本與幣別未驗證）**

| n | n_wins | n_losses | gross_profit | gross_loss | net_pnl | net_pf | win_rate | break_even_win_rate | wr_minus_break_even | average_win | average_loss | payoff_ratio | net_expectancy_per_trade |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 89 | 49 | 40 | 712.680000 | 828.330000 | -115.650000 | 0.860382 | 0.550562 | 0.587422 | -0.036861 | 14.544490 | -20.708250 | 0.702352 | -1.299438 |

記錄內Commission／Swap／Fee合計=0.0，占正broker profit比=0.0；完整外部成本未驗證。

已實現現金回撤=-200.07（cash events N=178）；最大連敗=5；記錄交易/日=0.6312056737588653。

完整觀測窗=141.0日；有出場紀錄=24日。無紀錄日不等於已確認未交易。Mean-R=None，N=0。

### 虧損集中度（Confirmed）

| top_k | n_losses_in_slice | n_all_losses | loss_amount | share_of_gross_loss |
|---|---|---|---|---|
| 1 | 1 | 40 | 36.400000 | 0.043944 |
| 3 | 3 | 40 | 107.630000 | 0.129936 |
| 5 | 5 | 40 | 175.430000 | 0.211788 |
| 10 | 10 | 40 | 335.930000 | 0.405551 |

### 持倉關係（非因果）

```json
{
  "n": 89,
  "pearson_duration_pnl": 0.31092589592868203,
  "spearman_duration_pnl": 0.1906338714983087,
  "pearson_duration_pnl_per_lot": 0.19065841874085687,
  "label": "Supported Hypothesis",
  "limitation": "Association only: outcome/TP/SL determines duration; volume, unversioned models and recorded-clock uncertainty confound it. Per-lot PnL is not R."
}
```

| group | n | net_pnl | net_pf | win_rate |
|---|---|---|---|---|
| 00_up_to_15m | 76 | -165.400000 | 0.769448 | 0.539474 |
| 01_15_to_60m | 10 | -45.830000 | 0.586819 | 0.500000 |
| 02_60_to_90m | 3 | 95.580000 | Unknown / N/A | 1.000000 |

### 週區塊Bootstrap與限制

```json
{
  "n_trades": 89,
  "calendar_week_blocks": 21,
  "active_week_blocks": 12,
  "repetitions": 2000,
  "seed": 42,
  "empty_resamples": 0,
  "mean_pnl_95_interval": [
    -4.841694915254238,
    1.9649019607843137
  ],
  "win_rate_95_interval": [
    0.4745762711864407,
    0.6470588235294118
  ],
  "pf_95_interval": [
    0.5899361530370116,
    1.2755627176794717
  ],
  "pf_infinite_resamples": 0,
  "valid_mean_resamples": 2000,
  "valid_pf_resamples": 2000,
  "label": "Supported Hypothesis",
  "method": "Fixed ISO-calendar-week clusters; draw the same number of weeks with replacement, keeping all trades within each sampled week, including empty observed weeks",
  "limitations": [
    "Within-week dependence is retained; cross-week dependence/regime ordering is not.",
    "Partial boundary weeks are retained; sparse/zero-record weeks are not verified inactivity.",
    "Percentile intervals use nearest order statistics, are descriptive, and are not untouched OOS or proof of alpha.",
    "Unknown accounts, model mixtures and missing costs remain unresolved; empty resamples are excluded and counted.",
    "Infinite PF bounds are null with infinite-resample counts, never silently changed to a finite value."
  ]
}
```

### 月份／Session／分數帶

| group | n | net_pnl | net_pf | win_rate | statistical_assessment |
|---|---|---|---|---|---|
| 2026-06 | 45 | -108.860000 | 0.811856 | 0.533333 | Descriptive only |
| 2026-07 | 10 | 9.110000 | 1.120886 | 0.700000 | Insufficient Evidence |
| 2026-08 | 1 | 8.030000 | Unknown / N/A | 1.000000 | Insufficient Evidence |
| 2026-09 | 3 | 5.160000 | 1.523327 | 0.666667 | Insufficient Evidence |
| 2026-10 | 30 | -29.090000 | 0.823172 | 0.500000 | Descriptive only |

| group | n | net_pnl | net_pf | payoff_ratio | statistical_assessment |
|---|---|---|---|---|---|
| recorded_UTC_00_08 | 33 | -45.850000 | 0.829211 | 0.610998 | Descriptive only |
| recorded_UTC_08_16 | 20 | -3.750000 | 0.974341 | 0.974341 | Descriptive only |
| recorded_UTC_16_24 | 36 | -66.050000 | 0.840351 | 0.672281 | Descriptive only |

Session跨月結果見session_months.csv。月份較佳不代表穩定或可增設過濾條件。

| group | n | net_pnl | net_pf | version_verified_n | label |
|---|---|---|---|---|---|
| below_0.70 | 83 | -164.460000 | 0.799064 | 0 | Insufficient Evidence |
| 0.70_to_below_0.75 | 0 | 0.000000 | Unknown / N/A | 0 | Insufficient Evidence |
| 0.75_to_1.00 | 5 | 23.890000 | 3.422921 | 0 | Insufficient Evidence |
| Unknown | 1 | 24.920000 | Unknown / N/A | 0 | Insufficient Evidence |

出場分類={"SL": 50, "TP": 76}；只證明記錄reason，不以持倉分鐘反推Timeout。

## 假設成本敏感度（與實際記錄分開）

0為記錄基準；其他情境是每筆完整平倉額外扣固定檔案單位，並非估計broker費用，不重複扣spread，也不改交易路徑。

| cohort | scenario | additional_cost_per_closed_trade | n | net_pnl | net_pf | net_expectancy_per_trade |
|---|---|---|---|---|---|---|
| recorded_clock_unknown_timezone | recorded_baseline | 0.000000 | 0 | 0.000000 | Unknown / N/A | Unknown / N/A |
| recorded_clock_unknown_timezone | hypothetical_additional_cost | 0.100000 | 0 | 0.000000 | Unknown / N/A | Unknown / N/A |
| recorded_clock_unknown_timezone | hypothetical_additional_cost | 0.250000 | 0 | 0.000000 | Unknown / N/A | Unknown / N/A |
| recorded_clock_unknown_timezone | hypothetical_additional_cost | 0.500000 | 0 | 0.000000 | Unknown / N/A | Unknown / N/A |
| recorded_clock_unknown_timezone | hypothetical_additional_cost | 1.000000 | 0 | 0.000000 | Unknown / N/A | Unknown / N/A |
| recorded_clock_unknown_timezone | hypothetical_additional_cost | 2.000000 | 0 | 0.000000 | Unknown / N/A | Unknown / N/A |
| UTC | recorded_baseline | 0.000000 | 89 | -115.650000 | 0.860382 | -1.299438 |
| UTC | hypothetical_additional_cost | 0.100000 | 89 | -124.550000 | 0.850360 | -1.399438 |
| UTC | hypothetical_additional_cost | 0.250000 | 89 | -137.900000 | 0.835506 | -1.549438 |
| UTC | hypothetical_additional_cost | 0.500000 | 89 | -160.150000 | 0.811217 | -1.799438 |
| UTC | hypothetical_additional_cost | 1.000000 | 89 | -204.650000 | 0.764318 | -2.299438 |
| UTC | hypothetical_additional_cost | 2.000000 | 89 | -293.650000 | 0.676714 | -3.299438 |

## 頻率限制層

```json
[
  {
    "time_basis": "recorded_clock_unknown_timezone",
    "n_signal_rows": 14228,
    "statuses": {
      "not_valid": 14196,
      "order_opened": 25,
      "spread_too_wide": 7
    },
    "not_valid_reasons_overlapping": {
      "Unknown_reason": 14196
    },
    "invalid_timestamp_rows": 0,
    "n_not_valid_with_reason": 0,
    "label": "Confirmed",
    "causal_attribution": "Insufficient Evidence",
    "limitation": "Rows are not independent episodes/trades. entry_mode can overlap Session/RSI and threshold definitions are unversioned; gate ordering/counterfactual recovery is not reconstructed."
  },
  {
    "time_basis": "UTC",
    "n_signal_rows": 67789,
    "statuses": {
      "not_valid": 67691,
      "order_opened": 88,
      "order_failed": 1,
      "daily_loss_guard": 4,
      "lot_below_minimum": 5
    },
    "not_valid_reasons_overlapping": {
      "entry_mode": 67428,
      "rsi_range": 13775,
      "buy_below_sell": 9097,
      "position_limit": 8,
      "session": 32090,
      "rsi_floor": 3172,
      "second_position_quality": 111,
      "losing_position_block": 217,
      "max_positions": 176
    },
    "invalid_timestamp_rows": 0,
    "n_not_valid_with_reason": 67691,
    "label": "Confirmed",
    "causal_attribution": "Insufficient Evidence",
    "limitation": "Rows are not independent episodes/trades. entry_mode can overlap Session/RSI and threshold definitions are unversioned; gate ordering/counterfactual recovery is not reconstructed."
  }
]
```

**Insufficient Evidence**：訊號列不是獨立事件。entry_mode與Session等條件重疊且版本未知，只能確認記錄在哪些狀態停止，不能算出放寬後可新增多少交易。

## 最有證據的前三項問題

1. **Confirmed** — UTC段記錄勝率55.06%、損益兩平勝率58.74%；平均獲利14.5445、平均虧損絕對值20.7082，每筆記錄期望-1.2994，PF=0.8604。 N=89；來源=cohorts.UTC.metrics。這是該批記錄的代數分解，不證明現行版本的未來期望；不確定性請見分組bootstrap，非獨立績效驗證。
2. **Confirmed** — 早期與UTC分組的獲利結構必須分開，合併總數不能代表現行0.70或0.75策略。 N=126；來源=cohorts and coverage。分組差異可能涉及版本、市況、風險額度或資料情境，尚無因果歸屬。
3. **Insufficient Evidence** — 帳戶、版本及完整費用證據不足，無法確認可持續成本後正期望；固定追加成本情境僅揭露脆弱度。 N=126；來源=coverage and cost_sensitivity。不把假設費用當真實費用，不以診斷資料宣稱untouched OOS。

## 下一階段的一個假說

**Supported Hypothesis** — 在同一個已凍結且可追溯的Demo模型版本中，檢驗成本後平均獲利／虧損比是否足以覆蓋損益兩平勝率；先確認記錄改善後是否仍呈現UTC段的負期望。 N=126。下一階段只預先固定資料契約、模型hash、原門檻與費用核對，再收集新Forward；不改Session、分數門檻或出場條件，不在本次啟動。

## 重現與範圍

輸入V2 seals／精確快照、補充證據、程式快照、SHA256、seed與重現命令見manifest.json。
已查看資料不重新宣稱untouched OOS；本機封存未宣稱遠端保存。
