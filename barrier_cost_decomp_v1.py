"""T-027 (descriptive): barrier structure PF with ~zero cost / real spread / real spread + 5 points, observed vs the
93 whole-week shifts of T-025b. Pre-declared in AGENT_TASKS.md (commit 3f98398). No parameter is chosen here.
  python barrier_cost_decomp_v1.py <out_dir>
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

from barrier_final_train import FINAL_PARAMS
from barrier_meta_overlay import load_final_model, split_overlay_data
from barrier_recheck_v1 import evaluate_df_hl
from barrier_week_shift_v1 import week_shift


def main(out_dir):
    _, features, _, _, _, df = split_overlay_data()
    probs = load_final_model().predict_proba(df[features]).astype("float32")
    base = {"highs": df["HIGH"].to_numpy(float), "lows": df["LOW"].to_numpy(float), "opens": df["OPEN"].to_numpy(float)}
    spread = df["SPREAD"].to_numpy(float)
    scen = {"C0_zero": ({**base, "spread_points_values": np.full(len(df), 1e-6)}, 0.0),
            "C1_spread": ({**base, "spread_points_values": spread}, 0.0),
            "C2_spread_plus5": ({**base, "spread_points_values": spread}, 5.0)}
    times = pd.DatetimeIndex(df["TIME_DT"])
    start = times[0].normalize() - pd.Timedelta(days=times[0].dayofweek)
    weeks = int((times[-1] - start) // pd.Timedelta(days=7)) + 1
    shifted = [week_shift(times, probs, k, start, weeks) for k in range(1, weeks)]
    res = {}
    for name, (extra, cost) in scen.items():
        run = lambda p: evaluate_df_hl({**FINAL_PARAMS, "extra_cost_points": cost}, df, p, None, extra)
        o = run(probs)
        null = [run(p) for p in shifted]
        pf = np.array([s["profit_factor"] for s in null])
        res[name] = {"observed_pf": round(float(o["profit_factor"]), 4), "observed_trades": o["trades"],
                     "observed_mean_pnl": round((o["balance"] - FINAL_PARAMS["initial_balance"]) / max(o["trades"], 1), 3),
                     "null_pf_p50": round(float(np.median(pf)), 4), "null_pf_p95": round(float(np.quantile(pf, .95)), 4),
                     "null_mean_pnl_p50": round(float(np.median([(s["balance"] - FINAL_PARAMS["initial_balance"])
                                                                  / max(s["trades"], 1) for s in null])), 3),
                     "p_one_sided": round(float((1 + (pf >= o["profit_factor"]).sum()) / (1 + len(pf))), 4)}
        print(name, res[name], flush=True)
    # TP distance vs spread on bars where the model signal passes the threshold (approximation of entries)
    sig = (probs[:, 1] >= FINAL_PARAMS["threshold"]) & (probs[:, 1] >= probs[:, 2])
    tp = np.maximum(df["ATR"].to_numpy(float) * FINAL_PARAMS["tp_atr"], FINAL_PARAMS["min_tp_price"])[sig]
    sl = np.maximum(df["ATR"].to_numpy(float) * FINAL_PARAMS["sl_atr"], FINAL_PARAMS["min_sl_price"])[sig]
    cost = spread[sig] * 0.01
    res["signal_bars"] = {"n": int(sig.sum()), "tp_price_p50": round(float(np.median(tp)), 3),
                          "sl_price_p50": round(float(np.median(sl)), 3), "spread_price_p50": round(float(np.median(cost)), 3),
                          "spread_over_tp_p50": round(float(np.median(cost / tp)), 4),
                          "spread_plus5_over_tp_p50": round(float(np.median((cost + 0.05) / tp)), 4),
                          "tp_floor_binding_share": round(float(np.mean(df["ATR"].to_numpy(float)[sig] * FINAL_PARAMS["tp_atr"]
                                                                        < FINAL_PARAMS["min_tp_price"])), 4)}
    print(res["signal_bars"])
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
