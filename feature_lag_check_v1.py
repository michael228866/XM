"""T-008: how much does the training frame's one-bar feature lag change gemini's live decisions and trades?

A = live (features through bar i), B = training-aligned (M1 through bar i-1, higher timeframes one minute staler); both enter at bar i+1's open.
Descriptive only: the pre-declared verdict (AGENT_TASKS.md, T-008) uses decision disagreement and trade overlap,
never which variant earns more.

  python feature_lag_check_v1.py --start 2026-09-01 --end 2026-12-12 --output forward_reports/<ts>_t008_feature_lag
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

ENTRY_COST = 0.085  # same as T-005 main
MIN_DISAGREEMENT, MIN_JACCARD = 0.10, 0.70  # pre-declared


def compare(a, b, ta, tb):
    """a, b: scored frames (same bars by i); ta, tb: their executed trades."""
    if not a["i"].equals(b["i"]):  # a bar scored on one side only would silently drop out of every comparison
        raise SystemExit(f"A and B scored different bars: {len(set(a['i']) ^ set(b['i']))} differ")
    both = a.merge(b, on="i", suffixes=("_a", "_b"))
    da, db = sr.entry_signal(a), sr.entry_signal(b)
    sig = pd.DataFrame({"i": a["i"], "sa": da}).merge(pd.DataFrame({"i": b["i"], "sb": db}), on="i")
    ka, kb = set(ta["bar_time"]), set(tb["bar_time"])
    union = ka | kb
    out = {
        "bars_compared": int(len(both)),
        "score_corr": float(np.corrcoef(both["replay_buy_prob_a"], both["replay_buy_prob_b"])[0, 1]),
        "score_mean_abs_diff": float((both["replay_buy_prob_a"] - both["replay_buy_prob_b"]).abs().mean()),
        "signal_bars": {"A": int(sig["sa"].sum()), "B": int(sig["sb"].sum()), "both": int((sig["sa"] & sig["sb"]).sum())},
        # among bars where either variant signals; the all-bar rate is tiny because most bars signal in neither
        "decision_disagreement": float((sig["sa"] != sig["sb"]).sum() / max(1, (sig["sa"] | sig["sb"]).sum())),
        "decision_disagreement_all_bars": float((sig["sa"] != sig["sb"]).mean()),
        "trades": {"A": sr.stats(ta["r"]), "B": sr.stats(tb["r"])},
        "trade_jaccard": len(ka & kb) / len(union) if union else 1.0,
        # same entry bar can still exit differently: B's stale ATR sets other TP/SL distances
        "shared_A_r": sr.stats(ta[ta["bar_time"].isin(kb)]["r"]),
        "shared_B_r": sr.stats(tb[tb["bar_time"].isin(ka)]["r"]),
        "shared_paired_r_diff_B_minus_A": sr.stats(
            ta[["bar_time", "r"]].merge(tb[["bar_time", "r"]], on="bar_time").eval("r_y - r_x")),
        "only_A_r": sr.stats(ta[~ta["bar_time"].isin(kb)]["r"]),
        "only_B_r": sr.stats(tb[~tb["bar_time"].isin(ka)]["r"]),
    }
    out["verdict"] = ("證據不足（沒有訊號或交易）" if not union or not (sig["sa"] | sig["sb"]).any() else
                      "實質不一致" if out["decision_disagreement"] >= MIN_DISAGREEMENT
                      or out["trade_jaccard"] < MIN_JACCARD else "影響小")
    return out


def training_alignment(frames, start, end, sample=300, seed=20261217):
    """Precondition: B's live-path features must equal the training frame's row for the same bar; A's should not.
    Builds the training frame with gold_recent_walk_forward's own code fed from the same MT5 bars."""
    import gold_recent_walk_forward as gwf

    def copy_rates(timeframe, s, e):
        df = frames[timeframe].rename(columns={"TICK_VOLUME": "TICKVOL", "REAL_VOLUME": "VOL"})
        naive = df["TIME_DT"].dt.tz_localize(None)
        return df.assign(TIME_DT=naive)[(naive >= s) & (naive <= e)].reset_index(drop=True)

    gwf.copy_rates = copy_rates
    train, features = gwf.build_feature_frame(start.tz_localize(None).to_pydatetime(),
                                              end.tz_localize(None).to_pydatetime())
    train = train.set_index("TIME_DT")
    bars = sr.ClosedBars(frames)
    gemini.get_mt5_data = bars
    rng = np.random.default_rng(seed)
    times = train.index[rng.choice(len(train), min(sample, len(train)), replace=False)]
    out = {}
    for name, lag in (("A_live", 0), ("B_training", 1)):
        bars.htf_lag = pd.Timedelta(minutes=lag)
        diffs = []
        for t in times:
            bars.now = pd.Timestamp(t, tz="UTC") + pd.Timedelta(minutes=1 - lag)
            pack = gemini.get_current_features()
            if pack is not None:
                diffs.append((pack[0][features].iloc[0].to_numpy(float) - train.loc[t, features].to_numpy(float)))
        d = np.abs(np.array(diffs))
        out[name] = {"rows": len(d), "max_abs_diff": dict(zip(features, np.round(d.max(axis=0), 6).tolist())),
                     "rows_all_trends_equal": float((d[:, [f.endswith("_TREND") for f in features]] == 0)
                                                    .all(axis=1).mean())}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.output.exists():
        raise SystemExit(f"Output already exists: {args.output}")
    start, end = pd.Timestamp(args.start, tz="UTC"), pd.Timestamp(args.end, tz="UTC")
    if not mt5.initialize(path=os.environ.get("XM_TERMINAL_PATH", r"D:\XM2\terminal64.exe")):
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        frames = sr.load_frames(start, end, exit_margin_days=4)
    finally:
        mt5.shutdown()
    model = xgb.XGBClassifier()
    model.load_model(sr.ROOT / gemini.MODEL_FILE)
    model.set_params(device="cpu")
    m1 = frames["M1"]
    alignment = training_alignment(frames, start, end)
    a = sr.score_bars(frames, model, start, end)
    b = sr.score_bars(frames, model, start, end, feature_lag=1)
    ta = sr.execute(m1, a, sr.entry_signal(a), entry_cost=ENTRY_COST, exit_occupies_bar=True)
    tb = sr.execute(m1, b, sr.entry_signal(b), entry_cost=ENTRY_COST, exit_occupies_bar=True)
    args.output.mkdir(parents=True)
    for name, df in (("scored_A", a), ("scored_B", b), ("trades_A", ta), ("trades_B", tb)):
        df.to_csv(args.output / f"{name}.csv", index=False)
    summary = {"task": "T-008", "window": [str(start), str(end)], "entry_cost": ENTRY_COST,
               "script_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=sr.ROOT, capture_output=True,
                                               text=True).stdout.strip(), "model_file": gemini.MODEL_FILE,
               "training_alignment": alignment, **compare(a, b, ta, tb)}
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str),
                                              encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
