"""Parallel forward shadow (phase 7): one MT5 data snapshot, each model scored once per bar, several virtual accounts
with different sizing / risk rules on the same signals. SIMULATION ONLY: this module never calls order_send and never
changes gemini.py, its model or any live setting.

Registration (rules, costs, accounts, observation period, acceptance tests) is REGISTRATION below, frozen by the commit
that introduces it; see PARALLEL_SHADOW_REGISTRATION_V1.md. Changing it after the forward start needs a new version.

    python -B parallel_shadow_v1.py snapshot --out <dir> [--end "YYYY-MM-DD HH:MM"]   # read-only MT5 fetch
    python -B parallel_shadow_v1.py run --snapshot <dir> --out <dir> [--start ..] [--end ..]
    python -B parallel_shadow_v1.py evaluate --out <run dir>  # registered final test; refuses any other window
    python -B parallel_shadow_v1.py validate --out <dir>      # pipeline checks on already-inspected history
    python -B parallel_shadow_v1.py selftest

Times are MT5 server time (the CSV / chart clock). A trade still open at the snapshot end is reported as open and is
not counted in any metric.
"""
import argparse
import hashlib
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent

REGISTRATION = {
    "version": "parallel_shadow_v1",
    "forward_start_server": "2026-12-21 00:00",
    "evaluation_end_server": "2027-06-30 23:59",
    "initial_balance": 10000.0,
    "broker": {"min_lot": 0.01, "lot_step": 0.001, "contract_oz": 100,
               "note": "GOLD# symbol_info at registration (2026-12-18): volume_min 0.01, volume_step 0.001"},
    "barrier": {
        "model": "gold_barrier_final_xgb.json", "params": "barrier_final_train.FINAL_PARAMS",
        "cost": "entry-bar SPREAD x 1.204 + 5 points per round trip (T-028 K1)",
        "accounts": {
            "original": {"sizing": "PCT", "guards": ["DD", "LS", "LP", "RG", "DL"]},
            "no_rg": {"sizing": "PCT", "guards": ["DD", "LS", "LP", "DL"]},
            "fixed_lot": {"sizing": "LOT", "guards": []},
            "equal_risk": {"sizing": "USD", "guards": []},
            "pct_no_guards": {"sizing": "PCT", "guards": []},
        },
        "fixed_lot_rule": "INIT x 0.028 / median stop cost (max(ATR x 2.0, 0.6) x 100 + SPREAD x 1.204) over all closed M1 bars in the barrier entry hours/weekdays of the CALIBRATION window; frozen for the whole observation period",
    },
    "gemini": {
        "model": "gemini.MODEL_FILE (gold_long_recent_candidate_xgb.json, unchanged)",
        "entry_rules": "shadow_replay_v1.entry_signal + execute gates: one position, 15-min loss cooldown, spread limit",
        "cost": "entry at ask (bar open + bar SPREAD) + 0.085 per round trip (T-010 convention)",
        "risk_per_trade": 0.005,
        "risk_note": "the value in gemini.py on disk at registration (user change 0.02 -> 0.005, uncommitted)",
        "accounts": {
            "original": {"sizing": "PCT", "rg": True, "daily_loss": True},
            "no_rg": {"sizing": "PCT", "rg": False, "daily_loss": True},
            "fixed_lot": {"sizing": "LOT", "rg": False, "daily_loss": False, "lot": None},
            "equal_risk": {"sizing": "USD", "rg": False, "daily_loss": False},
        },
        "fixed_lot_rule": "INIT x 0.005 / median stop cost (max(ATR x 1.6, 0.6) x 100 + SPREAD) over all closed M1 bars in gemini's entry hours/weekdays of the CALIBRATION window; frozen for the whole observation period",
    },
    "calibration_window": "the 45 calendar days before forward_start_server, computed by the run itself (ATR = 14-bar mean M1 true range, the same in both systems); no one inspects it beforehand",
    "acceptance": {
        "statistic": "annualised daily Sharpe difference (daily P&L / previous equity), ISO-week block bootstrap 2000, seed 20261221",
        "tests": ["barrier no_rg - original", "barrier fixed_lot - equal_risk", "gemini no_rg - original",
                  "gemini fixed_lot - equal_risk"],
        "multiplicity": "Holm over the four tests, alpha 0.05 two-sided",
        "min_closed_trades": 60,
        "preferred_if": "Holm-significant Sharpe gain AND max drawdown % no worse than 1.25 x the comparison account AND net P&L > 0",
        "otherwise": "no change recommended; evidence insufficient or no gain",
        "interim": "monthly descriptive reports only; no test before evaluation_end_server",
    },
}

TF_NAMES = ["M1", "M2", "M3", "M4", "M5", "M6", "M10", "M12", "M15", "M20", "M30", "H1", "H2", "H3", "H4", "H6",
            "H8", "H12", "Daily", "Weekly", "Monthly"]
WARMUP_BARS = 600  # per timeframe before the scoring start (Monthly 20-bar trend needs ~21)


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tf_const(mt5, name):
    return {"Daily": mt5.TIMEFRAME_D1, "Weekly": mt5.TIMEFRAME_W1, "Monthly": mt5.TIMEFRAME_MN1}.get(
        name, getattr(mt5, f"TIMEFRAME_{name}", None))


def bar_len(name):
    if name in ("Daily", "Weekly", "Monthly"):
        return {"Daily": pd.Timedelta(days=1), "Weekly": pd.Timedelta(days=7), "Monthly": pd.DateOffset(months=1)}[name]
    return pd.Timedelta(minutes=int(name[1:]) * (60 if name[0] == "H" else 1))


# ---------------------------------------------------------------- snapshot (single data source)

def snapshot(out, start, end=None):
    """Read-only MT5 fetch of every timeframe from `start` (minus warm-up) to `end` (server time); only CLOSED bars.
    Written in the CSV export layout the barrier pipeline reads, plus a manifest with sha256."""
    import MetaTrader5 as mt5
    if not mt5.initialize():
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        last = mt5.copy_rates_from_pos("GOLD#", mt5.TIMEFRAME_M1, 0, 1)
        server_now = pd.to_datetime(int(last[0]["time"]), unit="s") + pd.Timedelta(minutes=1)
        end = min(pd.Timestamp(end), server_now) if end else server_now
        out = Path(out); out.mkdir(parents=True, exist_ok=True)
        info = mt5.symbol_info("GOLD#")
        man = {"retrieved_utc": datetime.now(timezone.utc).isoformat(), "terminal": mt5.terminal_info().path,
               "server": mt5.account_info().server if mt5.account_info() else None, "end_server": str(end),
               "start_server": str(start), "symbol": {"volume_min": info.volume_min, "volume_step": info.volume_step,
                                                      "contract": info.trade_contract_size, "point": info.point},
               "files": {}}
        for name in TF_NAMES:
            step = bar_len(name)
            approx = pd.Timedelta(days=31) if name == "Monthly" else step
            count = int((end - pd.Timestamp(start)) / approx) + WARMUP_BARS
            # MT5 bar times are the server clock stored as epoch; a naive datetime would be read in the PC's local zone
            rates = mt5.copy_rates_from("GOLD#", tf_const(mt5, name), end.tz_localize("UTC").to_pydatetime(), count)
            if rates is None or len(rates) == 0:
                raise SystemExit(f"{name}: copy_rates_from failed {mt5.last_error()}")
            df = pd.DataFrame(rates)
            t = pd.to_datetime(df["time"], unit="s")
            closed = (t + step) <= end  # drop the still-forming bar
            df, t = df[closed.to_numpy()], t[closed]
            f = pd.DataFrame({"<DATE>": t.dt.strftime("%Y.%m.%d"), "<TIME>": t.dt.strftime("%H:%M:%S"),
                              "<OPEN>": df["open"], "<HIGH>": df["high"], "<LOW>": df["low"], "<CLOSE>": df["close"],
                              "<TICKVOL>": df["tick_volume"], "<VOL>": df["real_volume"], "<SPREAD>": df["spread"]})
            path = out / f"GOLD#_{name}_snapshot.csv"
            f.to_csv(path, sep="\t", index=False)
            man["files"][path.name] = {"rows": int(len(f)), "first": str(t.iloc[0]), "last": str(t.iloc[-1]),
                                       "sha256": sha256_file(path)}
        (out / "snapshot_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
        return man
    finally:
        mt5.shutdown()


def read_tf(snap, name):
    f = pd.read_csv(Path(snap) / f"GOLD#_{name}_snapshot.csv", sep="\t")
    f.columns = [c.strip("<>") for c in f.columns]
    f["TIME_DT"] = pd.to_datetime(f["DATE"] + " " + f["TIME"], format="%Y.%m.%d %H:%M:%S")
    return f


# ---------------------------------------------------------------- barrier

def barrier_frame(data_dir):
    """The barrier feature pipeline (drl_trading_v2.load_and_prepare_data) pointed at `data_dir`, model probabilities.
    Unlike prepare_barrier_data, the last HORIZON bars are kept (no label is needed)."""
    import drl_trading_v2
    from barrier_meta_overlay import load_final_model
    old = drl_trading_v2.DATA_DIR
    drl_trading_v2.DATA_DIR = str(data_dir)
    try:
        df, features = drl_trading_v2.load_and_prepare_data()
    finally:
        drl_trading_v2.DATA_DIR = old
    df = df.dropna(subset=features + ["ATR"]).reset_index(drop=True)
    probs = load_final_model().predict_proba(df[features]).astype("float32")
    return df, features, probs


def barrier_accounts(df, probs, start, end, reg=REGISTRATION, lot=None):
    from barrier_final_train import FINAL_PARAMS
    from sizing_risk_ablation_v1 import arrays, sim
    P = dict(FINAL_PARAMS, extra_cost_points=5.0)
    m = ((df["TIME_DT"] >= start) & (df["TIME_DT"] < end)).to_numpy()
    d, pr = df[m].reset_index(drop=True), probs[m]
    a = arrays(d, pr, P)
    init, br = reg["initial_balance"], reg["broker"]
    out = {"bars": int(len(d)), "accounts": {}}
    cand = pd.DataFrame({"time": d["TIME_DT"], "p_buy": a["p1"], "p_sell": a["p2"], "spread_pts": d["SPREAD"],
                         "atr": a["atr"], "rsi": a["rsi"], "hour": a["hour"], "weekday": a["wd"],
                         "sl_distance": np.maximum(a["atr"] * P["sl_atr"], P["min_sl_price"]),
                         "tp_distance": np.maximum(a["atr"] * P["tp_atr"], P["min_tp_price"]),
                         "signal_bar": a["base"], "episode_start": a["base"] & ~a["base_prev"],
                         "prob_pass": (a["p1"] >= P["threshold"]) & (a["p1"] >= a["p2"])})
    out["candidates"] = cand[cand["prob_pass"]].reset_index(drop=True)
    for name, acc in reg["barrier"]["accounts"].items():
        res = sim(a, P, acc["sizing"], set(acc["guards"]), unit_lot=lot, init=init, stop_out=0.0,
                  lot_round=True, lot_step=br["lot_step"], min_lot=br["min_lot"])
        tr = pd.DataFrame(res["trades"])
        if len(tr):
            tr["entry_time"], tr["exit_time"] = d["TIME_DT"].to_numpy()[tr["entry_i"]], d["TIME_DT"].to_numpy()[tr["exit_i"]]
            tr["status"] = np.where(tr["reason"] == "data_end", "open", "closed")
        ep = pd.DataFrame(res["episodes"], columns=["i", "status"])
        ep["time"] = d["TIME_DT"].to_numpy()[ep["i"]] if len(ep) else []
        out["accounts"][name] = {"trades": tr, "episodes": ep}
    out["times"] = pd.DatetimeIndex(d["TIME_DT"])
    out["close"] = a["close"]
    return out


# ---------------------------------------------------------------- gemini

def gemini_frames(snap):
    """Snapshot -> shadow_replay_v1 frame layout (upper-case columns, TIME_DT labelled UTC on the server clock)."""
    import shadow_replay_v1 as sr
    frames = {}
    for name in sr.TIMEFRAMES:
        f = read_tf(snap, name)
        f = f.rename(columns={"TICKVOL": "TICK_VOLUME", "VOL": "REAL_VOLUME"})
        f["TIME_DT"] = f["TIME_DT"].dt.tz_localize("UTC")
        frames[name] = f[["TIME_DT", "OPEN", "HIGH", "LOW", "CLOSE", "TICK_VOLUME", "SPREAD", "REAL_VOLUME"]]
    return frames


def gemini_scores(snap, start, end, cache=None):
    """Score every bar gemini would score, once; cached by bar_time so later runs only score new bars."""
    import xgboost as xgb
    import gemini
    import shadow_replay_v1 as sr
    frames = gemini_frames(snap)
    s0, e0 = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    old = pd.read_csv(cache, parse_dates=["bar_time"]) if cache and Path(cache).exists() else None
    if old is not None:
        old["bar_time"] = pd.to_datetime(old["bar_time"], utc=True)
        s_new = max(s0, old["bar_time"].max() + pd.Timedelta(minutes=1))
    else:
        s_new = s0
    model = xgb.XGBClassifier()
    model.load_model(str(ROOT / gemini.MODEL_FILE))
    new = sr.score_bars(frames, model, s_new, e0) if s_new < e0 else pd.DataFrame(columns=["i", "bar_time", "replay_buy_prob", "rsi", "atr"])
    m1 = frames["M1"]
    new = new.drop(columns="i")
    scored = pd.concat([old, new], ignore_index=True) if old is not None else new
    scored = scored[(scored["bar_time"] >= s0) & (scored["bar_time"] < e0)].drop_duplicates("bar_time").sort_values("bar_time")
    if cache:
        scored.to_csv(cache, index=False)
    idx = pd.Index(m1["TIME_DT"]).get_indexer(scored["bar_time"])
    scored = scored.assign(i=idx).reset_index(drop=True)
    return m1, scored[scored["i"] >= 0].reset_index(drop=True)


def fixed_lots(df, forward_start, reg=REGISTRATION):
    """Registered fixed-lot rule for both systems, from the barrier feature frame `df` (M1 ATR and SPREAD):
    INIT x risk / median stop cost over the 45 days before the forward start, in each system's entry hours."""
    import gemini
    from barrier_final_train import FINAL_PARAMS as B
    t0 = pd.Timestamp(forward_start)
    w = df[(df["TIME_DT"] >= t0 - pd.Timedelta(days=45)) & (df["TIME_DT"] < t0)]
    if len(w) < 10000:
        raise SystemExit(f"calibration window has {len(w)} M1 bars; the snapshot must start >= 45 days before {t0}")
    h, wd, atr, sp = w["TIME_DT"].dt.hour, w["TIME_DT"].dt.dayofweek, w["ATR"], w["SPREAD"]
    b = h.isin(B["allowed_entry_hours"]) & wd.isin(B["allowed_entry_weekdays"])
    g = h.isin(list(gemini.ALLOWED_ENTRY_HOURS)) & wd.isin(list(gemini.ALLOWED_ENTRY_WEEKDAYS))
    b_cost = float((np.maximum(atr[b] * B["sl_atr"], B["min_sl_price"]) * 100 + sp[b] * 1.204).median())
    g_cost = float((np.maximum(atr[g] * gemini.SL_ATR_MULT, gemini.MIN_SL_PRICE) * 100 + sp[g]).median())
    init = reg["initial_balance"]
    return {"barrier": init * 0.028 / b_cost, "barrier_median_stop_cost": b_cost,
            "gemini": init * reg["gemini"]["risk_per_trade"] / g_cost, "gemini_median_stop_cost": g_cost,
            "window": [str(t0 - pd.Timedelta(days=45)), str(t0)], "bars": int(len(w))}


def normalize_lot(raw, br, min_lot_risk_mult=1.5):
    """gemini.normalize_lot without MT5: below the minimum, round up only if raw x 1.5 reaches it."""
    if raw < br["min_lot"]:
        return br["min_lot"] if raw * min_lot_risk_mult >= br["min_lot"] else None
    return round(math.floor(raw / br["lot_step"] + 1e-9) * br["lot_step"], 6)


def gemini_account(m1, scored, signal, acc, reg=REGISTRATION, exits=None, entry_cost=0.085, lot_fixed=None):
    """shadow_replay_v1.execute per account: one position, 15-min loss cooldown, spread limit, plus the account's
    sizing, rolling-PF guard (30 / 18 / 1.15 / x0.5 on $ P&L), daily loss lock (5% of the day's start balance) and the
    broker lot floor. Every skipped signal bar gets a reason."""
    import gemini
    import shadow_replay_v1 as sr
    br, init, risk = reg["broker"], reg["initial_balance"], reg["gemini"]["risk_per_trade"]
    exits = {} if exits is None else exits
    bal, trades, rejects, pnls = init, [], [], []
    busy_until, busy_incl, last_loss_exit = None, False, None
    day, day_start = None, init
    data_end = m1["TIME_DT"].iloc[-1]
    for row in scored[signal].itertuples(index=False):
        dt = row.bar_time + pd.Timedelta(minutes=1)
        # realise closed trades up to the decision time (balance and lock follow exits)
        if dt.normalize() != day:
            day, day_start = dt.normalize(), bal
        why = None
        if busy_until is not None and (dt <= busy_until if busy_incl else dt < busy_until):
            why = "occupied"
        elif last_loss_exit is not None and dt - last_loss_exit < pd.Timedelta(minutes=gemini.LOSS_COOLDOWN_MINUTES):
            why = "loss_cooldown"
        elif acc["daily_loss"] and bal - day_start <= -day_start * gemini.MAX_DAILY_LOSS_PCT:
            why = "daily_loss_lock"
        sl = max(row.atr * gemini.SL_ATR_MULT, gemini.MIN_SL_PRICE)
        tp = max(row.atr * gemini.TP_ATR_MULT, gemini.MIN_TP_PRICE)
        bar = m1.iloc[row.i + 1] if row.i + 1 < len(m1) else None
        if why is None and bar is None:
            why = "no_next_bar"
        if why is None:
            sp = float(bar["SPREAD"])
            if sp + entry_cost / gemini.PRICE_PER_POINT > gemini.get_spread_limit_points(tp):
                why = "spread_limit"
        if why is None:
            stop_cost = sl * 100.0 + sp * gemini.PRICE_PER_POINT * 100.0
            mult = 1.0
            if acc["rg"] and len(pnls) >= 18:
                r = np.asarray(pnls[-30:])
                gl = -r[r < 0].sum()
                if (r[r > 0].sum() / gl if gl > 0 else np.inf) < 1.15:
                    mult = 0.5
            raw = {"PCT": bal * risk * mult / stop_cost, "USD": init * risk * mult / stop_cost, "LOT": (lot_fixed or 0.0) * mult}[acc["sizing"]]
            lot = normalize_lot(raw, br)
            if lot is None:
                why = "lot_below_minimum"
        if why is not None:
            rejects.append({"bar_time": row.bar_time, "reason": why, "buy_prob": row.replay_buy_prob})
            continue
        entry = bar["OPEN"] + sp * gemini.PRICE_PER_POINT + entry_cost
        if row.i not in exits:
            exits[row.i] = sr.simulate_exit(m1.iloc[row.i + 1:row.i + 401], entry, sl, tp)
        x = exits[row.i]
        open_ = x["exit_reason"] == "data_end" or not np.isfinite(x["exit_price"])
        pnl = 0.0 if open_ else (x["exit_price"] - entry) * 100.0 * lot
        trades.append({"bar_time": row.bar_time, "buy_prob": row.replay_buy_prob, "entry_price": entry, "sl_distance": sl,
                       "tp_distance": tp, "spread_points": sp, "lot": lot, "raw_lot": raw, "rg_mult": mult,
                       "stop_cost": stop_cost, "bal_before": bal, **x, "pnl": pnl,
                       "status": "open" if open_ else "closed"})
        if open_:
            busy_until, busy_incl = data_end + pd.Timedelta(days=3650), True  # nothing after an open position
            continue
        bal += pnl
        pnls.append(pnl)
        trades[-1]["bal_after"] = bal
        busy_until, busy_incl = x["exit_time"], x["exit_reason"] != "timeout"
        last_loss_exit = x["exit_time"] if x["r"] < 0 else None
    return pd.DataFrame(trades), pd.DataFrame(rejects)


def gemini_accounts(m1, scored, reg=REGISTRATION, lot_fixed=None):
    import shadow_replay_v1 as sr
    signal = sr.entry_signal(scored) if len(scored) else np.zeros(0, bool)
    exits, out = {}, {}
    for name, acc in reg["gemini"]["accounts"].items():
        tr, rj = gemini_account(m1, scored, signal, acc, reg, exits, lot_fixed=lot_fixed)
        out[name] = {"trades": tr, "rejects": rj}
    cand = scored.assign(entry_signal=signal)
    return out, cand


# ---------------------------------------------------------------- metrics and report

def account_metrics(closed, start, end, init):
    """closed: DataFrame with exit_time, pnl, bal_before (closed trades only). Daily returns on previous equity over
    every weekday in [start, end)."""
    from sizing_risk_ablation_v1 import longest_dd_days, sharpe, sortino
    days = pd.bdate_range(pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize() - pd.Timedelta(days=1))
    if closed.empty:
        return {"closed_trades": 0}, pd.Series(0.0, index=days)
    c = closed.sort_values("exit_time")
    pnl_d = c.groupby(pd.to_datetime(c["exit_time"]).dt.tz_localize(None).dt.normalize())["pnl"].sum()
    days = days.union(pnl_d.index)
    pnl_d = pnl_d.reindex(days, fill_value=0.0)
    eq_end = init + pnl_d.cumsum()
    r = pnl_d / eq_end.shift(1).fillna(init)
    eq = np.r_[init, init + c["pnl"].cumsum().to_numpy()]
    peak = np.maximum.accumulate(eq)
    when = np.r_[np.datetime64(pd.Timestamp(start)), pd.to_datetime(c["exit_time"]).dt.tz_localize(None).to_numpy()]
    g = c["pnl"]
    return {"closed_trades": int(len(c)), "net": round(float(g.sum()), 2),
            "pf": round(float(g[g > 0].sum() / -g[g < 0].sum()), 4) if (g < 0).any() else None,
            "win_rate": round(float((g > 0).mean()), 4), "max_dd_pct": round(float(((eq - peak) / peak).min()), 4),
            "longest_dd_days": round(longest_dd_days(eq, when, np.datetime64(pd.Timestamp(end))), 1),
            "sharpe_daily_ann": round(sharpe(r), 3) if len(r) > 2 else None,
            "sortino_daily_ann": round(sortino(r), 3) if len(r) > 2 else None}, r


def run(snap, out, start=None, end=None, reg=REGISTRATION, systems=("barrier", "gemini")):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    man = json.loads((Path(snap) / "snapshot_manifest.json").read_text(encoding="utf-8"))
    start = pd.Timestamp(start or reg["forward_start_server"])
    end = min(pd.Timestamp(end or man["end_server"]), pd.Timestamp(reg["evaluation_end_server"]))
    if end <= start:
        raise SystemExit(f"snapshot ends {man['end_server']}, not after the window start {start}: nothing to simulate yet")
    summary = {"registration": reg["version"], "snapshot": str(snap), "snapshot_end": man["end_server"],
               "window": [str(start), str(end)], "run_utc": datetime.now(timezone.utc).isoformat(),
               "note": "simulation only; open trades excluded from metrics", "systems": {},
               "code_sha256": {f: sha256_file(ROOT / f) for f in ("parallel_shadow_v1.py", "gemini.py", "shadow_replay_v1.py",
                                                                  "sizing_risk_ablation_v1.py", "drl_trading_v2.py",
                                                                  "gold_long_recent_candidate_xgb.json", "gold_barrier_final_xgb.json")}}
    init = reg["initial_balance"]
    df, features, probs = barrier_frame(snap)
    lots = fixed_lots(df, reg["forward_start_server"] if start >= pd.Timestamp(reg["forward_start_server"]) else start, reg)
    summary["fixed_lots"] = lots
    if "barrier" in systems:
        b = barrier_accounts(df, probs, start, end, reg, lot=lots["barrier"])
        d = out / "barrier"; d.mkdir(exist_ok=True)
        b["candidates"].to_csv(d / "candidates.csv", index=False)
        summary["systems"]["barrier"] = {"bars": b["bars"], "prob_pass_bars": int(len(b["candidates"])), "accounts": {}}
        for name, x in b["accounts"].items():
            x["trades"].to_csv(d / f"{name}_trades.csv", index=False)
            x["episodes"].to_csv(d / f"{name}_episodes.csv", index=False)
            tr = x["trades"]
            closed = tr[tr["status"] == "closed"] if len(tr) else tr
            m, _ = account_metrics(closed, start, end, init)
            m["open_trades"] = int((tr["status"] == "open").sum()) if len(tr) else 0
            m["episode_status"] = x["episodes"]["status"].value_counts().to_dict() if len(x["episodes"]) else {}
            summary["systems"]["barrier"]["accounts"][name] = m
    if "gemini" in systems:
        m1, scored = gemini_scores(snap, start, end, cache=out / "gemini_scores_cache.csv")
        g, cand = gemini_accounts(m1, scored, reg, lot_fixed=lots["gemini"])
        d = out / "gemini"; d.mkdir(exist_ok=True)
        cand.to_csv(d / "candidates.csv", index=False)
        summary["systems"]["gemini"] = {"scored_bars": int(len(scored)), "entry_signals": int(cand["entry_signal"].sum()) if len(cand) else 0,
                                        "accounts": {}}
        for name, x in g.items():
            if len(x["trades"]):  # same rule as barrier: a trade not closed by the window end is open
                late = pd.to_datetime(x["trades"]["exit_time"], utc=True) >= pd.Timestamp(end, tz="UTC")
                x["trades"].loc[late, "status"] = "open"
            x["trades"].to_csv(d / f"{name}_trades.csv", index=False)
            x["rejects"].to_csv(d / f"{name}_rejects.csv", index=False)
            tr = x["trades"]
            closed = tr[tr["status"] == "closed"] if len(tr) else tr
            m, _ = account_metrics(closed, start, end, init)
            m["open_trades"] = int((tr["status"] == "open").sum()) if len(tr) else 0
            m["rejects"] = x["rejects"]["reason"].value_counts().to_dict() if len(x["rejects"]) else {}
            summary["systems"]["gemini"]["accounts"][name] = m
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    return summary


def evaluate(out, reg=REGISTRATION):
    """The registered final test, only on a run whose window is exactly [forward_start, evaluation_end]."""
    from sizing_risk_ablation_v1 import holm, week_boot_sharpe_diff
    out = Path(out)
    summ = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    start, end = (pd.Timestamp(x) for x in summ["window"])
    if start != pd.Timestamp(reg["forward_start_server"]) or end != pd.Timestamp(reg["evaluation_end_server"]):
        raise SystemExit(f"window {summ['window']} is not the registered observation period: interim reports are descriptive only")
    acc = reg["acceptance"]
    init, rng = reg["initial_balance"], np.random.default_rng(20261221)

    def series(system, name):
        t = pd.read_csv(out / system / f"{name}_trades.csv")
        t = t[t["status"] == "closed"]
        return account_metrics(t, start, end, init)

    rows = []
    for test in acc["tests"]:
        system, pair = test.split(" ", 1)
        cand, base = (x.strip() for x in pair.split(" - "))
        (mc, rc), (mb, rb) = series(system, cand), series(system, base)
        idx = rc.index.union(rb.index)
        rc, rb = rc.reindex(idx, fill_value=0.0), rb.reindex(idx, fill_value=0.0)
        rows.append({"test": test, "candidate": mc, "comparison": mb,
                     "enough_trades": min(mc.get("closed_trades", 0), mb.get("closed_trades", 0)) >= acc["min_closed_trades"],
                     **week_boot_sharpe_diff(rc, rb, rng)})
    adj = holm(np.array([r["p_two_sided"] for r in rows]))
    for r, p in zip(rows, adj):
        r["p_holm"] = round(float(p), 4)
        c, b = r["candidate"], r["comparison"]
        if not r["enough_trades"]:
            r["verdict"] = "insufficient_trades"
        elif p < 0.05 and r["diff"] > 0 and c["max_dd_pct"] >= 1.25 * b["max_dd_pct"] and c["net"] > 0:
            r["verdict"] = "candidate_preferred"
        elif p < 0.05 and r["diff"] < 0:
            r["verdict"] = "comparison_better"
        else:
            r["verdict"] = "no_change_recommended"
    res = {"registration": reg["version"], "window": summ["window"], "tests": rows}
    (out / "evaluation.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))
    return res


# ---------------------------------------------------------------- validation on already-inspected history

def validate(out, start="2026-04-01 00:00", end="2026-05-08 00:00"):
    """(1) barrier probabilities from an MT5 snapshot equal those from the CSV exports on the overlap; (2) the barrier
    'original' account equals sizing_risk_ablation_v1.sim on CSV arrays; (3) the gemini 'original' account trade
    set equals shadow_replay_v1.execute when no account-specific rule binds. History before 2026-05-08 only."""
    import shadow_replay_v1 as sr
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    snap = out / "snapshot"
    man = snapshot(snap, pd.Timestamp(start) - pd.Timedelta(days=60), end)
    df_s, feats, pr_s = barrier_frame(snap)
    from barrier_meta_overlay import load_final_model
    import drl_trading_v2
    df_c, feats_c = drl_trading_v2.load_and_prepare_data()
    df_c = df_c.dropna(subset=feats_c + ["ATR"]).reset_index(drop=True)
    w = lambda d: ((d["TIME_DT"] >= start) & (d["TIME_DT"] < end)).to_numpy()
    a_s, a_c = df_s[w(df_s)], df_c[w(df_c)]
    pr_c = load_final_model().predict_proba(a_c[feats_c]).astype("float32")
    j = a_s[["TIME_DT"]].reset_index(drop=True).assign(p_s=pr_s[w(df_s)][:, 1]).merge(
        a_c[["TIME_DT"]].reset_index(drop=True).assign(p_c=pr_c[:, 1]), on="TIME_DT", how="outer", indicator=True)
    both = j[j["_merge"] == "both"]
    feat_diff = a_s.set_index("TIME_DT")[feats].sub(a_c.set_index("TIME_DT")[feats_c]).abs()
    res = {"snapshot": man["end_server"], "window": [start, end],
           "barrier_bars_snapshot": int(w(df_s).sum()), "barrier_bars_csv": int(w(df_c).sum()),
           "barrier_bars_matched": int(len(both)),
           "barrier_prob_max_abs_diff": float((both["p_s"] - both["p_c"]).abs().max()),
           "barrier_prob_share_equal_1e6": float(((both["p_s"] - both["p_c"]).abs() < 1e-6).mean()),
           "barrier_features_max_abs_diff": {k: float(v) for k, v in feat_diff.max().sort_values(ascending=False).head(5).items()},
           "barrier_feature_diff_times": [str(t) for t in feat_diff.index[(feat_diff > 1e-6).any(axis=1)][:20]],
           "barrier_prob_diff_times": [str(t) for t in both.loc[(both["p_s"] - both["p_c"]).abs() >= 1e-6, "TIME_DT"]]}
    lot = fixed_lots(df_c, start)["barrier"]
    b_s = barrier_accounts(df_s, pr_s, pd.Timestamp(start), pd.Timestamp(end), lot=lot)
    b_c = barrier_accounts(df_c, load_final_model().predict_proba(df_c[feats_c]).astype("float32"), pd.Timestamp(start), pd.Timestamp(end), lot=lot)
    for name in ("original", "fixed_lot"):
        ts, tc = b_s["accounts"][name]["trades"], b_c["accounts"][name]["trades"]
        res[f"barrier_{name}_trades_snapshot_vs_csv"] = [int(len(ts)), int(len(tc))]
        res[f"barrier_{name}_same_entries"] = bool(len(ts) == len(tc) and (ts["entry_time"].to_numpy() == tc["entry_time"].to_numpy()).all())
    m1, scored = gemini_scores(snap, start, end)
    sig = sr.entry_signal(scored)
    ref = sr.execute(m1, scored, sig, entry_cost=0.085, exit_occupies_bar=True)
    tr, rj = gemini_account(m1, scored, sig, {"sizing": "USD", "rg": False, "daily_loss": False})
    res["gemini_trades_execute_vs_account"] = [int(len(ref)), int(len(tr))]
    res["gemini_same_entries"] = bool(len(ref) == len(tr) and (ref["bar_time"].to_numpy() == tr["bar_time"].to_numpy()).all())
    res["gemini_rejects"] = rj["reason"].value_counts().to_dict() if len(rj) else {}
    res["ok"] = bool(res["barrier_prob_share_equal_1e6"] > 0.99 and res["barrier_original_same_entries"]
                     and res["gemini_same_entries"])
    (out / "validate.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))
    return res


def selftest():
    br = REGISTRATION["broker"]
    assert normalize_lot(0.0123456, br) == 0.012 and normalize_lot(0.0071, br) == 0.01 and normalize_lot(0.006, br) is None
    # account metrics: trades closed on two days, previous-equity returns
    c = pd.DataFrame({"exit_time": pd.to_datetime(["2027-01-04 10:00", "2027-01-06 11:00"]), "pnl": [100.0, -50.0],
                      "bal_before": [10000.0, 10100.0]})
    m, r = account_metrics(c, "2027-01-04", "2027-01-08", 10000.0)
    assert m["closed_trades"] == 2 and m["net"] == 50.0 and abs(r.loc["2027-01-06"] - (-50 / 10100)) < 1e-12
    assert len(r) == 4 and m["max_dd_pct"] == round(-50 / 10100, 4)
    # gemini account on synthetic bars: occupancy, cooldown and daily lock reasons; open trade at data end not counted
    import gemini
    t = pd.date_range("2027-01-04 01:00", periods=600, freq="min", tz="UTC")
    px = 2000 + np.r_[np.zeros(100), -np.linspace(0, 30, 100), np.zeros(400)]
    m1 = pd.DataFrame({"TIME_DT": t, "OPEN": px, "HIGH": px + 0.2, "LOW": px - 0.2, "CLOSE": px, "SPREAD": 20.0})
    scored = pd.DataFrame({"bar_time": t[[10, 11, 120, 590]], "replay_buy_prob": 0.7, "rsi": 50.0, "atr": 2.0, "i": [10, 11, 120, 590]})
    sig = np.ones(4, bool)
    tr, rj = gemini_account(m1, scored, sig, {"sizing": "USD", "rg": False, "daily_loss": False})
    assert "occupied" in set(rj["reason"]) and tr["status"].iloc[-1] in ("open", "closed")
    tl, _ = gemini_account(m1, scored, sig, {"sizing": "LOT", "rg": False, "daily_loss": False}, lot_fixed=0.0234)
    assert (tl["lot"] == 0.023).all() and list(tl["bar_time"]) == list(tr["bar_time"])
    print("selftest OK")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot"); s.add_argument("--out", required=True); s.add_argument("--start", default=None); s.add_argument("--end", default=None)
    r = sub.add_parser("run"); r.add_argument("--snapshot", required=True); r.add_argument("--out", required=True)
    r.add_argument("--start", default=None); r.add_argument("--end", default=None)
    v = sub.add_parser("validate"); v.add_argument("--out", required=True)
    e = sub.add_parser("evaluate"); e.add_argument("--out", required=True)
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    if a.cmd == "snapshot":
        st = pd.Timestamp(a.start or REGISTRATION["forward_start_server"]) - pd.Timedelta(days=60)
        print(json.dumps(snapshot(a.out, st, a.end), indent=1))
    elif a.cmd == "run":
        print(json.dumps(run(a.snapshot, a.out, a.start, a.end), indent=1, default=str))
    elif a.cmd == "evaluate":
        evaluate(a.out)
    elif a.cmd == "validate":
        validate(a.out)
    else:
        selftest()


if __name__ == "__main__":
    main()
