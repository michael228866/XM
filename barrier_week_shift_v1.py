"""T-025b: whole-week shifts keep weekday/time-of-day alignment (pre-declared in AGENT_TASKS.md, commit b0be4bd).

Probability at time t := probability at t - 7k days (same minute); missing minute -> no signal. Weeks wrap around
inside the test period. All k = 1..W-1. Same params/V2/costs as T-025.
  python barrier_week_shift_v1.py <out_dir>   |   python barrier_week_shift_v1.py selftest
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))


def week_shift(times, probs, k, start, weeks):
    """probs aligned to times; returns probs taken from the same minute k weeks earlier (wrapping), no-signal fill."""
    off = ((times - start) // pd.Timedelta(days=7)).to_numpy()
    src_off = (off - k) % weeks
    src = start + pd.to_timedelta(src_off * 7, unit="D") + (times - start - pd.to_timedelta(off * 7, unit="D"))
    pos = pd.Index(times).get_indexer(src)
    out = np.zeros_like(probs)  # buy=sell=0 -> conf 0 < threshold: no signal
    ok = pos >= 0
    out[ok] = probs[pos[ok]]
    return out


def main(out_dir):
    from barrier_final_train import FINAL_PARAMS
    from barrier_meta_overlay import load_final_model, split_overlay_data
    from barrier_recheck_v1 import evaluate_df_hl
    _, features, _, _, _, df = split_overlay_data()
    probs = load_final_model().predict_proba(df[features]).astype("float32")
    v2 = {"highs": df["HIGH"].to_numpy(float), "lows": df["LOW"].to_numpy(float), "opens": df["OPEN"].to_numpy(float),
          "spread_points_values": df["SPREAD"].to_numpy(float)}
    times = pd.DatetimeIndex(df["TIME_DT"])
    start = times[0].normalize() - pd.Timedelta(days=times[0].dayofweek)  # Monday 00:00 of the first week
    weeks = int((times[-1] - start) // pd.Timedelta(days=7)) + 1
    run = lambda cost, p: evaluate_df_hl({**FINAL_PARAMS, "extra_cost_points": cost}, df, p, None, v2)
    obs = {c: run(c, probs) for c in (5.0, 10.0)}
    rows = []
    for k in range(1, weeks):
        p = week_shift(times, probs, k, start, weeks)
        s5, s10 = run(5.0, p), run(10.0, p)
        rows.append({"k": k, "pf5": round(float(s5["profit_factor"]), 4), "trades5": s5["trades"],
                     "pf10": round(float(s10["profit_factor"]), 4)})
    f = pd.DataFrame(rows)
    res = {"weeks": weeks, "observed": {str(c): {"pf": round(float(s["profit_factor"]), 4), "trades": s["trades"]}
                                        for c, s in obs.items()}}
    for c, col in (("5.0", "pf5"), ("10.0", "pf10")):
        a = f[col].to_numpy()
        res[f"null_{c}"] = {"p05": float(np.quantile(a, .05)), "p50": float(np.median(a)), "p95": float(np.quantile(a, .95)),
                            "p_one_sided": float((1 + (a >= res["observed"][c]["pf"]).sum()) / (1 + len(a)))}
    res["null_trades5"] = {q: float(np.quantile(f["trades5"], v)) for q, v in (("p05", .05), ("p50", .5), ("p95", .95))}
    res["verdict"] = ("within-session timing adds value (dev evidence)" if res["null_5.0"]["p_one_sided"] <= 0.05
                      else "increment mainly session pattern; within-session timing not shown")
    res["draws"] = rows
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "draws"}, indent=1))


def selftest():
    times = pd.DatetimeIndex(["2024-01-01 10:00", "2024-01-08 10:00", "2024-01-15 10:00", "2024-01-15 10:01"])
    probs = np.array([[0, .1, 0], [0, .2, 0], [0, .3, 0], [0, .4, 0]], dtype="float32")
    start = pd.Timestamp("2024-01-01")
    out = week_shift(times, probs, 1, start, 3)
    assert np.allclose(out[:, 1], [.3, .1, .2, 0.0]), out  # week0 <- week2 (wrap); 10:01 has no source -> 0
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else main(sys.argv[1])
