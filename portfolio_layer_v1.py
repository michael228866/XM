"""T-030 (diagnostic): which portfolio mechanism turns the event-level net edge (T-029 L3) into simulator PF 1.05.
Pre-declared in AGENT_TASKS.md (commit f6bcf1d). Simulator V2, cost spread x1.204 + 5 points.
  python portfolio_layer_v1.py <out_dir>
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

from barrier_final_train import FINAL_PARAMS
from barrier_meta_overlay import load_final_model, split_overlay_data
from barrier_recheck_v1 import evaluate_df_hl

# v1.1: unit size on a 1,000 balance stopped out after ~10 trades (invalid). Unit size now runs on a huge
# balance with no stop-out; percentage guards (drawdown, daily loss) then never fire -- disclosed.
NO_SIZING = {"risk_per_trade": None, "initial_balance": 1e9, "stop_out_balance": None}
NO_GUARDS = {"rolling_guard_window": None, "loss_streak_threshold": None, "loss_streak_pause_threshold": None,
             "drawdown_guard_start_pct": None, "max_daily_loss_pct": None}


def main(out_dir):
    _, features, _, _, _, df = split_overlay_data()
    probs = load_final_model().predict_proba(df[features]).astype("float32")
    extra = {"highs": df["HIGH"].to_numpy(float), "lows": df["LOW"].to_numpy(float), "opens": df["OPEN"].to_numpy(float),
             "spread_points_values": df["SPREAD"].to_numpy(float) * 1.204}
    res = {}
    for name, over in (("M0_original", {}), ("M1_unit_size", NO_SIZING), ("M2_no_guards", NO_GUARDS),
                       ("M3_unit_no_guards", {**NO_SIZING, **NO_GUARDS})):
        s = evaluate_df_hl({**FINAL_PARAMS, "extra_cost_points": 5.0, **over}, df, probs, None, extra)
        res[name] = {"pf": round(float(s["profit_factor"]), 4), "trades": s["trades"],
                     "win_rate": round(float(s["win_rate"]), 4),
                     "mean_pnl": round((s["balance"] - {**FINAL_PARAMS, **over}["initial_balance"]) / max(s["trades"], 1), 3),
                     "tp": s["take_profit_exits"], "sl": s["stop_loss_exits"], "timeout": s["timeout_exits"]}
        print(name, res[name], flush=True)
    res["occupancy_loss_share_vs_461_episodes"] = round(1 - res["M3_unit_no_guards"]["trades"] / 461, 4)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(res["occupancy_loss_share_vs_461_episodes"])


if __name__ == "__main__":
    main(sys.argv[1])
