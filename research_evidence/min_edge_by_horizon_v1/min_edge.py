"""T-044 (descriptive): break-even directional accuracy by holding horizon under XM GOLD# costs and swap.
    .venv\\Scripts\\python.exe -B research_evidence/min_edge_by_horizon_v1/min_edge.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
M1 = ROOT / "training_runs/20261218T085516Z_gold_long_train_v2/raw_bars/M1.csv.gz"
END = pd.Timestamp("2026-12-12")
TICK_OVER_BAR, EXTRA = 1.178, 0.085           # E-015 2026 tick/bar factor; tick/bar gap + slippage (USD/oz)
SWAP_LONG_BP, SWAP_SHORT_BP = -1.682, 0.400   # per server night, share of price (T-026); Wed->Thu x3
HORIZONS = {"15m": 15, "60m": 60, "4h": 240, "1d": 1440, "5d": 7200}


def nights(a, b):
    """Server midnights crossed between a and b, Wednesday->Thursday counted 3 times (day 0 = Thursday 1970-01-01)."""
    da, db = (a - pd.Timestamp("1970-01-01")).days, (b - pd.Timestamp("1970-01-01")).days
    return db - da + 2 * (db // 7 - da // 7)


def main():
    m = pd.read_csv(M1, usecols=["OPEN", "HIGH", "LOW", "CLOSE", "SPREAD", "TIME_DT"])
    m["t"] = pd.to_datetime(m["TIME_DT"]).dt.tz_localize(None)  # server clock (stored with a UTC tag)
    m = m[m["t"] < END + pd.Timedelta(days=8)].reset_index(drop=True)
    tr = np.maximum(m["HIGH"] - m["LOW"], np.maximum((m["HIGH"] - m["CLOSE"].shift()).abs(), (m["LOW"] - m["CLOSE"].shift()).abs()))
    m["ATR14"] = tr.rolling(14).mean()
    t = m["t"].to_numpy()
    starts = np.flatnonzero((m["t"] < END).to_numpy() & (m["t"].dt.minute % 15 == 0).to_numpy() & m["ATR14"].notna().to_numpy())
    starts = starts[starts + 1 < len(m)]
    rows = []
    for name, h in HORIZONS.items():
        entry_i = starts + 1
        exit_t = t[entry_i] + np.timedelta64(h, "m")
        exit_i = np.searchsorted(t, exit_t)  # first bar opening at/after entry + h
        ok = exit_i < len(m)
        # skip windows that land far beyond the target (weekend / holiday gap > 2 days past target)
        ok &= (t[np.minimum(exit_i, len(m) - 1)] - exit_t) <= np.timedelta64(2, "D")
        e, x = entry_i[ok], exit_i[ok]
        p0, p1 = m["OPEN"].to_numpy()[e], m["OPEN"].to_numpy()[x]
        cost = m["SPREAD"].to_numpy()[e] * 0.01 * TICK_OVER_BAR + EXTRA
        n = np.array([nights(pd.Timestamp(a), pd.Timestamp(b)) for a, b in zip(t[e], t[x])]) if h >= 240 else \
            ((t[x].astype("datetime64[D]") > t[e].astype("datetime64[D]")).astype(int))
        r = p1 - p0
        swap_long = n * SWAP_LONG_BP * 1e-4 * p0   # negative = paid
        swap_short = n * SWAP_SHORT_BP * 1e-4 * p0
        year = pd.DatetimeIndex(t[e]).year
        df = pd.DataFrame({"year": year, "absr": np.abs(r), "r": r, "cost": cost, "sl": 1.6 * m["ATR14"].to_numpy()[e],
                           "swap_long": swap_long, "swap_short": swap_short})
        for y, g in [("all", df)] + list(df.groupby("year")):
            ea = g["absr"].mean()
            cl = g["cost"].mean() - g["swap_long"].mean()       # long pays swap
            cs = g["cost"].mean() - g["swap_short"].mean()      # short receives swap
            rows.append({"horizon": name, "year": y, "n": int(len(g)), "mean_abs_move": round(ea, 3), "sd_move": round(g["r"].std(), 3),
                         "mean_move": round(g["r"].mean(), 4), "spread_cost": round(g["cost"].mean(), 3),
                         "swap_long": round(g["swap_long"].mean(), 3), "swap_short": round(g["swap_short"].mean(), 3),
                         "cost_over_abs_move_long": round(cl / ea, 4), "breakeven_accuracy_long": round(0.5 + cl / (2 * ea), 4),
                         "breakeven_accuracy_short": round(0.5 + cs / (2 * ea), 4),
                         "cost_over_1p6atr": round(g["cost"].mean() / g["sl"].mean(), 4) if h <= 240 else None})
    out = pd.DataFrame(rows)
    here = Path(__file__).parent
    out.to_csv(here / "min_edge_by_horizon.csv", index=False)
    print(out[out["year"] == "all"].to_string(index=False))
    print(out[out["year"] != "all"][["horizon", "year", "n", "mean_abs_move", "spread_cost", "breakeven_accuracy_long", "breakeven_accuracy_short"]].to_string(index=False))


if __name__ == "__main__":
    main()
