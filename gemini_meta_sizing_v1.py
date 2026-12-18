"""T-035 (diagnostic): does gemini v1's meta risk multiplier (1.0 / 1.45 / 1.65) carry information about trade R?
Pre-declared in AGENT_TASKS.md (1191d3d). T-009 v1 strict replay (537 trades) and T-010 (214, buy_prob only).
  python gemini_meta_sizing_v1.py <out_dir>   |   python gemini_meta_sizing_v1.py selftest
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from guard_premise_xsys_v1 import diff_ci
from sizing_risk_ablation_v1 import SEED, sharpe, spearman_ci, week_boot_sharpe_diff, cluster_mean_ci

T009 = "forward_reports/20261217_130439_t009_replay_v1_strict/trades.csv"
T010 = "forward_reports/20261217_125452_t008_feature_lag/trades_A.csv"


def frame(path, extra):
    t = pd.read_csv(path, parse_dates=["bar_time", "exit_time"]).dropna(subset=["r"]).sort_values("bar_time")
    t["R"] = t["r"]
    t["R_gross"] = t["r"] + (t["spread_points"] * 0.01 + extra) / t["sl_distance"]
    t["week"] = t["bar_time"].dt.tz_convert(None).dt.to_period("W-SUN").astype(str)
    t["day"] = t["exit_time"].dt.tz_convert(None).dt.normalize()
    return t.reset_index(drop=True)


def main(out_dir):
    rng = np.random.default_rng(SEED)
    a, b = frame(T009, 0.0), frame(T010, 0.085)
    boost = (a["risk_mult"] > 1).to_numpy()
    res = {"T009_counts": a["risk_mult"].value_counts().sort_index().to_dict(), "n": int(len(a))}
    prim = diff_ci(a["R"].to_numpy(), boost, a["week"].to_numpy(), rng)
    small = min(prim["n_flag"], prim["n_not"]) < 30
    prim["verdict"] = ("underpowered" if small else "informative" if prim["ci95"][0] > 0 else
                       "reversed" if prim["ci95"][1] < 0 else "inconclusive")
    res["primary_boost_minus_base_R"] = prim
    res["gross_boost_minus_base_R"] = diff_ci(a["R_gross"].to_numpy(), boost, a["week"].to_numpy(), rng)
    days = pd.bdate_range(a["day"].min(), a["day"].max())
    d_flat = a.groupby("day")["R"].sum().reindex(days, fill_value=0.0)
    d_meta = (a["R"] * a["risk_mult"]).groupby(a["day"]).sum().reindex(days, fill_value=0.0)
    res["sharpe"] = {"flat": round(sharpe(d_flat), 3), "meta_weights": round(sharpe(d_meta), 3),
                     "meta_minus_flat": week_boot_sharpe_diff(d_meta, d_flat, rng)}
    res["R_by_mult"] = {str(m): cluster_mean_ci(g["R"], g["week"], rng) for m, g in a.groupby("risk_mult") if len(g) >= 3}
    for name, t in (("T009", a), ("T010", b)):
        terc = pd.qcut(t["buy_prob"], 3, labels=["low", "mid", "high"])
        res[f"{name}_buy_prob"] = {"spearman_R": spearman_ci(t["buy_prob"], t["R"], t["week"], rng),
                                  "spearman_R_gross": spearman_ci(t["buy_prob"], t["R_gross"], t["week"], rng),
                                  "tercile_R": {str(k): {"range": [round(float(g["buy_prob"].min()), 4), round(float(g["buy_prob"].max()), 4)],
                                                         **cluster_mean_ci(g["R"], g["week"], rng)}
                                                for k, g in t.groupby(terc, observed=True)}}
    if "risk_mult" in a:
        res["T009_buy_prob_by_mult"] = a.groupby("risk_mult")["buy_prob"].median().round(4).to_dict()
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


def selftest():
    t = pd.DataFrame({"bar_time": pd.to_datetime(["2026-06-01 01:00", "2026-06-08 02:00"], utc=True),
                      "exit_time": pd.to_datetime(["2026-06-01 02:00", "2026-06-08 03:00"], utc=True),
                      "r": [0.5, -1.0], "spread_points": [30.0, 20.0], "sl_distance": [6.0, 4.0]})
    p = Path("_t035_selftest.csv"); t.to_csv(p, index=False)
    try:
        f = frame(p, 0.085)
    finally:
        p.unlink()
    assert abs(f.loc[0, "R_gross"] - (0.5 + (0.30 + 0.085) / 6.0)) < 1e-12
    assert f["week"].nunique() == 2 and f.loc[0, "day"] == pd.Timestamp("2026-06-01")
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else main(sys.argv[1])
