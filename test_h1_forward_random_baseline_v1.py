"""Offline test for T-001's evaluate(): an oracle beats random, a no-information scorer does not."""
import sys
import unittest

import numpy as np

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


if __name__ == "__main__":
    unittest.main()
