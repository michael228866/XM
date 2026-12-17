"""T-019：barrier 基準與 meta overlay，收盤價出場（V0）對盤中高低價出場（V1）的診斷性重算。

不訓練任何模型；只載入存檔模型，在 split_overlay_data() 的 test 切片上用原評估器重跑。
事前宣告見 AGENT_TASKS.md「T-019 事前宣告」。
"""
import json

import numpy as np
import os
import sys
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

from barrier_final_train import FINAL_PARAMS
from barrier_meta_overlay import (
    evaluate_df,
    load_final_model,
    load_meta_overlay_model,
    overlay_params,
    predict_overlay_risk_mult,
    split_overlay_data,
)


def stats_row(name, variant, extra_cost, s):
    return {"system": name, "variant": variant, "extra_cost": extra_cost, "trades": s["trades"],
            "win_rate": round(s["win_rate"], 4) if "win_rate" in s else None,
            "profit_factor": round(s["profit_factor"], 4), "balance": round(s["balance"], 2),
            "max_drawdown": round(s["max_drawdown"], 2), "tp": s["take_profit_exits"], "sl": s["stop_loss_exits"],
            "timeout": s["timeout_exits"], "forced": s["forced_exits"]}


def main(out_dir):
    _, features, _, _, _, test_df = split_overlay_data()
    probs = load_final_model().predict_proba(test_df[features]).astype("float32")
    meta_model, config = load_meta_overlay_model()
    rule = tuple(float(v) for v in config["risk_rule"])
    risk_mult, _ = predict_overlay_risk_mult(meta_model, test_df, probs, config["regime_features"], rule)
    overlay = overlay_params()
    overlay["risk_per_trade"] = float(config["risk_per_trade"])
    hl = {"highs": test_df["HIGH"].to_numpy(float), "lows": test_df["LOW"].to_numpy(float)}
    gap = {"opens": test_df["OPEN"].to_numpy(float)}
    spread = {"spread_points_values": test_df["SPREAD"].to_numpy(float)}

    rows = []
    for variant, extra in (("V0", {}), ("V1", hl), ("V2a_gap", {**hl, **gap}), ("V2b_spread", {**hl, **spread}),
                           ("V2", {**hl, **gap, **spread})):
        for cost in (5.0, 10.0):
            for name, params, mult in (("baseline", FINAL_PARAMS, None), ("overlay", overlay, risk_mult)):
                p = {**params, "extra_cost_points": cost}
                s = evaluate_df_hl(p, test_df, probs, mult, extra)
                rows.append(stats_row(name, variant, cost, s))
    period = [str(test_df["TIME_DT"].iloc[0]), str(test_df["TIME_DT"].iloc[-1])]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps({"test_period": period, "rows": rows}, indent=2), encoding="utf-8")
    spreads = test_df["SPREAD"].to_numpy(float)
    print("bar SPREAD points: median", float(np.median(spreads)), "share <= 0:", float((spreads <= 0).mean()))
    print("test period", period)
    for r in rows:
        print(r)


def evaluate_df_hl(params, df, probs, mult, hl):
    if not hl:  # V0 goes through the original wrapper unchanged
        return evaluate_df(params, df, probs, mult)
    from barrier_classifier_strategy import evaluate
    import numpy as np
    return evaluate(params, df["CLOSE"].to_numpy(dtype=np.float64), df["ATR"].to_numpy(dtype=np.float64), probs,
                    hours=df["TIME_DT"].dt.hour.to_numpy(dtype=np.int16),
                    weekdays=df["TIME_DT"].dt.dayofweek.to_numpy(dtype=np.int8),
                    dates=df["TIME_DT"].dt.date.to_numpy(), rsi_values=df["M1_RSI"].to_numpy(dtype=np.float64),
                    entry_risk_mult=mult, **hl)


if __name__ == "__main__":
    main(sys.argv[1])
