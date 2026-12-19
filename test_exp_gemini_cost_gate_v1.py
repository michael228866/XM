"""Extra tests for exp_gemini_cost_gate_v1 kept outside its preregistered hash (E-037 locks the module bytes)."""
import unittest

import numpy as np
import pandas as pd

import exp_gemini_cost_gate_v1 as x


class CrossHourWait(unittest.TestCase):
    def test_threshold_is_fixed_at_the_decision_hour(self):
        # decision 22:59; 22h median 30, 23h median 10; quotes 40, 20, 40 -> the 22h threshold (30) picks 23:00 (20)
        t = pd.date_range("2026-06-02 22:58", periods=5, freq="1min")
        m1 = pd.DataFrame({"TIME_DT": t, "Q": [50.0, 40.0, 20.0, 40.0, 5.0]})
        d = x.ns(pd.Series([t[1]]))
        self.assertEqual(x.wait_entry(m1, d, np.array([30.0]), 3).tolist(), [2])
        self.assertEqual(x.wait_entry(m1, d, np.array([10.0]), 3).tolist(), [-1])

    def test_module_selftest(self):
        x.selftest()


if __name__ == "__main__":
    unittest.main()
