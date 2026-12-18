"""T-036 (descriptive): barrier account size vs the 0.01-lot floor (round down, skip below 0.01).
Pre-declared in AGENT_TASKS.md. Reuses the T-033 port.
  python account_size_floor_v1.py <out_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from sizing_risk_ablation_v1 import GUARDS, INIT, RISK, load, metrics, sim, standalone

SIZES = (1000, 2000, 5000, 10000, 25000)


def main(out_dir):
    P, df, probs, a = load()
    times = pd.DatetimeIndex(df["TIME_DT"]).tz_localize(None) if df["TIME_DT"].dt.tz is not None else pd.DatetimeIndex(df["TIME_DT"])
    days_all = pd.DatetimeIndex(np.unique(times.normalize()))
    years = (times[-1] - times[0]) / pd.Timedelta(days=365.25)
    S_idx = np.flatnonzero(a["base"] & ~a["base_prev"])
    unit_lot = INIT * RISK / float(np.median(standalone(a, P, S_idx)["stop_cost"]))
    rules = {"original_PCT_all": ("PCT", set(GUARDS)), "PCT_none": ("PCT", set()), "USD_none": ("USD", set()), "LOT_none": ("LOT", set())}
    rows = []
    for init in SIZES:
        for name, (sz, on) in rules.items():
            lot = unit_lot * init / INIT
            out = {}
            for rnd in (False, True):
                if sz == "LOT" and rnd:
                    lot_r = np.floor(lot * 100 + 1e-9) / 100
                    res = sim(a, P, sz, on, unit_lot=lot_r, init=init) if lot_r >= 0.01 else None
                else:
                    res = sim(a, P, sz, on, unit_lot=lot, init=init, lot_round=rnd)
                if res is None:
                    out[rnd] = {"trades": 0, "note": "fixed lot below 0.01"}
                    continue
                m, _ = metrics(res, times, a["close"], days_all, init, years)
                out[rnd] = {"trades": m["trades"], "skipped_min_lot": m["episodes"].get("min_lot", 0), "pf": m["pf"],
                            "net_over_init": round(m["net_usd"] / init, 4), "max_dd_pct": m["max_dd_pct"],
                            "sharpe": m["sharpe_daily_ann"]}
            row = {"init": init, "rule": name, "fractional": out[False], "rounded": out[True]}
            rows.append(row)
            print(json.dumps(row), flush=True)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "result.json").write_text(json.dumps({"unit_lot_per_1000": round(unit_lot, 5), "rows": rows}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
