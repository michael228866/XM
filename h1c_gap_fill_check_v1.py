"""T-015: how much does filling gapped stop-losses at the stop price (strategy_lab_v1.first_touch) flatter H1 C?
Same trades and paths; a stop exit whose exit bar opened beyond the stop is re-priced at that open. Trains nothing.
Pre-declared in AGENT_TASKS.md (T-015). After Codex review: the verdict is withheld unless both periods reproduce their
reference and both have trades; every gapped stop is saved for independent recomputation.

    python -B h1c_gap_fill_check_v1.py --output forward_reports/<ts>_t015_h1c_gap_fill \
        --forward-reference forward_reports/20261217_153902_h1_C_forward/summary.json
"""
import argparse
import json
import os
from datetime import timedelta
from pathlib import Path

import numpy as np

import h1_forward_check_v1 as fc

RUN = Path("forward_reports/20261105_h1_lab_v1_gold_only")
NAME = "C_long_3.0_1.5_48h"


def regap(frame, taken_rows, r, after, spec, price_per_point):
    """r of each taken long trade with a gapped stop filled at the exit bar's open."""
    opens = frame["OPEN"].to_numpy(float)
    entry = opens + frame["SPREAD"].to_numpy(float) * price_per_point
    sl = frame["ATR"].to_numpy(float) * spec["sl"]
    times = frame["TIME_DT"].astype(str).to_numpy()
    out, gaps = [], []
    for i in taken_rows:
        x = r[i]
        if x == -1.0:
            j = i + int(after[i]) - 1  # exit_after = k + 1 for a stop inside bar i + k
            if opens[j] < entry[i] - sl[i]:
                x = (opens[j] - entry[i]) / sl[i]
                gaps.append({"entry_time": times[i], "exit_bar": times[j], "entry_ask": float(entry[i]),
                             "stop": float(entry[i] - sl[i]), "exit_open": float(opens[j]), "sl_distance": float(sl[i]),
                             "r_original": -1.0, "r_gap_filled": float(x)})
        out.append(x)
    return np.array(out), gaps


def block(frame, scores, threshold, r, after, mask, spec, ppp, trade, stats):
    pos = np.flatnonzero(mask)
    taken = trade(frame.iloc[pos], scores[pos], threshold, r[pos], after[pos])
    rows = frame.index.get_indexer(taken.index)
    adj, gaps = regap(frame, rows, r, after, spec, ppp)
    stops = int((taken["r"] == -1.0).sum())
    return {"original": stats(taken["r"]), "gap_adjusted": stats(adj), "trades": len(adj), "stop_exits": stops,
            "gapped_stops": len(gaps), "gapped_share_of_stops": len(gaps) / stops if stops else None,
            "gapped_share_of_trades": len(gaps) / len(adj) if len(adj) else None,
            "delta_avg_r": float(adj.mean() - taken["r"].mean()) if len(adj) else None, "gapped": gaps}


def verdict(dev, forward, dev_ok, forward_ok, limit=0.02):
    """Pre-declared rule, applied only when both periods reproduce their reference and both traded."""
    if not (dev_ok and forward_ok):
        return "不判定：前置檢查未通過"
    if dev["delta_avg_r"] is None or forward["delta_avg_r"] is None:
        return "不判定：有一段沒有交易"
    return "影響小" if abs(dev["delta_avg_r"]) < limit and abs(forward["delta_avg_r"]) < limit else "實質影響"


def same(a, b):
    return {k: a.get(k) for k in ("n", "avg_r")} == {k: b.get(k) for k in ("n", "avg_r")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--forward-reference", required=True, type=Path,
                        help="an h1_forward_check_v1 summary.json; the forward period is cut at its last_closed_bar")
    args = parser.parse_args(argv)
    if args.output.exists():
        raise SystemExit(f"Output already exists: {args.output}")
    ref = json.loads(args.forward_reference.read_text(encoding="utf-8"))
    config, cutoff, fwd, fwd_scores = fc.load_forward(ref["last_closed_bar"])  # imports the frozen lab code (bytes equal to root)
    import h1_lab_v1 as lab
    import MetaTrader5 as mt5
    import xgboost as xgb
    from strategy_lab_v1 import PRICE_PER_POINT, first_touch, stats, trade

    spec, thr = config["spec"], config["threshold"]
    r, after = first_touch(fwd, spec["side"], spec["tp"], spec["sl"], spec["hold"])
    forward = block(fwd, fwd_scores, thr, r, after, (fwd["TIME_DT"] >= cutoff).to_numpy(), spec, PRICE_PER_POINT,
                    trade, stats)

    report = json.loads((RUN / "report.json").read_text(encoding="utf-8"))
    if not mt5.initialize(path=os.environ.get("XM_TERMINAL_PATH", r"D:\XM2\terminal64.exe")):
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        end = cutoff.to_pydatetime()
        h1 = lab.copy_rates("H1", lab.START - timedelta(days=60), end)
        higher = {tf: lab.copy_rates(tf, lab.START - timedelta(days=900), end) for tf in lab.HIGHER}
    finally:
        mt5.shutdown()
    frame = lab.make_features(h1, higher)
    frame = frame[frame["TIME_DT"] >= lab.START.replace(tzinfo=None)].reset_index(drop=True)
    model = xgb.XGBClassifier()
    model.load_model(RUN / f"{NAME}_xgb.json")
    scores = model.predict_proba(frame[report["features"]].astype(np.float32))[:, 1]
    r2, after2 = first_touch(frame, spec["side"], spec["tp"], spec["sl"], spec["hold"])
    dev = block(frame, scores, thr, r2, after2, (frame["TIME_DT"] >= lab.TEST_START).to_numpy(), spec,
                PRICE_PER_POINT, trade, stats)
    reported = report["strategies"][NAME]["test"]
    dev_ok, forward_ok = same(dev["original"], reported), same(forward["original"], ref["model"])
    out = {"task": "T-015", "forward_last_bar": str(fwd["TIME_DT"].iloc[-1]), "forward_reference": str(args.forward_reference),
           "dev_reproduced": dev_ok, "forward_reproduced": forward_ok, "dev_reported": reported,
           "dev_test_2024_to_freeze": dev, "forward": forward, "verdict": verdict(dev, forward, dev_ok, forward_ok)}
    args.output.mkdir(parents=True)
    (args.output / "summary.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
