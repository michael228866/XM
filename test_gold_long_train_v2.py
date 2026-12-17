"""Offline tests for gold_long_train_v2 on synthetic bars: training features must equal gemini's live features."""
import sys
import types
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from test_demo_trading_foundation_v1 import FakeMT5

with patch.dict(sys.modules, {"MetaTrader5": FakeMT5(), "xgboost": types.ModuleType("xgboost")}):
    import gold_long_train_v2 as v2
    import shadow_replay_v1 as sr

FREQ = {"Monthly": "MS", "Weekly": "W-MON", "Daily": "D"}


def bars(times, rng, start_price=2000.0):
    close = start_price + np.cumsum(rng.normal(0, 1.0, len(times)))
    open_ = np.concatenate([[start_price], close[:-1]])
    return pd.DataFrame({"TIME_DT": times, "OPEN": open_, "HIGH": np.maximum(open_, close) + 0.3,
                         "LOW": np.minimum(open_, close) - 0.3, "CLOSE": close,
                         "TICK_VOLUME": 100, "SPREAD": 20.0})


def market(seed=7):
    """Two sessions of M1 with a 7-minute hole and an overnight gap, plus every higher timeframe gemini reads."""
    rng = np.random.default_rng(seed)
    day1 = pd.date_range("2026-03-03 05:00", "2026-03-03 23:59", freq="min", tz="UTC")
    day1 = day1[~((day1 >= "2026-03-03 10:00") & (day1 < "2026-03-03 10:07"))]
    day2 = pd.date_range("2026-03-04 01:05", "2026-03-04 09:00", freq="min", tz="UTC")
    m1 = bars(day1.append(day2), rng)
    higher = {}
    for name in sr.TIMEFRAMES:
        if name == "M1":
            continue
        freq = FREQ.get(name) or (f"{name[1:]}h" if name[0] == "H" else f"{name[1:]}min")
        times = pd.date_range(end="2026-03-04 09:00", periods=140 if name in FREQ else 2000, freq=freq, tz="UTC")
        higher[name] = bars(times, rng)
    return m1, higher


class FeatureAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.m1, self.higher = market()
        self.frame, self.features = v2.build_feature_frame_v2(self.m1, self.higher)
        self.rows = v2.parity_rows(self.frame, self.features, np.random.default_rng(1), per_group=40)

    def test_every_row_group_matches_live(self):
        for name, rows in self.rows.items():
            self.assertGreater(len(rows), 0, name)
            result = v2.live_parity(self.frame, self.features, self.m1, self.higher, rows)
            self.assertTrue(result["pass"], (name, result))
            self.assertEqual(result["live_missing"], 0, name)

    def test_old_whole_row_shift_fails_parity(self):
        old = self.frame.copy()
        old[self.features] = old[self.features].shift(1)  # gold_recent_walk_forward.py:145
        result = v2.live_parity(old, self.features, self.m1, self.higher, self.rows["any"])
        self.assertFalse(result["pass"])

    def test_no_feature_uses_a_bar_unclosed_at_decision(self):
        rng = np.random.default_rng(3)
        for r in self.rows["any"][:10]:
            decision = self.frame["DECISION_DT"].iloc[r]
            m1 = self.m1.copy()
            later = (m1["TIME_DT"] + pd.Timedelta(minutes=1)) > decision
            m1.loc[later, ["OPEN", "HIGH", "LOW", "CLOSE"]] += rng.normal(0, 50, (later.sum(), 1))
            higher = {}
            for name, h in self.higher.items():
                h = h.copy()
                later = (h["TIME_DT"] + sr.bar_duration(name)) > decision
                h.loc[later, "CLOSE"] *= -1  # flips every trend that could leak
                higher[name] = h
            frame, _ = v2.build_feature_frame_v2(m1, higher)
            np.testing.assert_array_equal(frame[self.features].iloc[r].to_numpy(float),
                                          self.frame[self.features].iloc[r].to_numpy(float))

    def test_hour_close_uses_the_bar_that_just_closed(self):
        r = int(np.flatnonzero((self.frame["TIME_DT"] == pd.Timestamp("2026-03-03 15:59", tz="UTC")).to_numpy())[0])
        h1 = self.higher["H1"]
        upto = h1[h1["TIME_DT"] <= pd.Timestamp("2026-03-03 15:00", tz="UTC")]["CLOSE"]  # 15:00 bar closes at 16:00
        expected = 1.0 if upto.iloc[-1] > upto.rolling(20).mean().iloc[-1] else -1.0
        self.assertEqual(self.frame["H1_TREND"].iloc[r], expected)


class ExecutionTests(unittest.TestCase):
    def test_hold_counts_minutes_across_a_gap(self):
        times = pd.date_range("2026-03-03 09:00", periods=60, freq="min", tz="UTC")
        times = times[(times < "2026-03-03 09:10") | (times >= "2026-03-03 09:40")]  # 30-min hole
        flat = np.full(len(times), 2000.0)
        m1 = pd.DataFrame({"TIME_DT": times, "OPEN": flat, "HIGH": flat, "LOW": flat, "CLOSE": flat, "SPREAD": 20.0})
        scored = pd.DataFrame({"i": [0], "bar_time": [times[0]], "replay_buy_prob": [0.9], "rsi": [60.0], "atr": [1.0]})
        t = v2.execute(m1, scored, np.array([True]), 0.6, 1.3, 1.6, 15, 0.0, {})
        self.assertEqual(t["exit_reason"].iloc[0], "timeout")
        self.assertEqual(t["exit_time"].iloc[0], pd.Timestamp("2026-03-03 09:40", tz="UTC"))  # 3 rows, not 15
        self.assertIs(sr.gemini, v2.gemini)  # rule override is undone

    def test_stress_is_ten_points_over_base(self):
        self.assertAlmostEqual((v2.BASE_ENTRY_COST + v2.STRESS_EXTRA - v2.BASE_ENTRY_COST) / v2.gemini.PRICE_PER_POINT, 10.0)



SMOKE = """
import json, tempfile
from pathlib import Path
import gold_long_train_v2 as v2  # real MetaTrader5 / xgboost (no terminal needed: bars are injected)
import test_gold_long_train_v2 as t
m1, higher = t.market()
config = {"start": "2026-03-03 07:00", "validation_start": "2026-03-03 13:00", "test_start": "2026-03-03 18:00",
          "end": "2026-03-04 05:00", "seed": 1, "n_estimators": 5,
          "incumbent_model": "gold_long_recent_candidate_xgb.json",  # read-only
          "grid": {"thresholds": [0.3, 0.5], "tp_atr": [1.3], "sl_atr": [1.6], "max_hold": [90],
                   "sessions": {"all": [list(range(24)), [0, 1, 2, 3, 4]]}}}
with tempfile.TemporaryDirectory() as d:
    metrics = v2.run_training(d, config, m1, higher)
    files = sorted(p.name for p in Path(d).iterdir())
print(json.dumps({"files": files, "parity": all(p["pass"] for p in metrics["parity"].values()),
                  "stress": "test_stress_plus10" in metrics,
                  "incumbent": metrics["incumbent"]["rules"]["threshold"] == v2.gemini.CONF_THRESHOLD}))
"""


class SmokeTests(unittest.TestCase):
    def test_run_training_end_to_end_on_synthetic_bars(self):
        import json
        import subprocess

        # own process: the fakes above and the real xgboost/scipy stack cannot share one interpreter
        out = subprocess.run([sys.executable, "-B", "-c", SMOKE], capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        result = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertEqual(result, {"files": ["candidates.csv", "metrics.json", "model.json", "report.md"], "parity": True,
                                  "stress": True, "incumbent": True})

if __name__ == "__main__":
    unittest.main()
