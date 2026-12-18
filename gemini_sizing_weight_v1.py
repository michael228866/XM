"""T-033 section 5 (descriptive, pre-declared in AGENTS_TASKS.md ca1e18e): gemini trades, R weighting (equal risk)
vs lot weighting (fixed lots, PnL ~ r x sl). Net and gross reported separately; gross removes the mechanical
cost-share effect. Both trade sets were inspected before (T-031, T-032).
  python gemini_sizing_weight_v1.py <out_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from sizing_risk_ablation_v1 import BOOT, SEED, sharpe, week_boot_sharpe_diff

# extra cost already inside r: T-009 none (as T-032), T-010 ENTRY_COST 0.085 (feature_lag_check_v1.py)
SETS = {"T009_v1_2026-05-18_08-31": ("forward_reports/20261217_130439_t009_replay_v1_strict/trades.csv", "2026-05-18", "2026-09-01", 0.0),
        "T010_A_2026-09_12": ("forward_reports/20261217_125452_t008_feature_lag/trades_A.csv", None, None, 0.085)}


def daily(t, col, days):
    return t.groupby("day")[col].sum().reindex(days, fill_value=0.0)


def main(out_dir):
    rng = np.random.default_rng(SEED)
    res = {}
    for name, (path, lo, hi, extra) in SETS.items():
        t = pd.read_csv(path, parse_dates=["bar_time", "exit_time"])
        if lo:
            t = t[(t["bar_time"] >= pd.Timestamp(lo, tz="UTC")) & (t["bar_time"] < pd.Timestamp(hi, tz="UTC"))]
        t = t.dropna(subset=["r", "sl_distance"]).copy()
        cost_px = t["spread_points"] * 0.01 + extra
        t["R_net"], t["R_gross"] = t["r"], t["r"] + cost_px / t["sl_distance"]
        t["L_net"], t["L_gross"] = t["r"] * t["sl_distance"], t["r"] * t["sl_distance"] + cost_px
        t["day"] = t["exit_time"].dt.tz_convert(None).dt.normalize()
        days = pd.bdate_range(t["day"].min(), t["day"].max())
        d = {c: daily(t, c, days) for c in ("R_net", "R_gross", "L_net", "L_gross")}
        res[name] = {"trades": int(len(t)), "days": int(len(days)), "extra_cost_in_r": extra,
                     "sharpe": {c: round(sharpe(v), 3) for c, v in d.items()},
                     "per_trade_sharpe": {c: round(float(t[c].mean() / t[c].std(ddof=1)), 4) for c in d},
                     "lot_minus_R_net": week_boot_sharpe_diff(d["L_net"], d["R_net"], rng),
                     "lot_minus_R_gross": week_boot_sharpe_diff(d["L_gross"], d["R_gross"], rng),
                     "pf": {c: round(float(t.loc[t[c] > 0, c].sum() / -t.loc[t[c] < 0, c].sum()), 4) for c in d}}
        print(name, json.dumps(res[name]))
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "gemini_weighting.json").write_text(json.dumps(res, indent=1), encoding="utf-8")



def h1c(out_dir):
    """H1 C forward trades (43, r in ATR-multiple units, no cost column): R weighting vs lot weighting (r x ATR)."""
    t = pd.read_csv("forward_reports/20261217_153902_h1_C_forward/trades.csv", parse_dates=["TIME_DT"])
    t["L"] = t["r"] * t["ATR"]
    t["day"] = t["TIME_DT"].dt.normalize()
    days = pd.bdate_range(t["day"].min(), t["day"].max())
    d = {c: daily(t, c, days) for c in ("r", "L")}
    res = {"trades": int(len(t)), "note": "gross (no cost); entry-day aggregation; descriptive only",
           "sharpe": {c: round(sharpe(v), 3) for c, v in d.items()},
           "lot_minus_R": week_boot_sharpe_diff(d["L"], d["r"], np.random.default_rng(SEED))}
    Path(out_dir, "h1c_weighting.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res))


if __name__ == "__main__":
    h1c(sys.argv[2]) if sys.argv[1] == "h1c" else main(sys.argv[1])
