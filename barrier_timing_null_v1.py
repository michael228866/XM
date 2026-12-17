"""T-025: is barrier's baseline PF model timing, or drift + filters + exits? (pre-declared, AGENT_TASKS.md 71ce5d4)

Same data/params/V2 semantics as T-022. Null: model probabilities circularly shifted by k bars (k uniform in
[1440, N-1440], 500 draws, seed 20261217); filters, guards and exits unchanged. Diagnostic on seen dev data.
  python barrier_timing_null_v1.py <out_dir> [draws]
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

from barrier_final_train import FINAL_PARAMS
from barrier_meta_overlay import (load_final_model, load_meta_overlay_model, overlay_params,
                                  predict_overlay_risk_mult, split_overlay_data)
from barrier_recheck_v1 import evaluate_df_hl

SEED, MIN_SHIFT = 20261217, 1440


def pf(s):
    return round(float(s["profit_factor"]), 4)


def main(out_dir, draws=500):
    _, features, _, _, _, df = split_overlay_data()
    probs = load_final_model().predict_proba(df[features]).astype("float32")
    meta_model, config = load_meta_overlay_model()
    rule = tuple(float(v) for v in config["risk_rule"])
    mult, _ = predict_overlay_risk_mult(meta_model, df, probs, config["regime_features"], rule)
    mult = np.asarray(mult)
    ov = {**overlay_params(), "risk_per_trade": float(config["risk_per_trade"])}
    v2 = {"highs": df["HIGH"].to_numpy(float), "lows": df["LOW"].to_numpy(float), "opens": df["OPEN"].to_numpy(float),
          "spread_points_values": df["SPREAD"].to_numpy(float)}
    n = len(df)
    run = lambda params, cost, p, m=None: evaluate_df_hl({**params, "extra_cost_points": cost}, df, p, m, v2)

    obs = {c: run(FINAL_PARAMS, c, probs) for c in (5.0, 10.0)}
    always = np.zeros_like(probs); always[:, 1] = 1.0
    res = {"n_bars": n, "period": [str(df["TIME_DT"].iloc[0]), str(df["TIME_DT"].iloc[-1])],
           "observed": {str(c): {"pf": pf(s), "trades": s["trades"], "balance": round(s["balance"], 2)}
                        for c, s in obs.items()},
           "always_signal": {str(c): (lambda s: {"pf": pf(s), "trades": s["trades"]})(run(FINAL_PARAMS, c, always))
                             for c in (5.0, 10.0)},
           "overlay_observed": {str(c): pf(run(ov, c, probs, mult)) for c in (5.0, 10.0)}}
    rng = np.random.default_rng(SEED)
    ks = rng.integers(MIN_SHIFT, n - MIN_SHIFT + 1, size=draws)
    null = {"5.0": [], "10.0": [], "trades5": [], "overlay5": []}
    t0 = time.time()
    for i, k in enumerate(ks):
        p = np.roll(probs, k, axis=0)
        s5 = run(FINAL_PARAMS, 5.0, p)
        null["5.0"].append(pf(s5)); null["trades5"].append(s5["trades"])
        null["10.0"].append(pf(run(FINAL_PARAMS, 10.0, p)))
        null["overlay5"].append(pf(run(ov, 5.0, p, np.roll(mult, k))))
        if i == 0:
            print(f"one draw {time.time() - t0:.1f}s", flush=True)
    for c in ("5.0", "10.0"):
        a = np.array(null[c])
        res[f"null_{c}"] = {"p05": float(np.quantile(a, .05)), "p50": float(np.median(a)),
                            "p95": float(np.quantile(a, .95)), "mean": float(a.mean()),
                            "p_one_sided": float((1 + (a >= res["observed"][c]["pf"]).sum()) / (1 + len(a)))}
    a = np.array(null["overlay5"])
    res["null_overlay_5.0"] = {"p50": float(np.median(a)), "p95": float(np.quantile(a, .95)),
                               "p_one_sided": float((1 + (a >= res["overlay_observed"]["5.0"]).sum()) / (1 + len(a)))}
    res["null_trades5"] = {"p05": float(np.quantile(null["trades5"], .05)), "p50": float(np.median(null["trades5"])),
                           "p95": float(np.quantile(null["trades5"], .95))}
    res["verdict"] = ("model timing adds value (dev evidence)" if res["null_5.0"]["p_one_sided"] <= 0.05
                      else "not distinguishable from drift + filters + exits")
    res["draws"] = {"n": int(draws), "shifts": ks.tolist(), "pf5": null["5.0"], "pf10": null["10.0"],
                    "trades5": null["trades5"], "overlay_pf5": null["overlay5"]}
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "draws"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 500)
