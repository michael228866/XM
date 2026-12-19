# H-007 成本面（gemini 最便宜時段）

H-007 inconclusive: gemini replay 2026-06-01..2026-12-12, baseline 377 trades mean -0.102R, -0.275R/day; cheapest hours 172 trades mean -0.075R; delta mean 0.027R CI [-0.043, 0.117], delta per day 0.183R

成本（H-007）：bid bar；多單付進場分鐘第一筆 tick 報價的點差 + 0.085 USD/oz（點差上限也看它），以 bid 出場；一筆來回一次點差。gemini 的部位規則（一次一單、出場分鐘占用、虧損冷卻 15 分鐘、點差上限）由自有執行器重現；以 bar SPREAD、附加 0 時逐筆等於 shadow_replay_v1.execute（regression_check）。不模擬每日虧損上限與最小手數。不交易的基準：0 筆、每日淨 0 R。
證據等級：development。gemini 模型以 2026-06-01 前資料擬合；2026-06..12 的回放已被看過（O-003、T-005），不是新的樣本外證據。

```json
{
 "regression_check": {
  "trades": 384,
  "reproduced": true
 },
 "days": 140,
 "candidates": 2044,
 "no_trade": {
  "n": 0,
  "net_r_per_day": 0.0
 },
 "baseline": {
  "n": 377,
  "trades_per_day": 2.692857142857143,
  "mean_r": -0.10195030925110891,
  "net_r_per_day": -0.2745376184833433,
  "total_r": -38.43526658766806,
  "win_rate": 0.4960212201591512,
  "pf": 0.7977139869107351,
  "avg_win_r": 0.8105310251339207,
  "avg_loss_r": -1.000024043619533,
  "break_even_wr": 0.5523300897486858,
  "edge_vs_break_even": -0.05630886958953463,
  "max_dd_r": -46.87276658766793,
  "mean_cost_r": 0.06468749400323612,
  "coverage": 1.0
 },
 "baseline_stress": {
  "x1.5": {
   "n": 369,
   "trades_per_day": 2.6357142857142857,
   "mean_r": -0.1267509060632776,
   "net_r_per_day": -0.33407917383821023,
   "total_r": -46.771084337349436,
   "win_rate": 0.4823848238482385,
   "pf": 0.7551252128934582,
   "avg_win_r": 0.8102748070935415,
   "avg_loss_r": -0.9999999999999991,
   "break_even_wr": 0.552402318190316,
   "edge_vs_break_even": -0.07001749434207755,
   "max_dd_r": -52.708584337349485,
   "mean_cost_r": 0.0900734814489422
  },
  "x2.0": {
   "n": 360,
   "trades_per_day": 2.5714285714285716,
   "mean_r": -0.150116458682432,
   "net_r_per_day": -0.38601375089768225,
   "total_r": -54.04192512567552,
   "win_rate": 0.46944444444444444,
   "pf": 0.7170579836352066,
   "avg_win_r": 0.8104028099072446,
   "avg_loss_r": -0.9999999999999991,
   "break_even_wr": 0.5523632611083024,
   "edge_vs_break_even": -0.08291881666385792,
   "max_dd_r": -59.97942512567554,
   "mean_cost_r": 0.11359794883912878
  }
 },
 "terminal": {
  "path": "D:\\XM2",
  "company": "XM Global Limited",
  "build": 6410,
  "name": "XM Global MT5",
  "server": "XMGlobal-MT5 6",
  "retrieved_at_utc": "2026-12-19T11:52:41.774320+00:00",
  "fetch_finished_utc": "2026-12-19T11:52:51.677406+00:00",
  "returned_rows": {
   "M1": 458420,
   "M2": 229460,
   "M3": 153140,
   "M4": 114980,
   "M5": 92084,
   "M6": 76820,
   "M10": 46292,
   "M12": 38660,
   "M15": 31028,
   "M20": 23396,
   "M30": 15764,
   "H1": 8132,
   "H2": 4316,
   "H3": 3044,
   "H4": 2408,
   "H6": 1772,
   "H8": 1454,
   "H12": 1136,
   "Daily": 818,
   "Weekly": 545,
   "Monthly": 307
  },
  "point": 0.01,
  "tick_days_requested": 207,
  "tick_days_with_quotes": 206,
  "quote_minutes": 282940
 },
 "baseline_skips": {
  "": 2004,
  "spread_limit": 40
 },
 "baseline_overnight_trades": 0,
 "signal_entry_minutes_without_quote": 0,
 "signals_with_gap_at_decision_minute": 0,
 "P1_cheapest_hours": {
  "n": 172,
  "trades_per_day": 1.2285714285714286,
  "mean_r": -0.07484166620737107,
  "net_r_per_day": -0.09194833276905587,
  "total_r": -12.872766587667822,
  "win_rate": 0.5116279069767442,
  "pf": 0.8467611125197465,
  "avg_win_r": 0.808315928409582,
  "avg_loss_r": -1.0000543843775123,
  "break_even_wr": 0.5530141571701703,
  "edge_vs_break_even": -0.04138625019342612,
  "max_dd_r": -21.372107702125398,
  "mean_cost_r": 0.06008910176709508,
  "coverage": 0.4562334217506631,
  "delta_vs_baseline": {
   "delta_mean_r": 0.02710864304373785,
   "ci95": [
    -0.042864515131031136,
    0.11729237609639856
   ],
   "delta_net_r_per_day": 0.18258928571428742,
   "ci95_per_day": [
    0.022299107142857735,
    0.33526785714286006
   ]
  },
  "decomposition": {
   "baseline_trades": 377,
   "baseline_in_cheap_hours": 170,
   "removed_trades": 207,
   "removed_total_r": -25.75000000000022,
   "removed_mean_r": -0.12439613526570155,
   "missed_opportunity_r_per_day": -0.183928571428573,
   "trade_set_effect_mean_r": 0.027331094029533445,
   "of_which_cost_reduction_r": 0.004441075788999695,
   "of_which_gross_outcome_r": 0.02289001824053375,
   "path_effect_mean_r": -0.00022245098579559697,
   "added_trades_after_freed_position": 2,
   "added_total_r": -0.18749999999999156,
   "fill_probability_change": "none: market entries at the same bar as the baseline"
  },
  "stress": {
   "x1.5": {
    "n": 171,
    "trades_per_day": 1.2214285714285715,
    "mean_r": -0.09076657507221941,
    "net_r_per_day": -0.11086488812392514,
    "total_r": -15.521084337349519,
    "win_rate": 0.5029239766081871,
    "pf": 0.8173990077958877,
    "avg_win_r": 0.8078943681703534,
    "avg_loss_r": -0.9999999999999991,
    "break_even_wr": 0.5531296615587289,
    "edge_vs_break_even": -0.050205684950541785,
    "max_dd_r": -23.18749999999993,
    "mean_cost_r": 0.08374755325674176
   },
   "x2.0": {
    "n": 170,
    "trades_per_day": 1.2142857142857142,
    "mean_r": -0.10686182228915705,
    "net_r_per_day": -0.12976078420826212,
    "total_r": -18.1665097891567,
    "win_rate": 0.49411764705882355,
    "pf": 0.7887615140795728,
    "avg_win_r": 0.8075415501290854,
    "avg_loss_r": -0.9999999999999986,
    "break_even_wr": 0.5532376281632831,
    "edge_vs_break_even": -0.059119981104459596,
    "max_dd_r": -25.81249999999995,
    "mean_cost_r": 0.1073098009602807
   }
  },
  "cheap_hours_by_month": {
   "2026-06-01": [
    9,
    10,
    11,
    12,
    13,
    17,
    18,
    19,
    20,
    21,
    22,
    23
   ],
   "2026-07-01": [
    9,
    10,
    11,
    12,
    13,
    17,
    18,
    19,
    20,
    21,
    22
   ],
   "2026-08-01": [
    9,
    10,
    11,
    12,
    13,
    17,
    18,
    19,
    20,
    21,
    22,
    23
   ],
   "2026-09-01": [
    8,
    9,
    10,
    11,
    12,
    13,
    17,
    18,
    19,
    20,
    21,
    22,
    23
   ],
   "2026-10-01": [
    5,
    8,
    9,
    10,
    11,
    12,
    13,
    17,
    18,
    19,
    20,
    21,
    22,
    23
   ],
   "2026-11-01": [
    4,
    5,
    8,
    9,
    10,
    11,
    12,
    13,
    17,
    18,
    19,
    20,
    21,
    22,
    23
   ],
   "2026-12-01": [
    4,
    5,
    8,
    9,
    10,
    11,
    12,
    13,
    17,
    18,
    19,
    20,
    21,
    22,
    23
   ]
  },
  "hours_without_bars_by_month": {
   "2026-06-01": [],
   "2026-07-01": [
    0
   ],
   "2026-08-01": [
    0
   ],
   "2026-09-01": [
    0
   ],
   "2026-10-01": [
    0
   ],
   "2026-11-01": [],
   "2026-12-01": []
  }
 },
 "P2_wait_for_spread_report_only": {
  "n": 316,
  "trades_per_day": 2.257142857142857,
  "mean_r": -0.15110759493671155,
  "net_r_per_day": -0.3410714285714347,
  "total_r": -47.75000000000085,
  "win_rate": 0.46835443037974683,
  "pf": 0.7157738095238048,
  "avg_win_r": 0.8124999999999953,
  "avg_loss_r": -1.000000000000001,
  "break_even_wr": 0.5517241379310361,
  "edge_vs_break_even": -0.08336970755128931,
  "max_dd_r": -50.687500000000874,
  "mean_cost_r": 0.06323640514099318,
  "coverage": 0.8381962864721485,
  "delta_vs_baseline": {
   "delta_mean_r": -0.04915728568560264,
   "ci95": [
    -0.10834948931286525,
    0.00795511933289158
   ],
   "delta_net_r_per_day": -0.06653381008809138,
   "ci95_per_day": [
    -0.22110399448155005,
    0.08389037007507384
   ]
  },
  "fill_rate_on_signals": 0.7548923679060665,
  "signals_quote_found": 1543,
  "signals_passed_limits": 1543,
  "signals_entered": 316,
  "skip_reasons": {
   "": 1543,
   "no_fill": 501
  },
  "baseline_trades_quote_not_found": 87,
  "baseline_trades_quote_not_found_total_r": -5.805698299956699,
  "baseline_trades_not_entered": 134,
  "baseline_trades_not_entered_total_r": -20.180698299956607,
  "new_trades_not_in_baseline": 73,
  "same_signal_trades": 243,
  "same_signal_cost_change_r": -0.0016507141381992187,
  "same_signal_r_change": 1.879953790435122e-05,
  "mean_wait_minutes_when_filled": 0.423201555411536,
  "stress": {
   "x1.5": {
    "n": 311,
    "trades_per_day": 2.2214285714285715,
    "mean_r": -0.1665996784565924,
    "net_r_per_day": -0.37008928571428745,
    "total_r": -51.81250000000024,
    "win_rate": 0.45980707395498394,
    "pf": 0.6915922619047601,
    "avg_win_r": 0.8124999999999971,
    "avg_loss_r": -0.9999999999999991,
    "break_even_wr": 0.5517241379310351,
    "edge_vs_break_even": -0.0919170639760512,
    "max_dd_r": -54.75000000000028,
    "mean_cost_r": 0.08839615820667007
   },
   "x2.0": {
    "n": 304,
    "trades_per_day": 2.1714285714285713,
    "mean_r": -0.2189555921052639,
    "net_r_per_day": -0.4754464285714302,
    "total_r": -66.56250000000023,
    "win_rate": 0.4309210526315789,
    "pf": 0.615245664739883,
    "avg_win_r": 0.8124999999999976,
    "avg_loss_r": -0.9999999999999993,
    "break_even_wr": 0.551724137931035,
    "edge_vs_break_even": -0.1208030852994561,
    "max_dd_r": -69.50000000000024,
    "mean_cost_r": 0.11178817331794302
   }
  }
 },
 "outcome": "inconclusive"
}
```