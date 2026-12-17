"""T-001: is frozen H1 C's forward entry timing better than random entries with the same signal count?

Pre-declared in AGENT_TASKS.md (T-001 v2) before computing. Reads MT5 bars only, never trades.

    python -B h1_forward_random_baseline_v1.py --output forward_reports/<dir>
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

import h1_forward_check_v1 as fc

LAST_BAR = pd.Timestamp("2026-12-17 03:00")  # fixed data end (server-time label), see pre-declaration
DRAWS = 2000
SEED = 20261217


def evaluate(entry_scores, threshold, r, after, draws=DRAWS, seed=SEED):
    """Model vs k random signals on the same entry set; trade() keeps one position at a time."""
    from strategy_lab_v1 import stats, trade  # frozen copy, path set by fc.load_forward

    idx = pd.RangeIndex(len(entry_scores))
    model = trade(pd.DataFrame(index=idx), entry_scores, threshold, r, after)["r"].to_numpy()
    k = int((entry_scores >= threshold).sum())
    rng = np.random.default_rng(seed)
    means, counts = np.empty(draws), np.empty(draws, int)
    for d in range(draws):
        s = np.zeros(len(entry_scores))
        s[rng.choice(len(entry_scores), k, replace=False)] = 1.0
        rr = trade(pd.DataFrame(index=idx), s, 0.5, r, after)["r"].to_numpy()
        means[d], counts[d] = rr.mean(), len(rr)
    m = float(model.mean())
    p = (1 + int((means >= m).sum())) / (draws + 1)
    return {"signals_k": k, "model": stats(model),
            "random_mean_r": {"median": float(np.median(means)), "p5": float(np.percentile(means, 5)),
                              "p95": float(np.percentile(means, 95))},
            "random_trades": {"median": float(np.median(counts)), "min": int(counts.min()), "max": int(counts.max())},
            "delta_vs_random_median": m - float(np.median(means)), "p_one_sided": p,
            "always_long": stats(trade(pd.DataFrame(index=idx), np.ones(len(r)), 0.5, r, after)["r"]),
            "verdict": "時機優於隨機（探索性）" if p <= 0.05 else "本次未顯示優於隨機"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.output.exists():
        raise SystemExit(f"Output already exists: {args.output}")
    config, cutoff, frame, scores = fc.load_forward(LAST_BAR)
    from strategy_lab_v1 import first_touch

    spec = config["spec"]
    r, after = first_touch(frame, spec["side"], spec["tp"], spec["sl"], spec["hold"])
    live = np.flatnonzero((frame["TIME_DT"] >= cutoff).to_numpy())
    entry = live[:max(0, len(live) - spec["hold"])]  # every entry bar has a full 48-bar window after it
    if not np.isfinite(r[entry]).all():
        raise SystemExit("unresolved outcome inside the entry set; check the 48-bar window")
    result = evaluate(scores[entry], config["threshold"], r[entry], after[entry])
    from strategy_lab_v1 import stats, trade
    # Same computation as the morning h1_forward_check run (last bar 03:00): must give 43 trades, -0.163R.
    result["regression_forward_check"] = stats(trade(frame.iloc[live], scores[live], config["threshold"],
                                                     r[live], after[live])["r"])
    args.output.mkdir(parents=True)
    bars = frame[["TIME_DT", "OPEN", "HIGH", "LOW", "CLOSE", "SPREAD", "ATR"]].assign(
        score=scores, r=r, exit_after=after, entry_set=np.isin(np.arange(len(frame)), entry))
    bars.to_csv(args.output / "bars.csv", index=False)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=fc.ROOT, capture_output=True, text=True).stdout.strip()
    summary = {"task": "T-001", "script_commit": head, "cutoff_utc": config["cutoff_utc"],
               "last_bar": str(frame["TIME_DT"].iloc[-1]), "entry_bars": int(len(entry)),
               "entry_first_last": [str(frame["TIME_DT"].iloc[entry[0]]), str(frame["TIME_DT"].iloc[entry[-1]])],
               "bars_sha256": hashlib.sha256((args.output / "bars.csv").read_bytes()).hexdigest(),
               "draws": DRAWS, "seed": SEED, **result}
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str),
                                              encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
