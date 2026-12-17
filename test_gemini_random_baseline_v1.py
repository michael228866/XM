"""Offline: FastExecutor must take the same trades as shadow_replay_v1.execute, also on MT5's second-resolution times."""
import sys
import types
import unittest
from unittest.mock import patch

import pandas as pd

from test_demo_trading_foundation_v1 import FakeMT5
import test_shadow_replay_v1 as tsr

with patch.dict(sys.modules, {"MetaTrader5": FakeMT5(), "xgboost": types.ModuleType("xgboost")}):
    import gemini_random_baseline_v1 as rb
    import shadow_replay_v1 as sr


class FastExecutorTests(unittest.TestCase):
    def test_matches_execute_on_second_resolution_times(self):
        helper = tsr.ExecuteBoundaryTests()
        helper.setUp()
        helper.times = helper.times.as_unit("s")  # what pd.to_datetime(unit="s") gives under pandas 3
        m1 = helper.market(highs={5: 102.0, 30: 102.0}, lows={50: 98.0})
        scored = helper.scored([0, 2, 4, 10, 40, 55, 60, 70])
        signal = pd.Series(True, index=scored.index).to_numpy()
        ref = sr.execute(m1, scored, signal, exit_occupies_bar=True)
        fast = rb.FastExecutor(m1, scored, 0.0)
        taken = fast.run(range(len(scored)))
        self.assertGreater(len(ref), 1)
        self.assertEqual(scored["bar_time"].iloc[taken].tolist(), ref["bar_time"].tolist())


if __name__ == "__main__":
    unittest.main()
