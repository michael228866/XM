"""T-005: does gemini's M1 entry rule time entries better than random bars from the same session minutes?

Pre-declared in AGENT_TASKS.md (T-005) before computing. Reads MT5 bars only, never trades.

    python -B gemini_random_baseline_v1.py --start 2026-09-01 --end 2026-12-12 --output forward_reports/<dir>
"""
import argparse
import json
import os
import subprocess
from pathlib import Path

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
import xgboost as xgb

import gemini
import shadow_replay_v1 as sr

DRAWS = 2000
SEED = 20261217
NS_MIN = 60 * 10**9


class FastExecutor:
    """Same rules as sr.execute on integer arrays; exits computed once per bar and cached."""

    def __init__(self, m1, scored, entry_cost):
        self.m1, self.scored, self.entry_cost = m1, scored.reset_index(drop=True), entry_cost
        self.decision = (self.scored["bar_time"] + pd.Timedelta(minutes=1)).astype("int64").to_numpy()
        self.exit_ns = np.full(len(self.scored), -1, np.int64)
        self.r = np.full(len(self.scored), np.nan)
        self.ok = np.zeros(len(self.scored), bool)
        self.known = np.zeros(len(self.scored), bool)

    def _resolve(self, j):
        row = self.scored.iloc[j]
        trade = sr.execute(self.m1, self.scored.iloc[[j]], np.array([True]), self.entry_cost)
        self.known[j] = True
        if len(trade):  # empty = spread limit skipped it
            self.ok[j] = True
            self.exit_ns[j] = pd.Timestamp(trade["exit_time"].iloc[0]).value
            self.r[j] = trade["r"].iloc[0]

    def run(self, signal_idx):
        busy = last_loss = None
        taken = []
        cool = gemini.LOSS_COOLDOWN_MINUTES * NS_MIN
        for j in signal_idx:
            d = self.decision[j]
            if busy is not None and d < busy:
                continue
            if last_loss is not None and d - last_loss < cool:
                continue
            if not self.known[j]:
                self._resolve(j)
            if not self.ok[j]:
                continue
            taken.append(j)
            busy = self.exit_ns[j]
            last_loss = busy if self.r[j] < 0 else None
        return np.array(taken, int)


def run_all(m1, scored, entry_cost, draws=DRAWS, seed=SEED):
    signal = sr.entry_signal(scored)
    fast = FastExecutor(m1, scored, entry_cost)
    model_idx = fast.run(np.flatnonzero(signal))
    reference = sr.execute(m1, scored, signal, entry_cost)  # the replay's own executor
    if (len(reference) != len(model_idx)
            or not np.array_equal(reference["bar_time"].to_numpy(), scored["bar_time"].to_numpy()[model_idx])
            or not np.allclose(reference["r"].to_numpy(), fast.r[model_idx], equal_nan=True)):
        raise SystemExit("fast executor does not reproduce sr.execute on the model signal")
    k = int(signal.sum())
    rng = np.random.default_rng(seed)
    means, counts = np.empty(draws), np.empty(draws, int)
    check_masks = []
    for d in range(draws):
        idx = np.sort(rng.choice(len(scored), k, replace=False))
        taken = fast.run(idx)
        means[d], counts[d] = np.nanmean(fast.r[taken]), len(taken)
        if d < 3:
            check_masks.append((idx, taken))
    for idx, taken in check_masks:  # random paths must match the reference executor too
        mask = np.zeros(len(scored), bool)
        mask[idx] = True
        ref = sr.execute(m1, scored, mask, entry_cost)
        if not np.allclose(ref["r"].to_numpy(), fast.r[taken], equal_nan=True):
            raise SystemExit("fast executor diverges from sr.execute on a random mask")
    model_r = fast.r[model_idx]
    m = float(np.nanmean(model_r))
    everything = fast.run(np.arange(len(scored)))
    return {"candidate_bars": int(len(scored)), "signals_k": k, "model": sr.stats(pd.Series(model_r)),
            "random_mean_r": {"median": float(np.median(means)), "p5": float(np.percentile(means, 5)),
                              "p95": float(np.percentile(means, 95))},
            "random_trades": {"median": float(np.median(counts)), "min": int(counts.min()), "max": int(counts.max())},
            "delta_vs_random_median": m - float(np.median(means)),
            "p_one_sided": (1 + int((means >= m).sum())) / (draws + 1),
            "every_candidate_bar": sr.stats(pd.Series(fast.r[everything])),
            "verdict": "進場時機優於隨機（探索性）" if (1 + int((means >= m).sum())) / (draws + 1) <= 0.05
            else "本次未顯示優於隨機"}, reference


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--regression", type=Path, help="earlier replay comparison.csv whose trades must reappear")
    args = parser.parse_args(argv)
    if args.output.exists():
        raise SystemExit(f"Output already exists: {args.output}")
    start, end = pd.Timestamp(args.start, tz="UTC"), pd.Timestamp(args.end, tz="UTC")
    if not mt5.initialize(path=os.environ.get("XM_TERMINAL_PATH", r"D:\XM2\terminal64.exe")):
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        frames = sr.load_frames(start, end)
    finally:
        mt5.shutdown()
    model = xgb.XGBClassifier()
    model.load_model(sr.ROOT / gemini.MODEL_FILE)
    model.set_params(device="cpu")
    scored = sr.score_bars(frames, model, start, end)
    m1 = frames["M1"]
    args.output.mkdir(parents=True)
    scored.to_csv(args.output / "scored_bars.csv", index=False)
    summary = {"task": "T-005", "window": [str(start), str(end)], "draws": DRAWS, "seed": SEED,
               "script_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=sr.ROOT, capture_output=True,
                                               text=True).stdout.strip()}
    for cost in (0.0, 0.085):
        result, reference = run_all(m1, scored, cost)
        summary[f"entry_cost_{cost}"] = result
        if cost == 0.0:
            reference.to_csv(args.output / "model_trades.csv", index=False)
            if args.regression is not None:
                old = pd.read_csv(args.regression, parse_dates=["bar_time"]).dropna(subset=["entry_price"])
                same = (len(old) == len(reference)
                        and (old["bar_time"].to_numpy() == reference["bar_time"].to_numpy()).all()
                        and np.allclose(old["r"].to_numpy(), reference["r"].to_numpy()))
                summary["regression_vs_earlier_replay"] = {"earlier_trades": int(len(old)), "match": bool(same)}
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str),
                                              encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
