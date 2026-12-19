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

FREQ = {"Monthly": "MS", "Weekly": "W-SUN", "Daily": "D"}  # MT5: D1/W1/MN1 open at 00:00 server time, W1 on Sunday


def bars(times, rng, start_price=2000.0):
    close = start_price + np.cumsum(rng.normal(0, 1.0, len(times)))
    open_ = np.concatenate([[start_price], close[:-1]])
    return pd.DataFrame({"TIME_DT": times, "OPEN": open_, "HIGH": np.maximum(open_, close) + 0.3,
                         "LOW": np.minimum(open_, close) - 0.3, "CLOSE": close,
                         "TICK_VOLUME": 100, "SPREAD": 20.0})


def market(seed=7):
    """Friday and Monday M1 (7-minute hole, weekend gap, February -> March) plus every higher timeframe gemini reads."""
    rng = np.random.default_rng(seed)
    day1 = pd.date_range("2026-02-27 05:00", "2026-02-27 23:59", freq="min", tz="UTC")
    day1 = day1[~((day1 >= "2026-02-27 10:00") & (day1 < "2026-02-27 10:07"))]
    day2 = pd.date_range("2026-03-02 01:05", "2026-03-02 09:00", freq="min", tz="UTC")
    m1 = bars(day1.append(day2), rng)
    higher = {}
    for name in sr.TIMEFRAMES:
        if name == "M1":
            continue
        freq = FREQ.get(name) or (f"{name[1:]}h" if name[0] == "H" else f"{name[1:]}min")
        last = "2026-03-02 00:00" if name in FREQ else "2026-03-02 09:00"
        times = pd.date_range(end=last, periods=140 if name in FREQ else 2000, freq=freq, tz="UTC")
        higher[name] = bars(times, rng)
    return m1, higher


class FeatureAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.m1, self.higher = market()
        self.frame, self.features = v2.build_feature_frame_v2(self.m1, self.higher)
        self.rows = v2.parity_rows(self.frame, self.features, self.higher, np.random.default_rng(1), per_group=40)

    def test_every_row_group_matches_live(self):
        for name, rows in self.rows.items():
            self.assertGreater(len(rows), 0, name)
            result = v2.live_parity(self.frame, self.features, self.m1, self.higher, rows)
            self.assertTrue(result["pass"], (name, result))
            self.assertEqual(result["live_missing"], 0, name)

    def test_mixed_datetime_units_merge(self):
        # Real MT5 frames came back as datetime64[us] for M1 and [s] for higher timeframes (v2 run 20261218T085249Z).
        m1 = self.m1.assign(TIME_DT=self.m1["TIME_DT"].dt.as_unit("us"))
        higher = {k: v.assign(TIME_DT=v["TIME_DT"].dt.as_unit("s")) for k, v in self.higher.items()}
        frame, _ = v2.build_feature_frame_v2(m1, higher)
        cols = [c for c in frame.columns if c.endswith("_TREND")]
        pd.testing.assert_frame_equal(frame[cols], self.frame[cols])

    def test_parity_needs_compared_rows(self):
        self.assertFalse(v2.live_parity(self.frame, self.features, self.m1, self.higher, [])["pass"])
        self.assertFalse(v2.live_parity(self.frame, self.features, self.m1, self.higher, [5])["pass"])  # live: no features yet
        self.assertEqual(set(self.rows), set(v2.MIN_PARITY_ROWS))

    def test_boundary_groups_use_actual_bars(self):
        t = self.frame["TIME_DT"]
        when = lambda name: sorted(str(x)[:16] for x in t.iloc[self.rows[name]])
        # Friday ends at 23:59 here; Monday 03-02 01:05 opens the new day, week and month
        self.assertEqual(when("day_last"), ["2026-02-27 23:59"])
        for name in ("day_first", "week_first", "month_first"):
            self.assertEqual(when(name), ["2026-03-02 01:05"], name)
        self.assertEqual(when("week_last"), ["2026-02-27 23:59"])
        self.assertEqual(when("month_last"), ["2026-02-27 23:59"])
        late = self.frame[t != pd.Timestamp("2026-02-27 23:59", tz="UTC")].reset_index(drop=True)
        rows = v2.parity_rows(late, self.features, self.higher, np.random.default_rng(1))  # broker printed no 23:59
        self.assertEqual(sorted(str(x)[:16] for x in late["TIME_DT"].iloc[rows["day_last"]]), ["2026-02-27 23:58"])

    def test_week_boundary_follows_broker_w1_with_sunday_trading(self):
        times = pd.date_range("2026-02-27 15:00", "2026-02-27 23:58", freq="min", tz="UTC")
        times = times.append(pd.date_range("2026-03-01 23:00", periods=11, freq="min", tz="UTC"))  # Sunday open
        times = times.append(pd.date_range("2026-03-02 01:00", periods=11, freq="min", tz="UTC"))
        frame = pd.DataFrame({"TIME_DT": times, "x": 1.0})
        opens = lambda *d: pd.DataFrame({"TIME_DT": pd.to_datetime(list(d)).tz_localize("UTC")})
        higher = {"Weekly": opens("2026-02-22", "2026-03-01"), "Monthly": opens("2026-02-01", "2026-03-01"),
                  "Daily": opens("2026-02-27", "2026-02-28", "2026-03-01", "2026-03-02")}
        rows = v2.parity_rows(frame, ["x"], higher, np.random.default_rng(1))
        when = lambda name: sorted(str(x)[5:16] for x in times[rows[name]])
        self.assertEqual(when("week_last"), ["02-27 23:58"])
        self.assertEqual(when("week_first"), ["03-01 23:00"])  # a Monday rule would pick 03-02 01:00
        self.assertEqual(when("day_first"), ["03-01 23:00", "03-02 01:00"])
        self.assertEqual(when("day_last"), ["02-27 23:58", "03-01 23:10"])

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
        r = int(np.flatnonzero((self.frame["TIME_DT"] == pd.Timestamp("2026-02-27 15:59", tz="UTC")).to_numpy())[0])
        h1 = self.higher["H1"]
        upto = h1[h1["TIME_DT"] <= pd.Timestamp("2026-02-27 15:00", tz="UTC")]["CLOSE"]  # 15:00 bar closes at 16:00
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

    def flat(self, n=60, spread=20.0, start="2026-03-03 09:00"):
        times = pd.date_range(start, periods=n, freq="min", tz="UTC")
        flat = np.full(n, 2000.0)
        return pd.DataFrame({"TIME_DT": times, "OPEN": flat, "HIGH": flat, "LOW": flat, "CLOSE": flat, "SPREAD": spread})

    def test_stress_cost_can_block_the_entry(self):
        m1 = self.flat(spread=30.0)  # limit 45 points: base 30 + 8.5 enters, stress 30 + 18.5 does not
        scored = pd.DataFrame({"i": [0], "bar_time": [m1["TIME_DT"][0]], "replay_buy_prob": [0.9], "rsi": [60.0], "atr": [1.0]})
        args = (0.6, 1.3, 1.6, 15)
        self.assertEqual(len(v2.execute(m1, scored, np.array([True]), *args, v2.BASE_ENTRY_COST, {})), 1)
        self.assertEqual(len(v2.execute(m1, scored, np.array([True]), *args, v2.BASE_ENTRY_COST + v2.STRESS_EXTRA, {})), 0)

    def test_slice_end_leaves_crossing_trades_unresolved(self):
        m1 = self.flat(n=30)
        m1_val = m1[m1["TIME_DT"] < m1["TIME_DT"][10]].reset_index(drop=True)  # validation ends at row 10
        scored = pd.DataFrame({"i": [7], "bar_time": [m1["TIME_DT"][7]], "replay_buy_prob": [0.9], "rsi": [60.0], "atr": [1.0]})
        trades = v2.execute(m1_val, scored, np.array([True]), 0.6, 1.3, 1.6, 15, 0.0, {})
        done, unresolved = v2.resolved(trades)
        self.assertEqual((len(done), unresolved), (0, 1))  # its 15-min timeout lies past the slice

    def test_undefined_metrics_are_named_not_none(self):
        none = v2.summarize(pd.DataFrame({"r": [], "exit_reason": []}), 1.0)
        all_win = v2.summarize(pd.DataFrame({"r": [0.8, 0.8], "exit_reason": ["tp", "tp"]}), 1.0)
        self.assertEqual(v2.undefined_as_text(none["profit_factor"], none), "undefined: 0 trades")
        self.assertEqual(v2.undefined_as_text(all_win["profit_factor"], all_win), "undefined: no losing trades")
        self.assertEqual(v2.undefined_as_text(all_win["mean_r"], all_win), 0.8)

    def test_fetch_record_matches_the_real_request_end(self):
        """fetch_end_utc must be the date actually passed to copy_rates_from (end + EXIT_MARGIN_DAYS)."""
        requested = []

        def copy_rates_from(symbol, timeframe, date_from, count):
            requested.append(pd.Timestamp(date_from))
            times = (pd.date_range(end=pd.Timestamp(date_from), periods=20000, freq="1min") - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1)
            return np.array([(t, 1.0, 1.0, 1.0, 1.0, 1, 20, 0) for t in times],
                            dtype=[("time", "i8"), ("open", "f8"), ("high", "f8"), ("low", "f8"), ("close", "f8"),
                                   ("tick_volume", "i8"), ("spread", "i4"), ("real_volume", "i8")])

        fake = types.SimpleNamespace(initialize=lambda **k: True, terminal_info=lambda: None,
                                     account_info=lambda: None, shutdown=lambda: None, last_error=lambda: None,
                                     copy_rates_from=copy_rates_from)
        start, end = pd.Timestamp("2026-03-02", tz="UTC"), pd.Timestamp("2026-03-03", tz="UTC")
        with patch.dict(sys.modules, {"MetaTrader5": fake}), patch.object(v2.sr, "mt5", fake), \
                patch.object(v2.sr, "TIMEFRAMES", {"M1": 1}):
            _, _, fetch = v2.fetch_bars(start, end)
        self.assertEqual(set(requested), {end + pd.Timedelta(days=v2.EXIT_MARGIN_DAYS)})
        self.assertEqual(pd.Timestamp(fetch["fetch_end_utc"]), requested[0])
        self.assertEqual(pd.Timestamp(fetch["returned_range"]["M1"][1]), requested[0])

    def test_days_between_rejects_empty_periods(self):
        a = pd.Timestamp("2026-03-03", tz="UTC")
        self.assertEqual(v2.days_between(a, a + pd.Timedelta(hours=12)), 0.5)
        with self.assertRaises(SystemExit):
            v2.days_between(a, a)



SMOKE = """
import json, tempfile
from pathlib import Path
import gold_long_train_v2 as v2  # real MetaTrader5 / xgboost (no terminal needed: bars are injected)
import test_gold_long_train_v2 as t
m1, higher = t.market()
config = {"start": "2026-02-27 07:00", "validation_start": "2026-02-27 13:00", "test_start": "2026-02-27 18:00",
          "end": "2026-03-02 05:00", "seed": 1, "n_estimators": 5,
          "incumbent_model": "gold_long_recent_candidate_xgb.json",  # read-only
          "min_parity_rows": dict.fromkeys(v2.MIN_PARITY_ROWS, 1),
          "grid": {"thresholds": [0.0], "tp_atr": [1.3], "sl_atr": [1.6], "max_hold": [90],
                   "sessions": {"all": [list(range(24)), [0, 1, 2, 3, 4]]}}}
with tempfile.TemporaryDirectory() as d:
    try:  # data ending a week before `end` must stop before anything is trained
        v2.run_training(d, {**config, "end": "2026-03-09 05:00"}, m1, higher)
        short_data_stops = False
    except SystemExit:
        short_data_stops = not any(Path(d).iterdir())
import training_run_history as h
with tempfile.TemporaryDirectory() as root:
    d = h.create_run("gold_long_train_v2_smoke", Path("gold_long_train_v2.py"), "smoke", seeds={"xgboost": "1"},
                     runs_root=Path(root), root=Path("."))
    metrics = v2.run_training(d, config, m1, higher)
    report = (d / "report.md").read_text(encoding="utf-8")
    files = sorted(p.name for p in d.iterdir())
    before_review = h.finalize_run(d, "research_only", model=d / "model.json")  # must refuse: no review yet
    review = Path(root) / "review.md"
    review.write_text("independent review (smoke)", encoding="utf-8")
    v2.record_review(d, "PASS", review)
    archived = h.finalize_run(d, "research_only", model=d / "model.json") == [] and h.validate_run(d) == []
    sources = json.loads((d / "manifest.json").read_text(encoding="utf-8"))["data"]["source_files"]
    snapshot_hashes = all(v2.sha256_file(d / f["path"]) == f["sha256"] for f in sources) and len(sources) == 1 + len(higher)
    # a legal no-trade result (threshold above every probability) must archive too: PF/mean R are undefined
    d0 = h.create_run("gold_long_train_v2_smoke_none", Path("gold_long_train_v2.py"), "smoke", seeds={"xgboost": "1"},
                      runs_root=Path(root), root=Path("."))
    v2.run_training(d0, {**config, "grid": {**config["grid"], "thresholds": [1.01]}}, m1, higher)
    v2.record_review(d0, "FAIL", review)
    none_pf = json.loads((d0 / "manifest.json").read_text(encoding="utf-8"))["registry"]["pf"]
    no_trade_archived = (h.finalize_run(d0, "research_only", model=d0 / "model.json") == []
                         and h.validate_run(d0) == [] and none_pf == "undefined: 0 trades")
print(json.dumps({"files": files, "review_required": any("validator_result" in e for e in before_review),
                  "archived": archived, "snapshot_hashes": snapshot_hashes,
                  "no_trade_archived": no_trade_archived, "parity": all(p["pass"] for p in metrics["parity"].values()),
                  "stress": "test_stress_plus10" in metrics,
                  "incumbent": metrics["incumbent"]["rules"]["threshold"] == v2.gemini.CONF_THRESHOLD,
                  "traded": metrics["test"]["trades"] > 0, "short_data_stops": short_data_stops,
                  "unresolved_reported": all("unresolved_at_data_end" in x for x in (metrics["test"],
                      metrics["test_stress_plus10"], metrics["incumbent"]["test"], metrics["incumbent"]["test_stress_plus10"])),
                  "report_discloses": "仿原版閘門" in report and "標籤：" in report and "結果未定" in report}))
"""


class SmokeTests(unittest.TestCase):
    def test_run_training_end_to_end_on_synthetic_bars(self):
        import json
        import subprocess

        # own process: the fakes above and the real xgboost/scipy stack cannot share one interpreter
        out = subprocess.run([sys.executable, "-B", "-c", SMOKE], capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        result = json.loads(out.stdout.strip().splitlines()[-1])
        files = ["candidates.csv", "environment.txt", "manifest.json", "metrics.json", "model.json", "raw_bars", "report.md",
                 "stdout.log", "training_script.py"]
        self.assertEqual(result, {"files": files, "review_required": True, "archived": True, "snapshot_hashes": True,
                                  "no_trade_archived": True, "parity": True,
                                  "stress": True, "incumbent": True, "traded": True,
                                  "short_data_stops": True, "unresolved_reported": True, "report_discloses": True})

if __name__ == "__main__":
    unittest.main()
