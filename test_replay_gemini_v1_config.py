"""Offline test for replay_gemini_v1_config: MT5 and XGBoost faked, v1 module stubbed."""
import sys
import types
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from test_demo_trading_foundation_v1 import FakeMT5

with patch.dict(sys.modules, {"MetaTrader5": FakeMT5(), "xgboost": types.ModuleType("xgboost")}):
    import replay_gemini_v1_config as rv


class FakeModel:
    def __init__(self, buy):
        self.buy = buy

    def predict_proba(self, feat):
        return np.array([[0.1, self.buy, 0.9 - self.buy]])


class ReplayV1Tests(unittest.TestCase):
    def setUp(self):
        times = pd.date_range("2026-06-01 08:00", periods=400, freq="min", tz="UTC")  # Monday
        flat = np.full(len(times), 100.0)
        self.m1 = pd.DataFrame({"TIME_DT": times, "OPEN": flat, "HIGH": flat, "LOW": flat, "CLOSE": flat,
                                "SPREAD": np.full(len(times), 20.0)})
        feat = pd.DataFrame({"M1_RSI": [60.0], "ATR": [1.0]})
        self.v1 = types.SimpleNamespace(
            ALLOWED_ENTRY_HOURS={8}, ALLOWED_ENTRY_WEEKDAYS={0}, MAX_OPEN_POSITIONS=2, CONF_THRESHOLD=0.525,
            EXCLUDED_RSI_RANGES=[(35.0, 45.0)], MAX_SPREAD_POINTS=45, SL_ATR_MULT=2.0, TP_ATR_MULT=1.3,
            MIN_SL_PRICE=0.6, MIN_TP_PRICE=1.5, MAX_HOLD_MINUTES=180,
            get_current_features=lambda regime: (feat, None, None),
            get_meta_quality_and_risk_mult=lambda *a: (1.45, 0.7))

    def run_replay(self, buy):
        start, end = self.m1["TIME_DT"].iloc[0], self.m1["TIME_DT"].iloc[60]
        return rv.replay(self.v1, FakeModel(buy), None, None, {"M1": self.m1}, start, end)[1]

    def test_at_most_two_open_positions_on_flat_prices(self):
        trades = self.run_replay(0.6)
        # Flat prices never touch TP/SL, so both trades time out after 180 min and block the rest of the hour.
        self.assertEqual(len(trades), 2)
        self.assertEqual(trades["exit_reason"].tolist(), ["timeout", "timeout"])
        self.assertEqual(trades["risk_mult"].tolist(), [1.45, 1.45])

    def test_before_tp_switch_one_position_and_tp_1_1(self):
        self.m1["TIME_DT"] = pd.date_range("2026-05-25 08:00", periods=400, freq="min", tz="UTC")  # Monday
        trades = self.run_replay(0.6)
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades["tp_distance"].tolist(), [1.5])  # max(1.0 ATR * 1.1, MIN_TP_PRICE 1.5)
        self.v1.MIN_TP_PRICE = 0.0
        self.assertAlmostEqual(self.run_replay(0.6)["tp_distance"].iloc[0], 1.1)

    def test_below_threshold_never_enters(self):
        self.assertEqual(len(self.run_replay(0.50)), 0)



class StrictExitMinuteTests(unittest.TestCase):
    setUp = ReplayV1Tests.setUp
    def test_exit_minute_still_holds_the_position(self):
        self.m1["TIME_DT"] = pd.date_range("2026-05-25 08:00", periods=400, freq="min", tz="UTC")  # one position
        self.m1.loc[5, "HIGH"] = 102.0  # entry 100.2 at bar 1, TP 101.7 hit inside bar 5
        start, end = self.m1["TIME_DT"].iloc[0], self.m1["TIME_DT"].iloc[60]
        run = lambda strict: rv.replay(self.v1, FakeModel(0.6), None, None, {"M1": self.m1}, start, end, strict)[1]
        legacy, strict = run(False), run(True)
        self.assertEqual(legacy["exit_reason"].iloc[0], "tp")
        self.assertEqual(legacy["bar_time"].iloc[1], self.m1["TIME_DT"].iloc[4])  # re-enters at bar 5's open
        self.assertEqual(strict["bar_time"].iloc[1], self.m1["TIME_DT"].iloc[5])

    def test_timeout_frees_its_minute(self):
        self.m1["TIME_DT"] = pd.date_range("2026-05-25 08:00", periods=400, freq="min", tz="UTC")  # one position
        start, end = self.m1["TIME_DT"].iloc[0], self.m1["TIME_DT"].iloc[300]
        self.v1.ALLOWED_ENTRY_HOURS = {8, 9, 10, 11, 12, 13}
        strict = rv.replay(self.v1, FakeModel(0.6), None, None, {"M1": self.m1}, start, end, True)[1]
        self.assertEqual(strict["exit_reason"].iloc[0], "timeout")  # flat prices: 180 min hold, exits at bar 181's open
        self.assertEqual(strict["bar_time"].iloc[1], self.m1["TIME_DT"].iloc[180])  # decides at that open, enters


if __name__ == "__main__":
    unittest.main()
