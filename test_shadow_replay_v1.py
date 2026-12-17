"""Offline tests for shadow_replay_v1; MT5 and XGBoost are faked like the gemini foundation tests."""
import sys
import types
import unittest
from unittest.mock import patch

import pandas as pd

from test_demo_trading_foundation_v1 import FakeMT5

with patch.dict(sys.modules, {"MetaTrader5": FakeMT5(), "xgboost": types.ModuleType("xgboost")}):
    import shadow_replay_v1 as replay


def frame(times, opens, highs, lows):
    return pd.DataFrame({"TIME_DT": pd.to_datetime(times, utc=True), "OPEN": opens,
                         "HIGH": highs, "LOW": lows, "CLOSE": opens})


class ShadowReplayTests(unittest.TestCase):
    def test_forming_bars_are_never_visible(self):
        m1 = frame(["2026-10-01 11:58", "2026-10-01 11:59", "2026-10-01 12:00"], [1, 2, 3], [1, 2, 3], [1, 2, 3])
        h1 = frame(["2026-10-01 10:00", "2026-10-01 11:00", "2026-10-01 12:00"], [1, 2, 3], [1, 2, 3], [1, 2, 3])
        bars = replay.ClosedBars({"M1": m1, "H1": h1})
        bars.now = pd.Timestamp("2026-10-01 12:00", tz="UTC")  # decision for the 11:59 M1 bar
        self.assertEqual(bars("GOLD#", replay.TIMEFRAMES["M1"], 400)["OPEN"].tolist(), [1, 2])
        self.assertEqual(bars("GOLD#", replay.TIMEFRAMES["H1"], 80)["OPEN"].tolist(), [1, 2])
        bars.now = pd.Timestamp("2026-10-01 11:30", tz="UTC")
        self.assertEqual(bars("GOLD#", replay.TIMEFRAMES["H1"], 80)["OPEN"].tolist(), [1])
        bars.now = pd.Timestamp("2026-10-01 10:30", tz="UTC")
        self.assertIsNone(bars("GOLD#", replay.TIMEFRAMES["H1"], 80))
        # training alignment (T-008): the H1 bar closing exactly at the clock is one minute too new; M1 unaffected
        bars.now, bars.htf_lag = pd.Timestamp("2026-10-01 12:00", tz="UTC"), pd.Timedelta(minutes=1)
        self.assertEqual(bars("GOLD#", replay.TIMEFRAMES["M1"], 400)["OPEN"].tolist(), [1, 2])
        self.assertEqual(bars("GOLD#", replay.TIMEFRAMES["H1"], 80)["OPEN"].tolist(), [1])

    def test_exit_rules(self):
        times = pd.date_range("2026-10-01 10:00", periods=100, freq="min", tz="UTC")
        flat = [100.0] * 100
        cases = {  # bar index -> (high, low, open) override, expected (reason, exit price)
            "tp": ({3: (102.5, 99.5, 100.0)}, ("tp", 102.0)),
            "sl": ({3: (100.5, 98.0, 100.0)}, ("sl", 99.0)),
            "both_same_bar_stop_first": ({3: (103.0, 98.0, 100.0)}, ("sl", 99.0)),
            "gap_through_sl_fills_at_open": ({3: (97.0, 96.0, 96.5)}, ("sl", 96.5)),
            "timeout_at_open_after_90_min": ({}, ("timeout", 100.0)),
        }
        for name, (overrides, expected) in cases.items():
            highs, lows, opens = list(flat), list(flat), list(flat)
            for i, (high, low, open_) in overrides.items():
                highs[i], lows[i], opens[i] = high, low, open_
            result = replay.simulate_exit(frame(times, opens, highs, lows), 100.0, 1.0, 2.0)
            self.assertEqual((result["exit_reason"], result["exit_price"]), expected, name)
        self.assertEqual(result["exit_time"], times[90])
        self.assertEqual(replay.simulate_exit(frame(times[:5], flat[:5], flat[:5], flat[:5]),
                                              100.0, 1.0, 2.0)["exit_reason"], "data_end")



class ExecuteBoundaryTests(unittest.TestCase):
    """T-005 (Codex review): exit-minute occupancy, the 15-min cooldown edge, spread limit with extra cost."""

    def setUp(self):
        self.times = pd.date_range("2026-10-01 10:00", periods=200, freq="min", tz="UTC")
        self.flat = [100.0] * 200

    def market(self, highs=None, lows=None, spread=20.0):
        h, lo = list(self.flat), list(self.flat)
        for i, v in (highs or {}).items():
            h[i] = v
        for i, v in (lows or {}).items():
            lo[i] = v
        m1 = frame(self.times, self.flat, h, lo)
        m1["SPREAD"] = spread
        return m1

    def scored(self, rows):
        return pd.DataFrame({"i": rows, "bar_time": self.times[rows], "replay_buy_prob": 0.9,
                             "rsi": 60.0, "atr": 1.0})

    def run_exec(self, m1, rows, **kw):
        sc = self.scored(rows)
        return replay.execute(m1, sc, pd.Series(True, index=sc.index).to_numpy(), **kw)

    def test_exit_minute_still_holds_the_position(self):
        m1 = self.market(highs={5: 102.0})  # entry 100.2 at bar 1, TP 101.7 hit inside bar 5
        legacy = self.run_exec(m1, [0, 4])  # 2nd decision is at bar 5's open == exit_time
        strict = self.run_exec(m1, [0, 4], exit_occupies_bar=True)
        self.assertEqual(legacy["exit_reason"].tolist()[0], "tp")
        self.assertEqual(len(legacy), 2)
        self.assertEqual(len(strict), 1)

    def test_timeout_frees_its_minute(self):
        m1 = self.market()
        m1.loc[91, "OPEN"] = 100.5  # entry 100.2 at bar 1; 90-min timeout at bar 91's open, a win, so no cooldown
        strict = self.run_exec(m1, [0, 90], exit_occupies_bar=True)
        self.assertEqual(strict["exit_reason"].tolist()[0], "timeout")
        self.assertGreater(strict["r"].iloc[0], 0)
        self.assertEqual(len(strict), 2)  # decides at bar 91's open, after the timeout filled there

    def test_loss_cooldown_edge(self):
        m1 = self.market(lows={5: 98.0})  # SL exit, exit_time = bar 5
        blocked = self.run_exec(m1, [0, 18], exit_occupies_bar=True)  # decision bar 19: 14 min after
        allowed = self.run_exec(m1, [0, 19], exit_occupies_bar=True)  # decision bar 20: 15 min after
        self.assertEqual(blocked["exit_reason"].tolist()[0], "sl")
        self.assertEqual(len(blocked), 1)
        self.assertEqual(len(allowed), 2)

    def test_extra_cost_counts_toward_spread_limit(self):
        m1 = self.market(spread=40.0)  # TP 1.5 -> limit 45 points; 40 passes, 40 + 8.5 does not
        self.assertEqual(len(self.run_exec(m1, [0])), 1)
        self.assertEqual(len(self.run_exec(m1, [0], entry_cost=0.085)), 0)


if __name__ == "__main__":
    unittest.main()
