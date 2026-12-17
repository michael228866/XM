import unittest

import pandas as pd

import feature_lag_check_v1 as fl


def scored(probs):
    return pd.DataFrame({"i": range(len(probs)), "bar_time": pd.date_range("2026-10-01", periods=len(probs), freq="min"),
                         "replay_buy_prob": probs, "rsi": 60.0, "atr": 1.0})


def trades(times, rs):
    return pd.DataFrame({"bar_time": pd.to_datetime(times), "r": rs})


class CompareTests(unittest.TestCase):
    def test_identical_is_small(self):
        a = scored([0.9, 0.1, 0.9])
        t = trades(["2026-10-01 00:00"], [1.0])
        out = fl.compare(a, a.copy(), t, t.copy())
        self.assertEqual(out["decision_disagreement"], 0.0)
        self.assertEqual(out["trade_jaccard"], 1.0)
        self.assertEqual(out["verdict"], "影響小")

    def test_disjoint_is_material(self):
        a, b = scored([0.99, 0.0]), scored([0.0, 0.99])
        out = fl.compare(a, b, trades(["2026-10-01 00:00"], [1.0]), trades(["2026-10-01 00:01"], [-1.0]))
        self.assertEqual(out["decision_disagreement"], 1.0)
        self.assertEqual(out["trade_jaccard"], 0.0)
        self.assertEqual(out["verdict"], "實質不一致")

    def test_shared_trades_report_both_sides(self):
        a = scored([0.99])
        out = fl.compare(a, a.copy(), trades(["2026-10-01 00:00"], [1.0]), trades(["2026-10-01 00:00"], [-1.0]))
        self.assertEqual(out["shared_A_r"]["avg_r"], 1.0)
        self.assertEqual(out["shared_B_r"]["avg_r"], -1.0)
        self.assertEqual(out["shared_paired_r_diff_B_minus_A"]["avg_r"], -2.0)

    def test_different_bars_abort(self):
        with self.assertRaises(SystemExit):
            fl.compare(scored([0.99, 0.1]), scored([0.99]), trades([], []), trades([], []))

    def test_no_signal_is_not_evidence(self):
        a = scored([0.1, 0.1])
        self.assertTrue(fl.compare(a, a.copy(), trades([], []), trades([], []))["verdict"].startswith("證據不足"))


if __name__ == "__main__":
    unittest.main()
