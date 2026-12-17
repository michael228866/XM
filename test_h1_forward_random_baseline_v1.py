"""Offline test for T-001's evaluate(): an oracle beats random, a no-information scorer does not."""
import sys
import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

import h1_forward_check_v1 as fc

sys.path.insert(0, str(fc.FROZEN))  # the frozen trade()/stats() that the real run uses
import h1_forward_random_baseline_v1 as rb


class EvaluateTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.r = rng.choice([2.0, -1.0], 400)
        self.after = np.full(400, 3)

    def test_oracle_is_significant(self):
        out = rb.evaluate((self.r > 0).astype(float), 0.5, self.r, self.after, draws=300)
        self.assertLessEqual(out["p_one_sided"], 0.05)
        self.assertEqual(out["model"]["avg_r"], 2.0)

    def test_noise_scores_are_not(self):
        scores = np.random.default_rng(1).random(400)
        out = rb.evaluate(scores, 0.7, self.r, self.after, draws=300)
        self.assertGreater(out["p_one_sided"], 0.05)
        self.assertEqual(out["verdict"], "本次未顯示優於隨機")


class FrozenImportTests(unittest.TestCase):
    def test_root_copy_imported_first_is_refused(self):
        """Codex T-001 round 2: an early root import used to shadow the frozen code silently."""
        import subprocess
        code = "import h1_forward_check_v1 as fc, strategy_lab_v1\nfc.load_forward()"
        out = subprocess.run([sys.executable, "-B", "-c", code], cwd=fc.ROOT, capture_output=True, text=True)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("not the frozen copy", out.stderr)


class OpenPositionTests(unittest.TestCase):
    def test_only_first_unresolved_entry_after_last_exit(self):
        frame = pd.DataFrame(
            {"TIME_DT": pd.date_range("2026-01-01", periods=6, freq="h"),
             "OPEN": np.ones(6), "ATR": np.ones(6)},
            index=[10, 12, 15, 20, 21, 30],
        )
        config = {"spec": {"side": "long", "tp": 3, "sl": 1.5, "hold": 48},
                  "threshold": 0.5, "cutoff_utc": "2026-01-01T00:00:00Z",
                  "development_test": {}}
        cases = [
            # 排除兩筆已完成交易持倉期間的訊號；出場 bar 可以進場。
            ([1, np.nan, -1, np.nan, np.nan, np.nan],
             [2, 1, 2, 1, 1, 1], np.ones(6), 4),
            # 未定訊號全在持倉期間，沒有未結束部位。
            ([1, np.nan, -1, np.nan, 0, 0],
             [2, 1, 4, 1, 1, 1], np.ones(6), None),
            # 沒有已完成交易，只回報第一個未定訊號。
            ([np.nan] * 6, [1] * 6, np.ones(6), 0),
            # 未達門檻的未定訊號不能進場。
            ([np.nan] * 6, [1] * 6, np.array([0, 0, 1, 1, 1, 1]), 2),
            # 沒有達門檻訊號。
            ([np.nan] * 6, [1] * 6, np.zeros(6), None),
            # 所有結果均已確定。
            ([1] * 6, [1] * 6, np.ones(6), None),
            # Claude 審查補的反例：未定訊號在前、較晚的訊號很快結束；未結束部位是第一個。
            ([np.nan, 1, np.nan, np.nan, np.nan, np.nan], [1] * 6, np.ones(6), 0, 1),
            # Codex 第 2 輪補的：開倉前已有成交；trade() 之後又算了 2 筆，實際上都會被擋掉。
            ([1, np.nan, np.nan, 1, np.nan, 1], [2, 1, 1, 1, 1, 1], np.ones(6), 2, 2),
        ]
        for returns, after, scores, expected, *count in cases:
            with self.subTest(returns=returns, scores=scores, expected=expected), \
                 tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp)
                with patch.object(fc, "load_forward", return_value=(
                        config, frame["TIME_DT"].iloc[0], frame, scores)), \
                     patch("strategy_lab_v1.first_touch", return_value=(
                         np.array(returns, dtype=float), np.array(after))), \
                     patch("builtins.print"):
                    fc.check(output)
                summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
                self.assertEqual(
                    summary["open_position"],
                    str(frame["TIME_DT"].iloc[expected]) if expected is not None else None,
                )
                self.assertIn("一次一單", summary["open_position_semantics"])
                if count:
                    self.assertEqual(summary["trades_after_open_position"], count[0])
                self.assertNotIn("unresolved_signals", summary)


if __name__ == "__main__":
    unittest.main()
