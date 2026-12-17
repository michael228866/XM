"""Replay gemini.py's first live config (git 152b05a, run 2026-05-18 to 08-31) on MT5 history.

Question: was that config really profitable, and would it have stayed so after August?
Read-only: MT5 bars only, never sends orders. Reuses shadow_replay_v1's closed-bar feed and exit model,
and runs the old gemini.py from git so its features, model and meta overlay are the ones that traded.

    python -B replay_gemini_v1_config.py --start 2026-05-18 --end 2026-12-12 --output forward_reports/<dir>
"""
import argparse
import importlib.util
import json
import os
import subprocess
from pathlib import Path

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
import xgboost as xgb

import shadow_replay_v1 as sr

ROOT = Path(__file__).resolve().parent
V1_COMMIT = "152b05a"
# Signal log: last 3-class row 2026-08-25 09:49, first long-binary row 09:50 (README's 09-01 is the commit date).
V1_END = pd.Timestamp("2026-08-25 09:50", tz="UTC")
# Before this, live ran 0e6423d: TP 1.1 ATR and entries only when flat (log: TP/SL 0.55 until 05-27, 0.65 from 05-29 01:14).
V1_TP_SWITCH = pd.Timestamp("2026-05-29 01:14", tz="UTC")


def load_v1(out_dir):
    src = subprocess.run(["git", "show", f"{V1_COMMIT}:gemini.py"], cwd=ROOT, capture_output=True, check=True).stdout
    path = out_dir / f"gemini_{V1_COMMIT}.py"
    path.write_bytes(src)
    spec = importlib.util.spec_from_file_location("gemini_v1", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replay(v1, model, meta_model, meta_config, frames, start, end, exit_occupies_bar=False):
    """Old live loop, bar by bar: long only, up to MAX_OPEN_POSITIONS at once, no loss cooldown, no RSI floor.
    exit_occupies_bar: a position exiting inside the decision minute still counts as open at its open (T-009; the
    legacy False frees it there and lets a re-entry use that minute's open, see ledger O-029)."""
    bars = sr.ClosedBars(frames)
    v1.get_mt5_data = bars  # v1.get_trend also reads through this
    sr.gemini = v1  # simulate_exit reads MAX_HOLD_MINUTES (180 in v1)
    regime = None if meta_config is None else meta_config["regime_features"]
    m1 = frames["M1"]
    times = m1["TIME_DT"]
    scores, trades, open_exits = [], [], []
    for i in np.flatnonzero(((times >= start) & (times < end)).to_numpy()):
        bar_time = times.iloc[i]
        if (i + 1 >= len(m1) or bar_time.hour not in v1.ALLOWED_ENTRY_HOURS
                or bar_time.dayofweek not in v1.ALLOWED_ENTRY_WEEKDAYS):
            continue
        now = bar_time + pd.Timedelta(minutes=1)
        bars.now = now
        pack = v1.get_current_features(regime)
        if pack is None:
            continue
        feat, regime_df, _ = pack
        probs = model.predict_proba(feat)[0]
        buy, sell = float(probs[1]), float(probs[2])
        scores.append({"bar_time": bar_time, "replay_buy_prob": buy})
        open_exits = [(t, held) for t, held in open_exits if (t >= now if held else t > now)]
        rsi = float(feat["M1_RSI"].iloc[0])
        early = bar_time < V1_TP_SWITCH
        # Mirrors is_valid in the old live_trading_loop. shortcut: no daily loss guard or lot-minimum skip.
        if (len(open_exits) >= (1 if early else v1.MAX_OPEN_POSITIONS) or buy < v1.CONF_THRESHOLD or buy < sell
                or any(low <= rsi <= high for low, high in v1.EXCLUDED_RSI_RANGES)):
            continue
        entry_bar = m1.iloc[i + 1]
        spread = float(entry_bar["SPREAD"])
        if spread > v1.MAX_SPREAD_POINTS:
            continue
        risk_mult, _ = v1.get_meta_quality_and_risk_mult(meta_model, meta_config, regime_df, probs)
        atr = float(feat["ATR"].iloc[0])
        sl = max(atr * v1.SL_ATR_MULT, v1.MIN_SL_PRICE)
        tp = max(atr * (1.1 if early else v1.TP_ATR_MULT), v1.MIN_TP_PRICE)
        entry = entry_bar["OPEN"] + spread * 0.01  # buy at ask
        trade = sr.simulate_exit(m1.iloc[i + 1:], entry, sl, tp)
        trades.append({"bar_time": bar_time, "buy_prob": buy, "entry_price": entry, "sl_distance": sl,
                       "tp_distance": tp, "spread_points": spread, "risk_mult": risk_mult, **trade})
        # timeout fills at the exit bar's open (known then); TP/SL fill inside that minute
        open_exits.append((trade["exit_time"], exit_occupies_bar and trade["exit_reason"] != "timeout"))
    trades = pd.DataFrame(trades, columns=sr.TRADE_COLUMNS + ["risk_mult"])
    return pd.DataFrame(scores, columns=["bar_time", "replay_buy_prob"]), trades


def summarize(trades, risk_per_trade):
    t = trades.dropna(subset=["r"]).assign(weighted_r=lambda d: d["r"] * d["risk_mult"])

    def block(d):
        return {**sr.stats(d["r"]), "meta_weighted_r": round(float(d["weighted_r"].sum()), 3),
                "simple_return_pct": round(100 * risk_per_trade * float(d["weighted_r"].sum()), 1)}

    return {"v1_live_period": block(t[t["bar_time"] < V1_END]), "after_v1": block(t[t["bar_time"] >= V1_END]),
            "all": block(t),
            "by_month": {m: block(g) for m, g in t.groupby(t["bar_time"].dt.strftime("%Y-%m"))}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--output", required=True, type=Path)
    # strict is the default since 2026-12-17 (ledger O-029/O-032); --legacy-exit-minute reproduces older runs
    parser.add_argument("--legacy-exit-minute", action="store_true", help="free a position at its exit bar's open")
    args = parser.parse_args(argv)
    if args.output.exists():
        raise SystemExit(f"Output already exists: {args.output}")
    os.chdir(ROOT)  # v1 opens its model and meta files by bare name
    start, end = pd.Timestamp(args.start, tz="UTC"), pd.Timestamp(args.end, tz="UTC")
    args.output.mkdir(parents=True)
    v1 = load_v1(args.output)

    if not mt5.initialize(path=os.environ.get("XM_TERMINAL_PATH", r"D:\XM2\terminal64.exe")):
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        frames = sr.load_frames(start, end)
    finally:
        mt5.shutdown()

    model = xgb.XGBClassifier()
    model.load_model(ROOT / v1.MODEL_FILE)
    model.set_params(device="cpu")
    meta_model, meta_config = v1.load_meta_overlay()
    scores, trades = replay(v1, model, meta_model, meta_config, frames, start, end, not args.legacy_exit_minute)

    live_end = min(end, V1_END)
    log, opened = sr.load_live(start, live_end)
    in_live = trades["bar_time"] < live_end
    table, parity = sr.compare(scores[scores["bar_time"] < live_end], trades[in_live].drop(columns="risk_mult"),
                               log, opened)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    summary = {"window": [str(start), str(end)], "script_commit": head, "strict_exit_minute": not args.legacy_exit_minute, "v1_commit": V1_COMMIT,
               "model_file": v1.MODEL_FILE,
               "v1_settings": {k: getattr(v1, k) for k in ("CONF_THRESHOLD", "TP_ATR_MULT", "SL_ATR_MULT",
                                                           "MAX_HOLD_MINUTES", "MAX_OPEN_POSITIONS",
                                                           "MAX_SPREAD_POINTS", "RISK_PER_TRADE")},
               "replay": summarize(trades, v1.RISK_PER_TRADE), "live_vs_replay_v1_period": parity}
    trades.to_csv(args.output / "trades.csv", index=False)
    table.to_csv(args.output / "comparison_v1_period.csv", index=False)
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str),
                                              encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
