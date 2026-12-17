"""T-005 v2: among bars that pass gemini's RSI gates, do model-score signals (>= threshold) time entries better
than the same signal mask circularly shifted (keeps signal count and clustering)?

Pre-declared in AGENT_TASKS.md (T-005 v2) before computing. Reads MT5 bars only, never trades.

    python -B gemini_random_baseline_v1.py --start 2026-09-01 --end 2026-12-12 --output forward_reports/<dir>
        [--regression forward_reports/<earlier replay>/comparison.csv]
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
MIN_USEFUL_R = 0.05
NS_MIN = 60 * 10**9


class FastExecutor:
    """sr.execute's rules (exit minute occupied) on integer arrays, every candidate's exit precomputed once."""

    def __init__(self, m1, scored, entry_cost):
        self.scored = scored.reset_index(drop=True)
        # as_unit: MT5 times arrive as datetime64[s]; a bare int64 cast would not be in ns like exit_ns below
        self.decision = (self.scored["bar_time"] + pd.Timedelta(minutes=1)).dt.as_unit("ns").astype("int64").to_numpy()
        n = len(self.scored)
        self.exit_ns, self.r, self.ok = np.full(n, -1, np.int64), np.full(n, np.nan), np.zeros(n, bool)
        self.timeout = np.zeros(n, bool)  # a timeout fills at the exit bar's open, so that minute is free again
        for j in range(n):  # one-row execute = this bar's own entry, spread gate and exit
            t = sr.execute(m1, self.scored.iloc[[j]], np.array([True]), entry_cost)
            if len(t):
                self.ok[j], self.exit_ns[j], self.r[j] = True, pd.Timestamp(t["exit_time"].iloc[0]).value, t["r"].iloc[0]
                self.timeout[j] = t["exit_reason"].iloc[0] == "timeout"
        if np.isnan(self.r[self.ok]).any():
            raise SystemExit("a candidate has no resolved exit (data_end); the 1-day exit margin is not enough")

    def run(self, signal_idx):
        busy = last_loss = None
        inclusive = True
        taken = []
        cool = gemini.LOSS_COOLDOWN_MINUTES * NS_MIN
        for j in signal_idx:
            d = self.decision[j]
            if busy is not None and (d <= busy if inclusive else d < busy):
                continue
            if last_loss is not None and d - last_loss < cool:
                continue
            if not self.ok[j]:
                continue
            taken.append(j)
            busy, inclusive = self.exit_ns[j], not self.timeout[j]
            last_loss = busy if self.r[j] < 0 else None
        return np.array(taken, int)


def max_drawdown(r):
    cum = np.cumsum(r)
    return float((np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:] - cum).max()) if len(r) else 0.0


def monthly(scored, idx, r):
    t = pd.DataFrame({"m": scored["bar_time"].iloc[idx].dt.strftime("%Y-%m").to_numpy(), "r": r})
    out = {}
    for m, g in t.groupby("m"):
        out[m] = {**sr.stats(g["r"]), "cum_r": round(float(g["r"].sum()), 3), "max_dd_r": round(max_drawdown(g["r"].to_numpy()), 3)}
    return out


def null_summary(means, m):
    med = float(np.median(means))
    return {"median": med, "p5": float(np.percentile(means, 5)), "p95": float(np.percentile(means, 95)),
            "delta": m - med, "p_one_sided": (1 + int((means >= m).sum())) / (len(means) + 1),
            "detectable_delta": float(np.percentile(means, 95)) - med}


def run_cost(m1, scored, entry_cost, rng_seed=SEED, draws=DRAWS):
    fast = FastExecutor(m1, scored, entry_cost)
    rsi_ok = sr.entry_signal(scored.assign(replay_buy_prob=1.0))  # RSI gates only (score forced past threshold)
    signal = sr.entry_signal(scored)  # RSI gates + score threshold
    cand = np.flatnonzero(rsi_ok)
    model_mask = signal[cand]
    k = int(model_mask.sum())
    model_idx = fast.run(cand[model_mask])
    reference = sr.execute(m1, scored, signal, entry_cost, exit_occupies_bar=True)
    if (len(reference) != len(model_idx)
            or not np.allclose(reference["r"].to_numpy(), fast.r[model_idx])):
        raise SystemExit("fast executor does not reproduce sr.execute on the model signal")
    model_r = fast.r[model_idx]
    m = float(model_r.mean())
    rng = np.random.default_rng(rng_seed)
    shifts = rng.integers(1, len(cand), draws)
    shift_means, shift_counts = np.empty(draws), np.empty(draws, int)
    for d, sh in enumerate(shifts):
        taken = fast.run(cand[np.roll(model_mask, sh)])
        shift_means[d], shift_counts[d] = fast.r[taken].mean(), len(taken)
    for sh in shifts[:3]:  # shifted paths must match the reference executor too
        mask = np.zeros(len(scored), bool)
        mask[cand[np.roll(model_mask, sh)]] = True
        ref = sr.execute(m1, scored, mask, entry_cost, exit_occupies_bar=True)
        if not np.allclose(ref["r"].to_numpy(), fast.r[fast.run(np.flatnonzero(mask))]):
            raise SystemExit("fast executor diverges from sr.execute on a shifted mask")
    uni_rsi, uni_all = np.empty(draws), np.empty(draws)
    k_all = int(signal.sum())
    for d in range(draws):
        uni_rsi[d] = fast.r[fast.run(np.sort(rng.choice(cand, k, replace=False)))].mean()
        uni_all[d] = fast.r[fast.run(np.sort(rng.choice(len(scored), k_all, replace=False)))].mean()
    days = (scored["bar_time"].iloc[-1] - scored["bar_time"].iloc[0]).days + 1
    shift = null_summary(shift_means, m)
    if shift["p_one_sided"] <= 0.05:
        verdict = "模型分數提供增量時機價值（探索性）"
    elif shift["detectable_delta"] <= MIN_USEFUL_R:
        verdict = "未顯示增量價值，且本設計足以偵測 0.05R"
    else:
        verdict = "無法判定：檢定力不足"
    return {"entry_cost": entry_cost, "rsi_candidates": int(len(cand)), "signals_k": k,
            "model": {**sr.stats(pd.Series(model_r)), "trades_per_day": round(len(model_r) / days, 3),
                      "cum_r": round(float(model_r.sum()), 3), "max_dd_r": round(max_drawdown(model_r), 3),
                      "by_month": monthly(scored, model_idx, model_r)},
            "shift_null": {**shift, "trades_median": float(np.median(shift_counts)),
                           "trades_range": [int(shift_counts.min()), int(shift_counts.max())]},
            "uniform_within_rsi": null_summary(uni_rsi, m),
            "whole_rule_vs_uniform_session": null_summary(uni_all, m),
            "every_rsi_candidate": sr.stats(pd.Series(fast.r[fast.run(cand)])),
            "verdict": verdict}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--regression", type=Path, help="earlier replay comparison.csv whose trades must reappear")
    parser.add_argument("--reuse", type=Path, help="earlier output dir: take its scored_bars.csv and m1_bars.csv, skip MT5")
    args = parser.parse_args(argv)
    if args.output.exists():
        raise SystemExit(f"Output already exists: {args.output}")
    start, end = pd.Timestamp(args.start, tz="UTC"), pd.Timestamp(args.end, tz="UTC")
    if args.reuse:
        scored = pd.read_csv(args.reuse / "scored_bars.csv", parse_dates=["bar_time"])
        m1 = pd.read_csv(args.reuse / "m1_bars.csv", parse_dates=["TIME_DT"])
    else:
        if not mt5.initialize(path=os.environ.get("XM_TERMINAL_PATH", r"D:\XM2\terminal64.exe")):
            raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
        try:
            frames = sr.load_frames(start, end, exit_margin_days=4)  # v2.1: Friday-night entries exit after the weekend
        finally:
            mt5.shutdown()
        model = xgb.XGBClassifier()
        model.load_model(sr.ROOT / gemini.MODEL_FILE)
        model.set_params(device="cpu")
        scored = sr.score_bars(frames, model, start, end)
        m1 = frames["M1"]
    args.output.mkdir(parents=True)
    scored.to_csv(args.output / "scored_bars.csv", index=False)
    m1.to_csv(args.output / "m1_bars.csv", index=False)
    summary = {"task": "T-005 v2", "window": [str(start), str(end)], "draws": DRAWS, "seed": SEED,
               "script_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=sr.ROOT, capture_output=True,
                                               text=True).stdout.strip(), "model_file": gemini.MODEL_FILE,
               "reused_bars_from": str(args.reuse) if args.reuse else None}
    legacy = sr.execute(m1, scored, sr.entry_signal(scored))  # earlier replays' semantics, no extra cost
    strict = sr.execute(m1, scored, sr.entry_signal(scored), exit_occupies_bar=True)
    summary["semantics_change"] = {"legacy": sr.stats(legacy["r"]), "exit_minute_occupied": sr.stats(strict["r"])}
    if args.regression is not None:
        old = pd.read_csv(args.regression, parse_dates=["bar_time"]).dropna(subset=["entry_price"])
        same = (len(old) == len(legacy) and (old["bar_time"].to_numpy() == legacy["bar_time"].to_numpy()).all()
                and np.allclose(old["r"].to_numpy(), legacy["r"].to_numpy())
                and np.allclose(old["entry_price"].to_numpy(), legacy["entry_price"].to_numpy())
                and (old["exit_reason"].to_numpy() == legacy["exit_reason"].to_numpy()).all())
        summary["regression_vs_earlier_replay"] = {"earlier_trades": int(len(old)), "match": bool(same)}
    for cost in (0.085, 0.0):
        summary[f"entry_cost_{cost}"] = run_cost(m1, scored, cost)
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str),
                                              encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items()}, indent=2, ensure_ascii=False, default=str)[:6000])


if __name__ == "__main__":
    main()
