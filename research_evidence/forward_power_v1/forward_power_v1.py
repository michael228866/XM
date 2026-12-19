"""T-040 (design aid, no selection): how many forward trades / weeks are needed to discriminate, by design.

Uses only the dispersion of r and the trade rate of the T-009 strict replay (2026-05-18..12-11; inspected dev data,
used for variance only). Two-sided alpha 0.05, power 0.80. Run with .venv python from the repo root.
"""
import json
import numpy as np
import pandas as pd

Z = 1.959964 + 0.841621
t = pd.read_csv("forward_reports/20261217_130439_t009_replay_v1_strict/trades.csv", parse_dates=["bar_time"])
r = t["r"].dropna().to_numpy()
weeks = (t["bar_time"].max() - t["bar_time"].min()).days / 7
rate = len(r) / weeks
sd = float(np.std(r, ddof=1))
# lag-1 autocorrelation of r (ordering by entry time) inflates the variance of the mean
ac1 = float(pd.Series(r).autocorr(1))
infl = (1 + ac1) / (1 - ac1) if ac1 > 0 else 1.0
out = {"n": int(len(r)), "trades_per_week": round(rate, 2), "sd_r": round(sd, 3), "lag1_autocorr": round(ac1, 3),
       "variance_inflation": round(infl, 3), "rows": []}
for delta in (0.05, 0.10, 0.20):
    one = (Z * sd / delta) ** 2 * infl                      # one strategy: mean R vs 0
    two = 2 * one                                          # two independent arms (different trades)
    for rho in (0.5, 0.8):                                 # paired arms sharing trades, corr of per-trade R
        pass
    out["rows"].append({"delta_mean_r": delta, "one_arm_trades": int(np.ceil(one)),
                        "one_arm_weeks": round(one / rate, 1),
                        "two_independent_arms_trades_each": int(np.ceil(two)), "weeks": round(two / rate, 1),
                        "paired_rho_0.8_trades": int(np.ceil(two * (1 - 0.8))), "paired_rho_0.8_weeks": round(two * 0.2 / rate, 1)})
# sizing rules on the SAME trades: the only question is whether r depends on stop distance (corr test)
for rho in (0.1, 0.2, 0.3):
    n = (Z / np.arctanh(rho)) ** 2 + 3
    out["rows"].append({"sizing_corr_r_vs_log_sl": rho, "trades": int(np.ceil(n)), "weeks": round(n / rate, 1)})
print(json.dumps(out, indent=1))
