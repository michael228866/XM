"""T-014: does purging the validation/test boundary (trades whose outcome resolves after TEST_START) change H1 C's
threshold choice? Uses the saved model from the original run; trains nothing. Pre-declared in AGENT_TASKS.md.

    python -B h1c_boundary_purge_check_v1.py --output forward_reports/<ts>_t014_h1c_boundary
"""
import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import MetaTrader5 as mt5
import numpy as np
import xgboost as xgb

import h1_lab_v1 as lab
from gold_recent_walk_forward import copy_rates
from strategy_lab_v1 import MIN_VALIDATION_TRADES, TOP_SHARES, first_touch, stats, trade

RUN = Path("forward_reports/20261105_h1_lab_v1_gold_only")
NAME = "C_long_3.0_1.5_48h"


def picks(frame, scores, r, after, val, purge_end=None):
    out = []
    for share in TOP_SHARES:
        threshold = float(np.quantile(scores[val], 1 - share))
        rr = r.copy()
        if purge_end is not None:  # outcome must be known before the test period starts
            rr[val & (np.arange(len(r)) + after > purge_end)] = np.nan
        out.append({"top_share": share, "threshold": round(threshold, 4),
                    **stats(trade(frame[val], scores[val], threshold, rr[val], after[val])["r"])})
    eligible = [p for p in out if p["n"] >= MIN_VALIDATION_TRADES]
    return out, max(eligible or out, key=lambda p: p.get("avg_r", -9))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.output.exists():
        raise SystemExit(f"Output already exists: {args.output}")
    report = json.loads((RUN / "report.json").read_text(encoding="utf-8"))
    end = datetime.strptime(report["window"][1], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    if not mt5.initialize(path=os.environ.get("XM_TERMINAL_PATH", r"D:\XM2\terminal64.exe")):
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        h1 = copy_rates("H1", lab.START - timedelta(days=60), end)
        higher = {tf: copy_rates(tf, lab.START - timedelta(days=900), end) for tf in lab.HIGHER}
    finally:
        mt5.shutdown()
    frame = lab.make_features(h1, higher)
    frame = frame[frame["TIME_DT"] >= lab.START.replace(tzinfo=None)].reset_index(drop=True)
    spec = report["strategies"][NAME]["spec"]
    model = xgb.XGBClassifier()
    model.load_model(RUN / f"{NAME}_xgb.json")
    scores = model.predict_proba(frame[report["features"]].astype(np.float32))[:, 1]
    r, after = first_touch(frame, spec["side"], spec["tp"], spec["sl"], spec["hold"])
    times = frame["TIME_DT"]
    val = ((times >= lab.VALIDATION_START) & (times < lab.TEST_START)).to_numpy()
    test_row = int(np.flatnonzero((times >= lab.TEST_START).to_numpy())[0])

    original, chosen = picks(frame, scores, r, after, val)
    reported = report["strategies"][NAME]["validation_candidates"]
    reproduced = original == reported
    out = {"task": "T-014", "reproduced": reproduced, "reported": reported, "recomputed": original}
    if reproduced:
        purged, purged_choice = picks(frame, scores, r, after, val, purge_end=test_row)
        boundary = val & (np.arange(len(r)) + after > test_row) & np.isfinite(r)
        out.update({"purged": purged, "chosen_original": chosen, "chosen_purged": purged_choice,
                    "boundary_entry_rows": int(boundary.sum()),
                    "choice_unchanged": (chosen["top_share"], chosen["threshold"])
                    == (purged_choice["top_share"], purged_choice["threshold"])})
    args.output.mkdir(parents=True)
    (args.output / "summary.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
