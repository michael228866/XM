"""T-015 self-checks: gapped stops re-priced at the exit bar's open; verdict withheld without reproduction or trades."""
import unittest

import numpy as np
import pandas as pd

import h1c_gap_fill_check_v1 as g


class GapFillTests(unittest.TestCase):
    def frame(self, opens):
        return pd.DataFrame({"TIME_DT": pd.date_range("2026-01-02", periods=len(opens), freq="h"), "OPEN": opens,
                             "SPREAD": 0.0, "ATR": 1.0})

    def test_gapped_stop_fills_at_open_and_others_stay(self):
        f = self.frame([100.0, 99.0, 97.0, 100.0])  # sl 1.5: stop at 98.5; bar 2 opens at 97
        r = np.array([-1.0, -1.0, 0.4, np.nan])
        after = np.array([3, 1, 1, 1])  # row 0 stops inside bar 2 (gapped); row 1 stops inside bar 1 (no gap)
        adj, gaps = g.regap(f, [0, 1, 2], r, after, {"sl": 1.5}, 1.0)
        self.assertAlmostEqual(adj[0], (97.0 - 100.0) / 1.5)
        self.assertEqual(list(adj[1:]), [-1.0, 0.4])
        self.assertEqual([x["exit_bar"] for x in gaps], [str(f["TIME_DT"][2])])

    def test_verdict_needs_reproduction_and_trades(self):
        small, big, empty = {"delta_avg_r": -0.001}, {"delta_avg_r": -0.03}, {"delta_avg_r": None}
        self.assertEqual(g.verdict(small, small, True, True), "影響小")
        self.assertEqual(g.verdict(small, big, True, True), "實質影響")
        self.assertTrue(g.verdict(small, small, False, True).startswith("不判定"))
        self.assertTrue(g.verdict(small, empty, True, True).startswith("不判定"))


if __name__ == "__main__":
    unittest.main()
