"""T-028 (diagnostic): barrier signal with exit distances and max_hold scaled x2 / x3, realistic cost
(spread x1.204 + 5 points), observed vs 93 whole-week shifts. Pre-declared in AGENT_TASKS.md. No model is trained.
  python barrier_horizon_scale_v1.py <out_dir>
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

SCALED = ("tp_atr", "sl_atr", "min_tp_price", "min_sl_price", "max_hold")


def main(out_dir):
    _, features, _, _, _, df = split_overlay_data()
    probs = load_final_model().predict_proba(df[features]).astype("float32")
    extra = {"highs": df["HIGH"].to_numpy(float), "lows": df["LOW"].to_numpy(float), "opens": df["OPEN"].to_numpy(float),
             "spread_points_values": df["SPREAD"].to_numpy(float) * 1.204}
    times = pd.DatetimeIndex(df["TIME_DT"])
    start = times[0].normalize() - pd.Timedelta(days=times[0].dayofweek)
    weeks = int((times[-1] - start) // pd.Timedelta(days=7)) + 1
    shifted = [week_shift(times, probs, k, start, weeks) for k in range(1, weeks)]
    res = {}
    for k in (1, 2, 3):
        params = {**FINAL_PARAMS, "extra_cost_points": 5.0,
                  **{p: (int(FINAL_PARAMS[p] * k) if p == "max_hold" else FINAL_PARAMS[p] * k) for p in SCALED}}
        run = lambda pr: evaluate_df_hl(params, df, pr, None, extra)
        o = run(probs)
        null = [run(p) for p in shifted]
        pf = np.array([s["profit_factor"] for s in null])
        res[f"K{k}"] = {"pf": round(float(o["profit_factor"]), 4), "trades": o["trades"],
                        "win_rate": round(float(o.get("win_rate", np.nan)), 4),
                        "mean_pnl": round((o["balance"] - FINAL_PARAMS["initial_balance"]) / max(o["trades"], 1), 3),
                        "max_dd": round(float(o["max_drawdown"]), 2),
                        "tp": o["take_profit_exits"], "sl": o["stop_loss_exits"], "timeout": o["timeout_exits"],
                        "null_pf_p50": round(float(np.median(pf)), 4), "null_pf_p95": round(float(np.quantile(pf, .95)), 4),
                        "null_trades_p50": float(np.median([s["trades"] for s in null])),
                        "p_one_sided": round(float((1 + (pf >= o["profit_factor"]).sum()) / (1 + len(pf))), 4)}
        print(f"K{k}", res[f"K{k}"], flush=True)
    for k in (2, 3):
        r = res[f"K{k}"]
        r["verdict"] = ("worth a longer-horizon training proposal" if r["pf"] > res["K1"]["pf"] and r["p_one_sided"] <= 0.025
                        else "not supported")
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print({k: v.get("verdict") for k, v in res.items()})


if __name__ == "__main__":
    main(sys.argv[1])
