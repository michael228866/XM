# Forward Test Ledger Verification V2

**本報告是既有檔案的唯讀對帳與描述統計，不是回測、策略通過或經認證的單一 Demo 帳戶績效。**

## 資料與對帳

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

| kind | rows | sha256 | rejected_rows | changed_during_read |
|---|---|---|---|---|
| deals | 252 | 26986fec177077e7d2e02fdf8d7a681d9d4d48a3be9267d90ec334fb08b27012 | 0 | False |
| signals | 82017 | 73bdf6653ed18f2452c244e1a25b605e4c6d98b9bc81b5116c025bf012c69f1a | 0 | False |

## 檔案記錄值績效（帳戶／幣別／外部成本未驗證）

嚴格 V1 狀態與附條件的數值統計分開；Unknown 身分不因可以加總損益而變成已確認。

| metric | value | n | unit | limitation |
|---|---|---|---|---|
| total_net_pnl | -115.650000 | 89 | recorded_file_units | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| average_net_pnl | -1.299438 | 89 | recorded_file_units | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| win_rate | 0.550562 | 89 | fraction | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| profit_factor | 0.860382 | 89 | ratio | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| mean_r | Unknown / N/A | 0 | R | Only complete captured initial-SL risk; planned budget is not substituted |
| average_win | 14.544490 | 49 | recorded_file_units | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| average_loss | -20.708250 | 40 | recorded_file_units | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| payoff_ratio | 0.702352 | 89 | ratio | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| realized_max_drawdown | -200.070000 | 178 | recorded_file_units | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| trades_per_day | Unknown / N/A | 89 | trades/calendar_day | Explicit observation window required; no inferred activity coverage |
| observed_cash_pnl | -115.650000 | 178 | recorded_file_units | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| max_losing_streak | 5 | 89 | trades | Descriptive only; ties with mixed outcomes remain Unknown |
| gross_trade_profit | -115.650000 | 89 | recorded_file_units | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| explicit_cost | 0.000000 | 89 | recorded_file_units | Recorded file values only; account/server/currency and unrecorded charges are not verified |
| cost_to_net_gross_profit | Unknown / N/A | 89 | ratio | Explicit commission/swap/fee divided by signed total broker profit; unavailable when denominator <=0 |
| cost_to_positive_gross_profit | 0.000000 | 89 | ratio | Recorded explicit cost only; spread already embedded in fill profit |

## 時間分組與已實現回撤

| group | total_net_pnl | total_net_pnl_n | win_rate | profit_factor | realized_max_drawdown | average_net_pnl | max_losing_streak | trades_per_day | assessment |
|---|---|---|---|---|---|---|---|---|---|
| UTC | -115.650000 | 89 | 0.550562 | 0.860382 | -200.070000 | -1.299438 | 5 | 0.631206 | descriptive_only_not_predictive |

## Session（依入場時間）

| group | total_net_pnl | total_net_pnl_n | win_rate | profit_factor | realized_max_drawdown | average_net_pnl | max_losing_streak | trades_per_day | assessment |
|---|---|---|---|---|---|---|---|---|---|
| recorded_UTC_00_08 | -45.850000 | 33 | 0.575758 | 0.829211 | Unknown / N/A | -1.389394 | Unknown / N/A | Unknown / N/A | descriptive_only_not_predictive |
| recorded_UTC_08_16 | -3.750000 | 20 | 0.500000 | 0.974341 | Unknown / N/A | -0.187500 | Unknown / N/A | Unknown / N/A | descriptive_only_not_predictive |
| recorded_UTC_16_24 | -66.050000 | 36 | 0.555556 | 0.840351 | Unknown / N/A | -1.834722 | Unknown / N/A | Unknown / N/A | descriptive_only_not_predictive |

## 已記錄入場分數帶

| group | total_net_pnl | total_net_pnl_n | win_rate | profit_factor | realized_max_drawdown | average_net_pnl | max_losing_streak | trades_per_day | assessment |
|---|---|---|---|---|---|---|---|---|---|
| 0.70_to_below_0.75 | 0.000000 | 0 | Unknown / N/A | Unknown / N/A | Unknown / N/A | Unknown / N/A | Unknown / N/A | Unknown / N/A | insufficient_sample |
| 0.75_to_1.00 | 23.890000 | 5 | 0.800000 | 3.422921 | Unknown / N/A | 4.778000 | Unknown / N/A | Unknown / N/A | insufficient_sample |
| Unknown | 24.920000 | 1 | 1.000000 | Unknown / N/A | Unknown / N/A | 24.920000 | Unknown / N/A | Unknown / N/A | insufficient_sample |
| below_0.70 | -164.460000 | 83 | 0.530120 | 0.799064 | Unknown / N/A | -1.981446 | Unknown / N/A | Unknown / N/A | descriptive_only_not_predictive |

## 持倉時間

| group | total_net_pnl | total_net_pnl_n | win_rate | profit_factor | realized_max_drawdown | average_net_pnl | max_losing_streak | trades_per_day | assessment |
|---|---|---|---|---|---|---|---|---|---|
| UTC:0_to_15m | -165.400000 | 76 | 0.539474 | 0.769448 | Unknown / N/A | -2.176316 | Unknown / N/A | Unknown / N/A | descriptive_only_not_predictive |
| UTC:over_15_to_60m | -45.830000 | 10 | 0.500000 | 0.586819 | Unknown / N/A | -4.583000 | Unknown / N/A | Unknown / N/A | insufficient_sample |
| UTC:over_60_to_90m | 95.580000 | 3 | 1.000000 | Unknown / N/A | Unknown / N/A | 31.860000 | Unknown / N/A | Unknown / N/A | insufficient_sample |

## 每日／每週與交易頻率

完整資料見 daily.csv、weekly.csv；保留明確視窗內零成交紀錄日，這不保證當日沒有實際交易。以下為每日記錄淨損益最低的十日，僅作描述。

| time_basis | n_days | days_with_records | zero_record_days | max_records_per_day | median_records_per_day |
|---|---|---|---|---|---|
| UTC | 141 | 24 | 117 | 12 | 0 |

| group | time_basis | total_net_pnl | total_net_pnl_n | win_rate |
|---|---|---|---|---|
| 2026-06-08 | UTC | -90.830000 | 7 | 0.285714 |
| 2026-06-09 | UTC | -68.300000 | 8 | 0.375000 |
| 2026-07-08 | UTC | -57.540000 | 2 | 0.000000 |
| 2026-10-15 | UTC | -32.110000 | 12 | 0.416667 |
| 2026-06-29 | UTC | -16.420000 | 2 | 0.500000 |
| 2026-06-10 | UTC | -13.940000 | 2 | 0.500000 |
| 2026-06-15 | UTC | -10.320000 | 7 | 0.571429 |
| 2026-10-19 | UTC | -10.320000 | 1 | 0.000000 |
| 2026-10-26 | UTC | -6.450000 | 1 | 0.000000 |
| 2026-10-21 | UTC | -3.060000 | 7 | 0.571429 |

## 限制

- No MT5 connection, broker statement, model execution or historical strategy simulation was used.
- Unknown account/server/currency are never populated from the current runtime or user description.
- Recorded zero fees are not proof that all broker costs were retained; spread is not deducted again.
- Naive timestamps remain an independent recorded-clock cohort; sessions are Unknown for these rows.
- Explicit +00:00 is the recorded clock convention, not independent certification of broker UTC accuracy.
- Unversioned score bands can span different models; they do not validate threshold 0.70 versus 0.75.
- Closed-position metrics omit open/Unknown positions; cash drawdown includes known partial exits and entry fees.
- Drawdown is realized recorded cash, not equity including floating PnL or a percentage drawdown.
- Zero-record dates within supplied windows are retained; these are not proof that no actual trades occurred.
- Groups below 20 trades are marked insufficient_sample; larger groups remain descriptive, not predictive.
- Observed history has been inspected; no untouched OOS or sustainable-alpha claim is made.

## 重現

輸入原樣快照、SHA256、報表程式與 V1 帳本快照、Git commit/dirty、參數與重現命令見 manifest.json。
report.json 與所有資料 CSV 可由保留快照重建；不得用目前模型／參數為舊交易補造版本。
