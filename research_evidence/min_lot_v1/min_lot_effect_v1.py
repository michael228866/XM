"""T-039 (descriptive, no outcomes used): share of gemini signals skipped / rounded up by the 0.01 minimum lot.

Uses only sl_distance from the T-009 strict replay (2026-05-18..12-11, 537 trades) and gemini.normalize_lot's rule
(raw < 0.01: round up to 0.01 if raw*1.5 >= 0.01, else skip; else floor to step 0.001). PnL/R columns are not read.
Run: .venv\\Scripts\\python.exe -B research_evidence\\min_lot_v1\\min_lot_effect_v1.py
"""
import json
import numpy as np
import pandas as pd

SRC = "forward_reports/20261217_130439_t009_replay_v1_strict/trades.csv"
sl = pd.read_csv(SRC, usecols=["sl_distance"])["sl_distance"].to_numpy()
out = {"source": SRC, "n": int(len(sl)), "sl_percentiles_5_25_50_75_95": np.percentile(sl, [5, 25, 50, 75, 95]).round(3).tolist(),
       "rows": []}
for balance in (300, 500, 800, 1000, 1500, 1781, 2500, 5000):
    for risk in (0.0025, 0.005, 0.01, 0.02):
        raw = balance * risk / (sl * 100.0)          # GOLD#: 1.0 lot x $1 move = $100
        skip = raw * 1.5 < 0.01
        up = (raw < 0.01) & ~skip
        lot = np.where(skip, np.nan, np.where(up, 0.01, np.floor(raw / 0.001 + 1e-9) * 0.001))
        real = lot * sl * 100.0 / (balance * risk)
        out["rows"].append({"balance": balance, "effective_risk": risk, "skip_pct": round(100 * skip.mean(), 1),
                            "roundup_pct": round(100 * up.mean(), 1),
                            "skipped_sl_median": round(float(np.median(sl[skip])), 2) if skip.any() else None,
                            "kept_sl_median": round(float(np.median(sl[~skip])), 2),
                            "real_risk_mult_max": round(float(np.nanmax(real)), 3)})
print(json.dumps(out, indent=1))
