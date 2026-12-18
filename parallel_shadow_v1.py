"""Parallel forward shadow (phase 7): one MT5 data snapshot, each model scored once per bar, several virtual accounts
with different sizing / risk rules on the same signals. SIMULATION ONLY: this module never calls order_send and never
changes gemini.py, its model or any live setting.

Rules, accounts, costs, observation period and acceptance tests: REGISTRATION below and
PARALLEL_SHADOW_REGISTRATION_V1.md. A forward run needs two files, and refuses to compute anything without them:
  PARALLEL_SHADOW_V1_FREEZE.json    sha256 of this module, the registration and every local module / model it loads
                                    (written by `freeze`; any later change makes `run` refuse: a change needs v2)
  PARALLEL_SHADOW_V1_APPROVAL.json  written by the USER: forward start (a Monday 00:00 server time, after the freeze)
                                    and the ruling on the S4 holdout protocol (GOLD_FUTURE_LOCKED_HOLDOUT_PROTOCOL_V4)

    python -B parallel_shadow_v1.py snapshot --out <dir>                 # read-only MT5 fetch of closed bars
    python -B parallel_shadow_v1.py run --snapshot <dir> --out <dir>     # interim, descriptive only
    python -B parallel_shadow_v1.py evaluate --src <run dir> --out <dir> # registered final test, full period only
    python -B parallel_shadow_v1.py check | freeze | validate --out <dir> | selftest

Times are MT5 server time (the CSV / chart clock). A trade not closed by the window end is reported as open and is not
counted in any metric.
"""
import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
# GOLD_S4_PROTOCOL_V5: the simulation loads a committed copy of gemini.py (git 3c064f9), not the live file, so a later
# deployment to the live service (e.g. the server-clock fix) neither changes the frozen rules nor breaks the freeze.
# Its RISK_PER_TRADE is unused; the simulated risk is REGISTRATION["gemini"]["risk_per_trade"].
FROZEN_GEMINI = ROOT / "parallel_shadow_v1_gemini.py"


def use_frozen_gemini():
    import importlib.util
    loaded = sys.modules.get("gemini")
    if loaded is not None:
        if Path(loaded.__file__).resolve() != FROZEN_GEMINI:
            raise SystemExit(f"gemini already imported from {loaded.__file__}; the shadow must use {FROZEN_GEMINI.name}")
        return
    spec = importlib.util.spec_from_file_location("gemini", FROZEN_GEMINI)
    module = importlib.util.module_from_spec(spec)
    sys.modules["gemini"] = module
    spec.loader.exec_module(module)


use_frozen_gemini()
FREEZE_FILE = ROOT / "PARALLEL_SHADOW_V1_FREEZE.json"
FINAL_RUN_FILE = ROOT / "PARALLEL_SHADOW_V1_FINAL_RUN.json"
EVALUATED_FILE = ROOT / "PARALLEL_SHADOW_V1_EVALUATED.json"
FAILURE_LOG = ROOT / "PARALLEL_SHADOW_V1_FAILURES.md"  # committed record of a failed final run, required for a retry
APPROVAL_FILE = ROOT / "PARALLEL_SHADOW_V1_APPROVAL.json"

REGISTRATION = {
    "version": "parallel_shadow_v1",
    "forward_start": "from PARALLEL_SHADOW_V1_APPROVAL.json: a Monday 00:00 server time, later than the freeze",
    "observation_weeks": 26,
    "initial_balance": 10000.0,
    "broker": {"min_lot": 0.01, "lot_step": 0.001, "max_lot": 50.0, "contract_oz": 100,
               "note": "GOLD# symbol_info on 2026-12-18: volume_min 0.01, volume_step 0.001, volume_max 50"},
    "barrier": {
        "model": "gold_barrier_final_xgb.json", "params": "barrier_final_train.FINAL_PARAMS (hash-frozen)",
        "cost": "entry-bar SPREAD x 1.204 + 5 points per round trip (T-028 K1)",
        "risk_per_trade": 0.028,
        "accounts": {
            "original": {"sizing": "PCT", "guards": ["DD", "LS", "LP", "RG", "DL"]},
            "no_rg": {"sizing": "PCT", "guards": ["DD", "LS", "LP", "DL"]},
            "fixed_lot": {"sizing": "LOT", "guards": []},
            "equal_risk": {"sizing": "USD", "guards": []},
            "pct_no_guards": {"sizing": "PCT", "guards": []},
        },
    },
    "gemini": {
        "model": "gemini.MODEL_FILE (gold_long_recent_candidate_xgb.json, hash-frozen)",
        "entry_rules": "shadow_replay_v1.entry_signal + execute gates: one position, 15-min loss cooldown, spread limit",
        "cost": "entry at ask (bar open + bar SPREAD) + 0.085 per round trip (T-010 convention)",
        "risk_per_trade": 0.005,
        "risk_note": "the value in gemini.py on disk at registration (user change 0.02 -> 0.005)",
        "daily_loss_rule": "as gemini.py runs on its host (UTC+8): window [host midnight, true UTC now] read as server "
                           "clock, threshold -5% of the current balance (see live_daily_window)",
        "accounts": {
            "original": {"sizing": "PCT", "rg": True, "daily_loss": True},
            "no_rg": {"sizing": "PCT", "rg": False, "daily_loss": True},
            "fixed_lot": {"sizing": "LOT", "rg": False, "daily_loss": False},
            "equal_risk": {"sizing": "USD", "rg": False, "daily_loss": False},
        },
    },
    "fixed_lot_rule": "INIT x risk / median stop cost over all closed M1 bars in the system's entry hours/weekdays, "
                      "45 calendar days before the forward start; computed by the first run, then locked "
                      "(parallel_shadow_runs/fixed_lots_v1.json) and checked by every later run",
    "acceptance": {
        "statistic": "annualised daily Sharpe difference (daily realised P&L / previous realised balance, every weekday "
                     "of the window), ISO-week paired block bootstrap 2000, seed 20261221",
        "tests": ["barrier no_rg - original", "barrier fixed_lot - equal_risk", "gemini no_rg - original",
                  "gemini fixed_lot - equal_risk"],
        "multiplicity": "Holm over all four tests, alpha 0.05 two-sided; an untestable test keeps p = 1 in the family",
        "min_closed_trades": 60,
        "preferred_if": "Holm p < 0.05, Sharpe gain > 0, realised-balance max drawdown no worse than 1.25 x the "
                        "comparison account, net P&L > 0",
        "interim": "descriptive reports only; the test runs once, on the full observation period",
    },
}

TF_NAMES = ["M1", "M2", "M3", "M4", "M5", "M6", "M10", "M12", "M15", "M20", "M30", "H1", "H2", "H3", "H4", "H6",
            "H8", "H12", "Daily", "Weekly", "Monthly"]
WARMUP_BARS = 600
HOST_UTC_OFFSET = pd.Timedelta(hours=8)  # gemini host (this PC): Asia/Taipei, no DST
SERVER_TZ = "Europe/Athens"              # XM server clock: UTC+2 winter, UTC+3 summer (EU rules)
GEMINI_TRADE_COLS = ["bar_time", "buy_prob", "entry_price", "sl_distance", "tp_distance", "spread_points", "lot",
                     "raw_lot", "rg_mult", "stop_cost", "bal_before", "exit_time", "exit_reason", "exit_price", "r",
                     "pnl", "bal_after", "status"]
BARRIER_TRADE_COLS = ["entry_i", "scale", "stop_cost", "m_dd", "m_ls", "m_rg", "bal_before", "episode_start", "exit_i",
                      "reason", "unit", "pnl", "bal_after", "entry_time", "exit_time", "status"]


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bar_len(name):
    return {"Daily": pd.Timedelta(days=1), "Weekly": pd.Timedelta(days=7), "Monthly": pd.DateOffset(months=1)}.get(
        name) or pd.Timedelta(minutes=int(name[1:]) * (60 if name[0] == "H" else 1))


def server_offset(t):
    return pd.Timestamp(t).tz_localize(SERVER_TZ, ambiguous=True, nonexistent="shift_forward").utcoffset()


# ---------------------------------------------------------------- freeze and approval gates

def pipeline_modules():
    """Import everything a run uses, then list the local source files and models that are loaded."""
    import barrier_final_train, barrier_meta_overlay, drl_trading_v2, gemini, shadow_replay_v1, sizing_risk_ablation_v1  # noqa: F401
    files = {Path(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
    files = {f.resolve() for f in files if f.is_absolute() and f.is_file()}  # torch registers virtual names
    names = sorted(str(f.relative_to(ROOT)) for f in files if f.parent == ROOT and f.suffix == ".py")
    if any(k in FROZEN_GEMINI.read_text(encoding="utf-8") for k in ("order_send", "order_check")):
        raise SystemExit(f"{FROZEN_GEMINI.name} must not contain order calls (GOLD_S4_PROTOCOL_V5 §8)")
    return names + ["PARALLEL_SHADOW_REGISTRATION_V1.md", "GOLD_S4_PROTOCOL_V5.md", "gold_barrier_final_xgb.json",
                    gemini.MODEL_FILE]


def freeze():
    names = pipeline_modules()
    data = {"version": REGISTRATION["version"], "frozen_utc": datetime.now(timezone.utc).isoformat(),
            "files": {n: sha256_file(ROOT / n) for n in names}}
    FREEZE_FILE.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return data


def check_gates():
    """Refuse to compute unless the frozen files are unchanged and the user's approval names a valid start."""
    if not FREEZE_FILE.exists():
        raise SystemExit("no PARALLEL_SHADOW_V1_FREEZE.json: the registration is not frozen yet")
    fz = json.loads(FREEZE_FILE.read_text(encoding="utf-8"))
    now = {n: sha256_file(ROOT / n) for n in pipeline_modules()}
    bad = sorted(n for n in set(now) | set(fz["files"]) if now.get(n) != fz["files"].get(n))
    if bad:
        raise SystemExit(f"frozen files changed or added: {bad}; a change needs a new version (v2)")
    if not APPROVAL_FILE.exists():
        raise SystemExit("no PARALLEL_SHADOW_V1_APPROVAL.json: the user has not approved the forward start "
                         "(including the S4 holdout protocol ruling)")
    ap = json.loads(APPROVAL_FILE.read_text(encoding="utf-8"))
    start = pd.Timestamp(ap["forward_start_server"])
    if not str(ap.get("s4_protocol_ruling", "")).strip() or not str(ap.get("approved_by", "")).strip():
        raise SystemExit("approval needs approved_by and s4_protocol_ruling")
    if ap.get("s4_execution_permitted") is not True or ap.get("covers_calibration_and_interim_runs") is not True:
        raise SystemExit("approval must state s4_execution_permitted: true and covers_calibration_and_interim_runs: true")
    try:
        approved = pd.Timestamp(ap.get("approved_utc"))
    except (TypeError, ValueError):
        approved = pd.NaT
    if pd.isna(approved) or approved.tzinfo is None:
        raise SystemExit("approval needs approved_utc as an ISO time with a UTC offset")
    expected = first_monday_after(max(pd.Timestamp(fz["frozen_utc"]), approved))
    if start != expected:
        raise SystemExit(f"forward start {start} must be {expected}: the first Monday 00:00 server time after "
                         "both the freeze and the approval (GOLD_S4_PROTOCOL_V5 §3)")
    return start, start + pd.Timedelta(weeks=REGISTRATION["observation_weeks"]), fz, ap


def to_server(t):
    """Aware time -> naive broker server clock (Europe/Athens, DST-aware)."""
    return pd.Timestamp(t).tz_convert(SERVER_TZ).tz_localize(None)


def first_monday_after(t):
    """The first Monday 00:00 server time strictly after aware time t: the only admissible forward start."""
    day = to_server(t).normalize()
    return day + pd.Timedelta(days=7 - day.dayofweek)


# Earliest admissible forward start (server time), fixed before the freeze. Anything reaching past it is protected
# until the approved window has ended by the real clock; with no valid approval it stays protected.
PROTECTION_FLOOR = pd.Timestamp("2026-12-21 00:00")


def protected_until():
    """Server time at which the approved forward window ends; None when there is no valid approval."""
    try:
        start = pd.Timestamp(json.loads(APPROVAL_FILE.read_text(encoding="utf-8"))["forward_start_server"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if pd.isna(start) or start.tzinfo is not None or start < PROTECTION_FLOOR:
        return None
    return start + pd.Timedelta(weeks=REGISTRATION["observation_weeks"])


def server_naive(t):
    """Bar times in this module are server-clock wall times (some tagged UTC); compare them as naive values."""
    t = pd.Timestamp(t)
    return t.tz_localize(None) if t.tzinfo is not None else t


def guard_outcomes(start, end):
    """GOLD_S4_PROTOCOL_V5 §4 on every computing path: no strategy result for data past PROTECTION_FLOOR before the
    approved window has ended by the real clock. Missing, invalid or NaT values keep the protection closed."""
    s_, e_ = server_naive(start), server_naive(end)
    if pd.isna(s_) or pd.isna(e_):
        raise SystemExit("protocol v5: undefined computation window")
    if e_ <= PROTECTION_FLOOR:
        return  # development history
    until = protected_until()
    if until is None or to_server(pd.Timestamp.now(tz="UTC")) < until:
        raise SystemExit(f"protocol v5: [{s_}, {e_}) reaches past {PROTECTION_FLOOR} (server) and the protected forward "
                         f"window has not ended ({until}); no outcome may be computed")


# ---------------------------------------------------------------- snapshot (single data source)

def snapshot(out, start, end=None):
    """Read-only MT5 fetch of every timeframe, written in the CSV export layout the barrier pipeline reads.
    Upper bound = open time of the newest M1 bar, which is still forming and is excluded. A higher-timeframe bar that
    is still forming is KEPT with empty prices: the barrier pipeline shifts each trend by one bar and merges on bar
    open time, so that row only carries the previous bar's completed trend (gemini drops it by close time)."""
    import MetaTrader5 as mt5
    if not mt5.initialize():
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        last = mt5.copy_rates_from_pos("GOLD#", mt5.TIMEFRAME_M1, 0, 1)
        if last is None or len(last) == 0:
            raise SystemExit(f"M1 query failed: {mt5.last_error()}")
        upper = pd.to_datetime(int(last[0]["time"]), unit="s")
        end = min(pd.Timestamp(end), upper) if end else upper
        out = Path(out); out.mkdir(parents=True, exist_ok=False)
        info = mt5.symbol_info("GOLD#")
        ti = mt5.terminal_info()
        man = {"retrieved_utc": datetime.now(timezone.utc).isoformat(), "terminal": ti.path,
               "terminal_info": {"name": ti.name, "company": ti.company, "build": ti.build},
               "server": mt5.account_info().server if mt5.account_info() else None, "end_server": str(end),
               "start_server": str(start), "symbol": {"volume_min": info.volume_min, "volume_step": info.volume_step,
                                                      "volume_max": info.volume_max, "contract": info.trade_contract_size,
                                                      "point": info.point}, "files": {}}
        for name in TF_NAMES:
            tf = {"Daily": mt5.TIMEFRAME_D1, "Weekly": mt5.TIMEFRAME_W1, "Monthly": mt5.TIMEFRAME_MN1}.get(
                name, getattr(mt5, f"TIMEFRAME_{name}", None))
            approx = pd.Timedelta(days=31) if name == "Monthly" else bar_len(name)
            count = int((end - pd.Timestamp(start)) / approx) + WARMUP_BARS
            # MT5 bar times are the server clock stored as epoch; a naive datetime would be read in the PC's zone
            rates = mt5.copy_rates_from("GOLD#", tf, end.tz_localize("UTC").to_pydatetime(), count)  # bars opened <= end
            if rates is None or len(rates) == 0:
                raise SystemExit(f"{name}: copy_rates_from failed {mt5.last_error()}")
            df = pd.DataFrame(rates)
            t = pd.to_datetime(df["time"], unit="s")
            keep = (t < end).to_numpy()
            df, t = df[keep].reset_index(drop=True), t[keep].reset_index(drop=True)
            forming = ((t + bar_len(name)) > end).to_numpy()
            if name == "M1" and forming.any():
                raise SystemExit("internal: forming M1 bar kept")
            f = pd.DataFrame({"<DATE>": t.dt.strftime("%Y.%m.%d"), "<TIME>": t.dt.strftime("%H:%M:%S"),
                              "<OPEN>": df["open"], "<HIGH>": df["high"], "<LOW>": df["low"], "<CLOSE>": df["close"],
                              "<TICKVOL>": df["tick_volume"].astype(float), "<VOL>": df["real_volume"].astype(float),
                              "<SPREAD>": df["spread"].astype(float)})
            f.loc[forming, ["<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>", "<TICKVOL>", "<VOL>", "<SPREAD>"]] = np.nan
            path = out / f"GOLD#_{name}_snapshot.csv"
            f.to_csv(path, sep="\t", index=False)
            man["files"][path.name] = {"rows": int(len(f)), "forming_rows_blanked": int(forming.sum()),
                                       "first": str(t.iloc[0]), "last": str(t.iloc[-1]), "sha256": sha256_file(path)}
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
    """drl_trading_v2.load_and_prepare_data pointed at `data_dir`, then the final model's probabilities."""
    import drl_trading_v2
    from barrier_meta_overlay import load_final_model
    old = drl_trading_v2.DATA_DIR
    drl_trading_v2.DATA_DIR = str(data_dir)
    try:
        df, features = drl_trading_v2.load_and_prepare_data()
    finally:
        drl_trading_v2.DATA_DIR = old
    df = df.dropna(subset=features + ["ATR"]).reset_index(drop=True)
    if len(df):
        guard_outcomes(df["TIME_DT"].iloc[0], df["TIME_DT"].iloc[-1] + pd.Timedelta(minutes=1))
    return df, features, load_final_model().predict_proba(df[features]).astype("float32")


def barrier_accounts(df, probs, start, end, lot, reg=REGISTRATION):
    guard_outcomes(start, end)
    from barrier_final_train import FINAL_PARAMS
    from sizing_risk_ablation_v1 import arrays, sim
    P = dict(FINAL_PARAMS, extra_cost_points=5.0)
    m = ((df["TIME_DT"] >= start) & (df["TIME_DT"] < end)).to_numpy()
    d, pr = df[m].reset_index(drop=True), probs[m]
    a = arrays(d, pr, P)
    init, br = reg["initial_balance"], reg["broker"]
    cand = pd.DataFrame({"time": d["TIME_DT"], "p_buy": a["p1"], "p_sell": a["p2"], "spread_pts": d["SPREAD"],
                         "atr": a["atr"], "rsi": a["rsi"], "hour": a["hour"], "weekday": a["wd"],
                         "sl_distance": np.maximum(a["atr"] * P["sl_atr"], P["min_sl_price"]),
                         "tp_distance": np.maximum(a["atr"] * P["tp_atr"], P["min_tp_price"]),
                         "signal_bar": a["base"], "episode_start": a["base"] & ~a["base_prev"],
                         "prob_pass": (a["p1"] >= P["threshold"]) & (a["p1"] >= a["p2"])})
    out = {"bars": int(len(d)), "candidates": cand[cand["prob_pass"]].reset_index(drop=True), "accounts": {}}
    times = d["TIME_DT"].to_numpy()
    for name, acc in reg["barrier"]["accounts"].items():
        res = sim(a, P, acc["sizing"], set(acc["guards"]), unit_lot=lot, init=init, stop_out=0.0,
                  lot_round=True, lot_step=br["lot_step"], min_lot=br["min_lot"])
        tr = pd.DataFrame(res["trades"], columns=BARRIER_TRADE_COLS[:13])
        tr["entry_time"] = times[tr["entry_i"].astype(int)] if len(tr) else pd.Series(dtype="datetime64[ns]")
        tr["exit_time"] = times[tr["exit_i"].astype(int)] if len(tr) else pd.Series(dtype="datetime64[ns]")
        tr["status"] = np.where(tr["reason"] == "data_end", "open", "closed") if len(tr) else pd.Series(dtype=str)
        ep = pd.DataFrame(res["episodes"], columns=["i", "status"])
        ep["time"] = times[ep["i"].astype(int)] if len(ep) else pd.Series(dtype="datetime64[ns]")
        out["accounts"][name] = {"trades": tr, "episodes": ep}
    return out


# ---------------------------------------------------------------- gemini

def gemini_frames(snap):
    """Snapshot -> shadow_replay_v1 frame layout (upper-case columns, TIME_DT labelled UTC on the server clock)."""
    import shadow_replay_v1 as sr
    frames = {}
    for name in sr.TIMEFRAMES:
        f = read_tf(snap, name).rename(columns={"TICKVOL": "TICK_VOLUME", "VOL": "REAL_VOLUME"})
        f["TIME_DT"] = f["TIME_DT"].dt.tz_localize("UTC")
        frames[name] = f[["TIME_DT", "OPEN", "HIGH", "LOW", "CLOSE", "TICK_VOLUME", "SPREAD", "REAL_VOLUME"]]
    return frames


def gemini_scores(snap, start, end):
    """Score every bar gemini would score in [start, end), once, with the frozen live model."""
    guard_outcomes(start, end)
    import xgboost as xgb
    import gemini
    import shadow_replay_v1 as sr
    frames = gemini_frames(snap)
    model = xgb.XGBClassifier()
    model.load_model(str(ROOT / gemini.MODEL_FILE))
    saved = gemini.get_mt5_data
    try:
        scored = sr.score_bars(frames, model, pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC"))
    finally:
        gemini.get_mt5_data = saved
    return frames["M1"], scored


def normalize_lot(raw, br):
    """gemini.normalize_lot with the broker values frozen in the registration (same floor and rounding)."""
    import gemini
    if raw < br["min_lot"]:
        return br["min_lot"] if raw * gemini.MIN_LOT_MAX_RISK_MULT >= br["min_lot"] else None
    step = br["lot_step"]
    lot = math.floor(min(raw, br["max_lot"]) / step) * step
    return round(lot, max(0, int(round(-math.log10(step)))) if step < 1 else 0)


def live_daily_window(dt):
    """Realised-P&L window of gemini.get_daily_realized_pnl as it runs on its UTC+8 host, in server-clock terms.
    It passes naive host-local datetimes; MT5 converts them from the host zone (UTC+8) to UTC epochs and compares
    those with deal times, which are server-clock readings stored as epochs
    (the same effect made T-037's first snapshot lose 8 hours). So the window starts at host midnight - 8 h on the
    server clock and ends at the true UTC time read as server clock, which is 2-3 h behind the server clock."""
    utc = dt - server_offset(dt)
    return (utc + HOST_UTC_OFFSET).normalize() - HOST_UTC_OFFSET, utc


def gemini_account(m1, scored, signal, acc, reg=REGISTRATION, exits=None, entry_cost=0.085, lot_fixed=None, end=None):
    """shadow_replay_v1.execute per account, plus balance, sizing, rolling-PF guard (30 / 18 / 1.15 / x0.5 on $ P&L of
    closed trades), the live daily-loss guard and the broker lot rules. A trade changes the balance only when it
    closes. Every skipped signal bar gets a reason. Bars at or after `end` are never used."""
    import gemini
    import shadow_replay_v1 as sr
    if len(scored):
        # exits read later M1 bars (up to the hold limit): guard the whole price range the account can use (r3)
        last = scored["bar_time"].iloc[-1] + pd.Timedelta(minutes=1)
        if m1 is not None and len(m1):
            last = max(server_naive(last), server_naive(m1["TIME_DT"].iloc[-1]) + pd.Timedelta(minutes=1))
            if end is not None:
                last = min(last, server_naive(end))
        guard_outcomes(scored["bar_time"].iloc[0], last)
    if end is not None:
        m1 = m1[m1["TIME_DT"] < pd.Timestamp(end, tz="UTC")]
    br, init, risk = reg["broker"], reg["initial_balance"], reg["gemini"]["risk_per_trade"]
    exits = {} if exits is None else exits
    bal, trades, rejects, closed, pnls = init, [], [], [], []
    pending, last_loss_exit = None, None
    for row in scored[signal].itertuples(index=False):
        dt = row.bar_time + pd.Timedelta(minutes=1)
        if pending is not None and pending["status"] == "closed" and (
                dt > pending["exit_time"] or (dt == pending["exit_time"] and pending["exit_reason"] == "timeout")):
            bal += pending["pnl"]
            pending["bal_after"] = bal
            closed.append((pending["exit_time"], pending["pnl"]))
            pnls.append(pending["pnl"])
            last_loss_exit = pending["exit_time"] if pending["r"] < 0 else None
            pending = None
        why, sp, raw, lot, mult, stop_cost = None, np.nan, np.nan, np.nan, 1.0, np.nan
        sl = max(row.atr * gemini.SL_ATR_MULT, gemini.MIN_SL_PRICE)
        tp = max(row.atr * gemini.TP_ATR_MULT, gemini.MIN_TP_PRICE)
        if pending is not None:
            why = "occupied"
        elif last_loss_exit is not None and dt - last_loss_exit < pd.Timedelta(minutes=gemini.LOSS_COOLDOWN_MINUTES):
            why = "loss_cooldown"
        elif row.i + 1 >= len(m1):
            why = "no_next_bar"
        if why is None:
            sp = float(m1["SPREAD"].iloc[row.i + 1])
            if sp + entry_cost / gemini.PRICE_PER_POINT > gemini.get_spread_limit_points(tp):
                why = "spread_limit"
        if why is None and acc["daily_loss"]:
            w0, w1 = live_daily_window(dt.tz_localize(None))
            realised = sum(p for t, p in closed if w0 <= t.tz_localize(None) < w1)
            if realised <= -bal * gemini.MAX_DAILY_LOSS_PCT:
                why = "daily_loss_lock"
        if why is None:
            stop_cost = sl * 100.0 + sp * gemini.PRICE_PER_POINT * 100.0
            if acc["rg"] and len(pnls) >= gemini.ROLLING_GUARD_MIN_TRADES:
                r = np.asarray(pnls[-gemini.ROLLING_GUARD_WINDOW:])
                gl = -r[r < 0].sum()
                if (r[r > 0].sum() / gl if gl > 0 else np.inf) < gemini.ROLLING_GUARD_MIN_PROFIT_FACTOR:
                    mult = gemini.ROLLING_GUARD_RISK_MULT
            raw = {"PCT": bal * risk * mult / stop_cost, "USD": init * risk * mult / stop_cost,
                   "LOT": (lot_fixed or 0.0) * mult}[acc["sizing"]]
            lot = normalize_lot(raw, br)
            if lot is None:
                why = "lot_below_minimum"
        if why is not None:
            rejects.append({"bar_time": row.bar_time, "reason": why, "buy_prob": row.replay_buy_prob})
            continue
        entry = m1["OPEN"].iloc[row.i + 1] + sp * gemini.PRICE_PER_POINT + entry_cost
        if row.i not in exits:
            exits[row.i] = sr.simulate_exit(m1.iloc[row.i + 1:row.i + 401], entry, sl, tp)
        x = exits[row.i]
        is_open = x["exit_reason"] == "data_end" or not np.isfinite(x["exit_price"])
        pending = {"bar_time": row.bar_time, "buy_prob": row.replay_buy_prob, "entry_price": entry, "sl_distance": sl,
                   "tp_distance": tp, "spread_points": sp, "lot": lot, "raw_lot": raw, "rg_mult": mult,
                   "stop_cost": stop_cost, "bal_before": bal, **x,
                   "pnl": np.nan if is_open else (x["exit_price"] - entry) * 100.0 * lot, "bal_after": np.nan,
                   "status": "open" if is_open else "closed"}
        trades.append(pending)
    if pending is not None and pending["status"] == "closed":  # last trade closed inside the window, no later signal
        pending["bal_after"] = bal + pending["pnl"]
    return pd.DataFrame(trades, columns=GEMINI_TRADE_COLS), pd.DataFrame(rejects, columns=["bar_time", "reason", "buy_prob"])


def gemini_accounts(m1, scored, lot_fixed, end, reg=REGISTRATION):
    import shadow_replay_v1 as sr
    signal = sr.entry_signal(scored) if len(scored) else np.zeros(0, bool)
    exits, out = {}, {}
    for name, acc in reg["gemini"]["accounts"].items():
        tr, rj = gemini_account(m1, scored, signal, acc, reg, exits, lot_fixed=lot_fixed, end=end)
        out[name] = {"trades": tr, "rejects": rj}
    return out, scored.assign(entry_signal=signal)


# ---------------------------------------------------------------- fixed lots, metrics

def fixed_lots(df, forward_start, reg=REGISTRATION):
    """Registered fixed-lot rule for both systems from the barrier feature frame (M1 ATR = 14-bar mean true range in
    both systems, and SPREAD), over the 45 days before the forward start, in each system's entry hours."""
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
    return {"barrier": init * reg["barrier"]["risk_per_trade"] / b_cost, "barrier_median_stop_cost": b_cost,
            "gemini": init * reg["gemini"]["risk_per_trade"] / g_cost, "gemini_median_stop_cost": g_cost,
            "window": [str(t0 - pd.Timedelta(days=45)), str(t0)], "bars": int(len(w))}


def window_days(start, end):
    """Every weekday in [start, end): fixed by the window, never by the trades."""
    return pd.bdate_range(pd.Timestamp(start).normalize(), (pd.Timestamp(end) - pd.Timedelta(microseconds=1)).normalize())


def account_metrics(closed, start, end, init):
    """closed: closed trades (exit_time, pnl). Daily return = realised P&L / previous day's realised balance."""
    from sizing_risk_ablation_v1 import longest_dd_days, sharpe, sortino
    days = window_days(start, end)
    if len(closed) == 0:
        return {"closed_trades": 0}, pd.Series(0.0, index=days)
    c = closed.assign(exit_time=pd.to_datetime(closed["exit_time"], utc=False)).sort_values("exit_time")
    ex = c["exit_time"].dt.tz_localize(None) if c["exit_time"].dt.tz is not None else c["exit_time"]
    pnl_d = c.groupby(ex.dt.normalize().to_numpy())["pnl"].sum()
    pnl_d = pnl_d.groupby(pnl_d.index.map(lambda d: d if d.dayofweek < 5 else d - pd.Timedelta(days=d.dayofweek - 4))).sum()
    pnl_d = pnl_d.reindex(days, fill_value=0.0)  # weekend exits are booked on the Friday before
    r = pnl_d / (init + pnl_d.cumsum()).shift(1).fillna(init)
    eq = np.r_[init, init + c["pnl"].cumsum().to_numpy()]
    peak = np.maximum.accumulate(eq)
    when = np.r_[np.datetime64(pd.Timestamp(start)), ex.to_numpy()]
    g = c["pnl"]
    return {"closed_trades": int(len(c)), "net": round(float(g.sum()), 2),
            "pf": round(float(g[g > 0].sum() / -g[g < 0].sum()), 4) if (g < 0).any() else None,
            "win_rate": round(float((g > 0).mean()), 4),
            "max_realised_dd_pct": round(float(((eq - peak) / peak).min()), 4),
            "longest_dd_days": round(longest_dd_days(eq, when, np.datetime64(pd.Timestamp(end))), 1),
            "sharpe_daily_ann": round(sharpe(r), 3), "sortino_daily_ann": round(sortino(r), 3)}, r


# ---------------------------------------------------------------- run, evaluate

def run(snap, out, start=None, end=None, reg=REGISTRATION, gated=True, lots_lock=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    man = json.loads((Path(snap) / "snapshot_manifest.json").read_text(encoding="utf-8"))
    summary = {"registration": reg["version"], "snapshot": str(snap), "snapshot_end": man["end_server"],
               "snapshot_sha256": {k: v["sha256"] for k, v in man["files"].items()},
               "run_utc": datetime.now(timezone.utc).isoformat(), "systems": {},
               "note": "simulation only; trades not closed by the window end are open and excluded"}
    if gated:
        start, eval_end, fz, ap = check_gates()
        summary.update(freeze=fz["frozen_utc"], approval=ap)
        lots_lock = lots_lock or ROOT / "parallel_shadow_runs" / "fixed_lots_v1.json"
        lots_lock.parent.mkdir(exist_ok=True)
    else:
        start, eval_end = pd.Timestamp(start), pd.Timestamp(end)
    end = min(pd.Timestamp(end) if end else eval_end, pd.Timestamp(man["end_server"]), eval_end)
    if end <= start:
        raise SystemExit(f"snapshot ends {man['end_server']}: nothing to simulate after {start} yet")
    summary["window"] = [str(start), str(end)]
    summary["complete_period"] = bool(end == eval_end)
    guard_outcomes(start, end)
    if gated:
        # GOLD_S4_PROTOCOL_V5 §4-5: one run, after the window has ended by the real clock, on a complete snapshot.
        if not summary["complete_period"] or to_server(pd.Timestamp.now(tz="UTC")) < eval_end:
            raise SystemExit(f"protocol v5: no outcome before the observation window ends ({eval_end} server); "
                             "only `snapshot` (data, no strategy) may run meanwhile")
        start_final_run(out, summary["run_utc"])
    init = reg["initial_balance"]
    df, features, probs = barrier_frame(snap)
    lots = fixed_lots(df, start, reg)
    if lots_lock is not None:
        lots_lock = Path(lots_lock)
        if lots_lock.exists():
            locked = json.loads(lots_lock.read_text(encoding="utf-8"))
            if any(abs(locked[k] - lots[k]) > 1e-9 for k in ("barrier", "gemini")):
                raise SystemExit(f"fixed lots differ from the locked first calculation {locked}: data revised; stop")
        else:
            lots_lock.write_text(json.dumps(lots, indent=1), encoding="utf-8")
    summary["fixed_lots"] = lots
    b = barrier_accounts(df, probs, start, end, lots["barrier"], reg)
    d = out / "barrier"; d.mkdir(exist_ok=True)
    b["candidates"].to_csv(d / "candidates.csv", index=False)
    summary["systems"]["barrier"] = {"bars": b["bars"], "prob_pass_bars": int(len(b["candidates"])), "accounts": {}}
    for name, x in b["accounts"].items():
        x["trades"].to_csv(d / f"{name}_trades.csv", index=False)
        x["episodes"].to_csv(d / f"{name}_episodes.csv", index=False)
        tr = x["trades"]
        m, _ = account_metrics(tr[tr["status"] == "closed"], start, end, init)
        m.update(open_trades=int((tr["status"] == "open").sum()),
                 episode_status=x["episodes"]["status"].value_counts().to_dict())
        summary["systems"]["barrier"]["accounts"][name] = m
    m1, scored = gemini_scores(snap, start, end)
    g, cand = gemini_accounts(m1, scored, lots["gemini"], end, reg)
    d = out / "gemini"; d.mkdir(exist_ok=True)
    cand.to_csv(d / "candidates.csv", index=False)
    summary["systems"]["gemini"] = {"scored_bars": int(len(scored)), "entry_signals": int(cand["entry_signal"].sum()),
                                    "accounts": {}}
    for name, x in g.items():
        x["trades"].to_csv(d / f"{name}_trades.csv", index=False)
        x["rejects"].to_csv(d / f"{name}_rejects.csv", index=False)
        tr = x["trades"]
        m, _ = account_metrics(tr[tr["status"] == "closed"], start, end, init)
        m.update(open_trades=int((tr["status"] == "open").sum()), rejects=x["rejects"]["reason"].value_counts().to_dict())
        summary["systems"]["gemini"]["accounts"][name] = m
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps({s: v["accounts"] for s, v in summary["systems"].items()}, indent=1,
                                                 default=str), encoding="utf-8")
    (out / "report.md").write_text(f"# parallel_shadow_v1 interim report (descriptive only)\n\nWindow {summary['window']}, "
                                   f"complete period: {summary['complete_period']}.\n\n" + "\n".join(
        f"- {s} {a}: closed {m.get('closed_trades')}, net {m.get('net')}, PF {m.get('pf')}, realised max DD "
        f"{m.get('max_realised_dd_pct')}, open {m.get('open_trades')}" for s, v in summary["systems"].items()
        for a, m in v["accounts"].items()) + "\n\nSimulation only. No test is run before the full period.\n", encoding="utf-8")
    fill_manifest(out, "interim", summary=summary)
    if gated:  # bind the evaluated artefacts to this completed run
        final = json.loads(FINAL_RUN_FILE.read_text(encoding="utf-8"))
        final.update(status="completed", completed_utc=datetime.now(timezone.utc).isoformat(),
                     files={k: sha256_file(out / k) for k in output_files(out)})
        FINAL_RUN_FILE.write_text(json.dumps(final, indent=1), encoding="utf-8")
    return summary


def output_files(out):
    """The final-run artefacts evaluate reads: summary.json and every per-system CSV."""
    out = Path(out)
    return sorted(str(f.relative_to(out)).replace("\\", "/") for f in [out / "summary.json", *out.glob("*/*.csv")]
                  if f.is_file())


def start_final_run(out, run_utc):
    """Create the single final-run record. A retry is allowed only when the previous attempt never completed and
    FAILURE_LOG, committed and unmodified in git, names that attempt's output directory (protocol v5 §5)."""
    import subprocess
    record = {"run_out": str(Path(out).resolve()), "started_utc": run_utc, "status": "started", "attempts": []}
    if FINAL_RUN_FILE.exists():
        prev = json.loads(FINAL_RUN_FILE.read_text(encoding="utf-8"))
        if prev.get("status") == "completed":
            raise SystemExit(f"{FINAL_RUN_FILE.name}: the single final run already completed")
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", FAILURE_LOG.name], cwd=ROOT,
                                 capture_output=True).returncode == 0
        clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", FAILURE_LOG.name], cwd=ROOT).returncode == 0
        if not (tracked and clean and prev.get("run_out", "\0") in FAILURE_LOG.read_text(encoding="utf-8")):
            raise SystemExit(f"a retry needs {FAILURE_LOG.name} committed and naming the failed attempt {prev.get('run_out')}")
        record["attempts"] = prev.get("attempts", []) + [{k: prev.get(k) for k in ("run_out", "started_utc")}]
        FINAL_RUN_FILE.write_text(json.dumps(record, indent=1), encoding="utf-8")
        return
    with FINAL_RUN_FILE.open("x", encoding="utf-8") as handle:
        json.dump(record, handle, indent=1)


def evaluate(src, out, reg=REGISTRATION, gated=True):
    """The registered final test, once, on a run that covers the whole observation period."""
    from sizing_risk_ablation_v1 import holm, week_boot_sharpe_diff
    src, out = Path(src), Path(out)
    summ = json.loads((src / "summary.json").read_text(encoding="utf-8"))
    start, end = (pd.Timestamp(x) for x in summ["window"])
    guard_outcomes(start, end)  # every path, gated or not
    if gated or server_naive(end) > PROTECTION_FLOOR:  # protected data: only the completed final run, once (r3)
        g_start, g_end, _, _ = check_gates()
        if not summ.get("complete_period") or (start, end) != (g_start, g_end):
            raise SystemExit(f"window {summ['window']} is not the full registered period: interim reports are descriptive")
        if to_server(pd.Timestamp.now(tz="UTC")) < g_end:
            raise SystemExit("protocol v5: the observation window has not ended")
        final = json.loads(FINAL_RUN_FILE.read_text(encoding="utf-8")) if FINAL_RUN_FILE.exists() else {}
        if final.get("status") != "completed" or Path(final.get("run_out", "")) != src.resolve():
            raise SystemExit(f"{src} is not the completed final run recorded in {FINAL_RUN_FILE.name}")
        changed = [k for k, v in final["files"].items() if not (src / k).exists() or sha256_file(src / k) != v]
        if changed or sorted(final["files"]) != sorted(output_files(src)):
            raise SystemExit(f"final-run outputs changed, missing or added since completion: {changed[:3]}")
        try:
            with EVALUATED_FILE.open("x", encoding="utf-8") as handle:  # the registered test runs once
                json.dump({"source_run": str(src.resolve()), "evaluate_out": str(out.resolve()),
                           "started_utc": datetime.now(timezone.utc).isoformat()}, handle)
        except FileExistsError:
            raise SystemExit(f"{EVALUATED_FILE.name} exists: the registered final test was already run")
        snap = Path(summ["snapshot"])
        bad = [k for k, v in summ["snapshot_sha256"].items() if not (snap / k).exists() or sha256_file(snap / k) != v]
        if bad:
            raise SystemExit(f"snapshot files missing or changed since the final run: {bad[:3]}")
    acc = reg["acceptance"]
    init, rng = reg["initial_balance"], np.random.default_rng(20261221)
    rows = []
    for test in acc["tests"]:
        system, pair = test.split(" ", 1)
        cand, base = (x.strip() for x in pair.split(" - "))
        ser = {}
        for k in (cand, base):
            t = pd.read_csv(src / system / f"{k}_trades.csv")
            ser[k] = account_metrics(t[t["status"] == "closed"], start, end, init)
        (mc, rc), (mb, rb) = ser[cand], ser[base]
        row = {"test": test, "candidate": mc, "comparison": mb,
               "enough_trades": min(mc["closed_trades"], mb["closed_trades"]) >= acc["min_closed_trades"]}
        bt = week_boot_sharpe_diff(rc, rb, rng) if row["enough_trades"] else None
        row["testable"] = bool(bt and np.isfinite(bt["diff"]) and all(np.isfinite(bt["ci95"])))
        row.update(bt or {})
        row["p_for_holm"] = bt["p_two_sided"] if row["testable"] else 1.0
        rows.append(row)
    for r, p in zip(rows, holm(np.array([r["p_for_holm"] for r in rows]))):
        r["p_holm"] = round(float(p), 4)
        c, b = r["candidate"], r["comparison"]
        if not r["enough_trades"]:
            r["verdict"] = "insufficient_trades"
        elif not r["testable"]:
            r["verdict"] = "untestable"
        elif p < 0.05 and r["diff"] > 0 and c["max_realised_dd_pct"] >= 1.25 * b["max_realised_dd_pct"] and c["net"] > 0:
            r["verdict"] = "candidate_preferred"
        elif p < 0.05 and r["diff"] < 0:
            r["verdict"] = "comparison_better"
        else:
            r["verdict"] = "no_change_recommended"
    res = {"registration": reg["version"], "source_run": str(src), "window": summ["window"],
           "snapshot_sha256": summ.get("snapshot_sha256"), "tests": rows}
    out.mkdir(parents=True, exist_ok=True)
    import shutil  # archive the evaluated evidence inside the run directory (the raw snapshot stays outside git)
    for f in [src / "summary.json", src / "snapshot" / "snapshot_manifest.json", *sorted(src.glob("*/*.csv"))]:
        if f.exists():
            dst = out / "source" / f.relative_to(src)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)
    res["source_files_sha256"] = {str(f.relative_to(out)): sha256_file(f) for f in sorted((out / "source").rglob("*")) if f.is_file()}
    (out / "evaluation.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps({r["test"]: {k: r.get(k) for k in ("diff", "ci95", "p_holm", "verdict")}
                                                  for r in rows}, indent=1, default=str), encoding="utf-8")
    (out / "report.md").write_text("# parallel_shadow_v1 final evaluation\n\n" + "\n".join(
        f"- {r['test']}: diff {r.get('diff')} CI {r.get('ci95')} Holm p {r['p_holm']} -> **{r['verdict']}**" for r in rows)
        + "\n\nSimulation only; not evidence of live trading ability; no change is authorised by this result.\n",
        encoding="utf-8")
    fill_manifest(out, "final", evaluation=res)
    print(json.dumps(res, indent=1, default=str))
    return res


def fill_manifest(run_dir, kind, summary=None, evaluation=None):
    """Fill what training_run_history.validate_run needs; registry.validator_result stays empty until record_review.
    Only touches a directory created by training_run_history (it has manifest.json)."""
    path = Path(run_dir) / "manifest.json"
    if not path.exists():
        return
    import gemini
    manifest = json.loads(path.read_text(encoding="utf-8"))
    na = "not applicable: no model fitting, selection or labels (frozen models, registered rules)"
    if kind == "interim":
        snap = Path(run_dir) / "snapshot"
        sm = json.loads((snap / "snapshot_manifest.json").read_text(encoding="utf-8"))
        files = [{"path": f"snapshot/{k}", "sha256": v["sha256"], "rows": v["rows"],
                  "retention_status": "local run directory only; not in git; not durably backed up"} for k, v in sm["files"].items()]
        w0, w1 = summary["window"]
        mt5 = {"used": True, "terminal_path": sm["terminal"], "terminal_info": sm.get("terminal_info") or "not recorded",
               "broker_info": {"server": sm["server"], **sm["symbol"]}, "fetch_start_utc": f"{sm['start_server']} (server clock)",
               "fetch_end_utc": f"{sm['end_server']} (server clock)", "retrieved_at_utc": sm["retrieved_utc"],
               "returned_rows": {k: v["rows"] for k, v in sm["files"].items()}, "not_applicable_reason": None}
        acc = {s: summary["systems"][s]["accounts"]["original"] for s in ("barrier", "gemini")}
        days = len(window_days(w0, w1))
        reg = {"parent_or_incumbent": "registered original accounts (live rules)",
               "selected_configuration": "parallel_shadow_v1 registration; no selection",
               "trades_per_day": {s: round(a.get("closed_trades", 0) / max(days, 1), 3) for s, a in acc.items()},
               "realized_win_rate": {s: a.get("win_rate") for s, a in acc.items()},
               "pf": {s: a.get("pf") for s, a in acc.items()}, "mean_r": "per-trade R in the trade CSVs; not summarised",
               "pnl": {s: a.get("net") for s, a in acc.items()}, "max_dd": {s: a.get("max_realised_dd_pct") for s, a in acc.items()}}
        rows = sum(v["rows"] for v in sm["files"].values())
    else:
        files = [{"path": k, "sha256": v, "retention_status": "copied into this run directory"}
                 for k, v in evaluation["source_files_sha256"].items()]
        w0, w1 = evaluation["window"]
        mt5 = {**manifest["data"].get("mt5_fetch", {}), "used": False,
               "not_applicable_reason": "evaluation reads the archived interim run outputs in source/"}
        reg = {"parent_or_incumbent": "registered original / equal_risk accounts",
               "selected_configuration": "parallel_shadow_v1 registered tests; no selection",
               "trades_per_day": "see evaluation.json", "realized_win_rate": "see evaluation.json", "pf": "see evaluation.json",
               "mean_r": "see evaluation.json", "pnl": "see evaluation.json", "max_dd": "see evaluation.json"}
        rows = len(files)
    manifest["data"].update({
        "symbols": ["GOLD#"], "data_sources": ["MetaTrader5 copy_rates_from, one read-only snapshot per run"],
        "source_files": files, "timezone": "MT5 server time (UTC+2 winter / UTC+3 summer); the *_utc fields hold server-clock times",
        "data_start_utc": w0, "data_end_utc": w1, "train_start_utc": na, "train_end_utc": na, "train_rows": na,
        "validation_start_utc": na, "validation_end_utc": na, "validation_rows": na,
        "test_start_utc": w0, "test_end_utc": w1, "test_rows": rows, "purge_details": na, "embargo_details": na,
        "raw_snapshot_retained": kind == "interim",
        "reproducibility_claim": "partial: snapshot kept only in the local run directory (not durable); code hash-frozen",
        "mt5_fetch": mt5})
    manifest["model"].update({"trained": False, "not_applicable_reason": "no training; frozen models "
                              + ", ".join(f"{m} sha256 {sha256_file(ROOT / m)}" for m in ("gold_barrier_final_xgb.json", gemini.MODEL_FILE))})
    manifest["search"].update({"performed": False, "not_applicable_reason": "registered accounts and tests; no search"})
    manifest["registry"].update({**reg, "validator_result": None})
    path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")


def record_review(run_dir, result, review):
    """Copy an independent review into the run and record its verdict; only then can the run be finalized."""
    import shutil
    run_dir = Path(run_dir)
    if result not in ("PASS", "FAIL") or (run_dir / "FINALIZED.json").exists():
        raise SystemExit("result must be PASS or FAIL, and the run must not be finalized")
    shutil.copyfile(review, run_dir / "validator_review.md")
    path = run_dir / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["registry"]["validator_result"] = f"{result} (validator_review.md)"
    path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")


# ---------------------------------------------------------------- validation on already-inspected history

def validate(out, start="2026-04-01 00:00", end="2026-05-08 00:00"):
    """Pipeline checks on history before 2026-05-08 (development data): snapshot bars, features and barrier
    probabilities equal the CSV export path; barrier accounts give the same entries on both inputs; the gemini
    account with no account rule binding equals shadow_replay_v1.execute trade by trade (entries, exits, R).
    This does NOT check the gemini balance, guards or lot path against an independent implementation."""
    import drl_trading_v2
    import shadow_replay_v1 as sr
    from barrier_meta_overlay import load_final_model
    guard_outcomes(start, end)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    snap = out / "snapshot"
    man = snapshot(snap, pd.Timestamp(start) - pd.Timedelta(days=60), end)
    df_s, feats, pr_s = barrier_frame(snap)
    df_c, feats_c = drl_trading_v2.load_and_prepare_data()
    df_c = df_c.dropna(subset=feats_c + ["ATR"]).reset_index(drop=True)
    pr_c = load_final_model().predict_proba(df_c[feats_c]).astype("float32")
    w = lambda d: ((d["TIME_DT"] >= start) & (d["TIME_DT"] < end)).to_numpy()
    a_s, a_c = df_s[w(df_s)].set_index("TIME_DT"), df_c[w(df_c)].set_index("TIME_DT")
    diff = a_s[feats].sub(a_c[feats_c]).abs()
    p_diff = np.abs(pr_s[w(df_s)][:, 1] - pd.Series(pr_c[w(df_c)][:, 1], index=a_c.index).reindex(a_s.index).to_numpy())
    res = {"snapshot": man["end_server"], "window": [start, end], "bars_snapshot": int(len(a_s)), "bars_csv": int(len(a_c)),
           "bars_only_in_one": int(len(a_s.index.symmetric_difference(a_c.index))),
           "feature_cells_differing_1e6": int((diff > 1e-6).to_numpy().sum()),
           "feature_diff_times": [str(t) for t in diff.index[(diff > 1e-6).any(axis=1)][:20]],
           "prob_max_abs_diff": float(np.nanmax(p_diff))}
    lot = fixed_lots(df_c, start)["barrier"]
    b_s = barrier_accounts(df_s, pr_s, pd.Timestamp(start), pd.Timestamp(end), lot)
    b_c = barrier_accounts(df_c, pr_c, pd.Timestamp(start), pd.Timestamp(end), lot)
    for name in b_s["accounts"]:
        ts, tc = b_s["accounts"][name]["trades"], b_c["accounts"][name]["trades"]
        res[f"barrier_{name}_same_trades"] = bool(len(ts) == len(tc) and (ts["entry_time"].to_numpy() == tc["entry_time"].to_numpy()).all()
                                                  and np.allclose(ts["pnl"], tc["pnl"]))
    m1, scored = gemini_scores(snap, start, end)
    sig = sr.entry_signal(scored)
    ref = sr.execute(m1[m1["TIME_DT"] < pd.Timestamp(end, tz="UTC")], scored, sig, entry_cost=0.085, exit_occupies_bar=True)
    tr, rj = gemini_account(m1, scored, sig, {"sizing": "USD", "rg": False, "daily_loss": False}, end=end)
    res["gemini_trades_execute_vs_account"] = [int(len(ref)), int(len(tr))]
    same_n = len(ref) == len(tr)
    res["gemini_same_trades"] = bool(same_n and all((ref[c].to_numpy() == tr[c].to_numpy()).all()
                                                     for c in ("bar_time", "exit_time", "exit_reason"))
                                     and all(np.allclose(ref[c].to_numpy(float), tr[c].to_numpy(float), equal_nan=True)
                                             for c in ("entry_price", "exit_price", "r", "sl_distance", "tp_distance")))
    res["gemini_rejects"] = rj["reason"].value_counts().to_dict()
    res["ok"] = bool(res["bars_only_in_one"] == 0 and res["feature_cells_differing_1e6"] == 0 and res["prob_max_abs_diff"] < 1e-6
                     and all(v for k, v in res.items() if k.startswith("barrier_") and k.endswith("_same_trades"))
                     and res["gemini_same_trades"])
    (out / "validate.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))
    return res


def selftest():
    import gemini
    br = REGISTRATION["broker"]
    # lot rules: same floor as gemini.normalize_lot (0.043 / 0.001 floors to 42 steps there), min-lot round-up, max
    assert normalize_lot(0.043, br) == 0.042  # 0.043 / 0.001 = 42.999..., floored to 42 steps, as in gemini.py
    assert normalize_lot(0.0071, br) == 0.01 and normalize_lot(0.006, br) is None and normalize_lot(80.0, br) == 50.0
    # live daily window: winter server UTC+2 -> starts at 16:00 server clock, ends 2 h behind the server clock
    w0, w1 = live_daily_window(pd.Timestamp("2027-01-05 12:00"))
    assert w0 == pd.Timestamp("2027-01-04 16:00") and w1 == pd.Timestamp("2027-01-05 10:00")
    w0, w1 = live_daily_window(pd.Timestamp("2027-07-05 20:30"))  # summer UTC+3: true UTC 17:30, host 01:30 next day
    assert w0 == pd.Timestamp("2027-07-05 16:00") and w1 == pd.Timestamp("2027-07-05 17:30")
    # metrics: fixed weekday calendar incl. the last day, weekend exit booked on Friday
    c = pd.DataFrame({"exit_time": pd.to_datetime(["2027-01-04 10:00", "2027-01-09 11:00"]), "pnl": [100.0, -50.0]})
    m, r = account_metrics(c, "2027-01-04", "2027-01-11 23:59", 10000.0)
    assert list(r.index) == list(pd.bdate_range("2027-01-04", "2027-01-11")) and abs(r.loc["2027-01-08"] + 50 / 10100) < 1e-12
    assert m["closed_trades"] == 2 and m["max_realised_dd_pct"] == round(-50 / 10100, 4)
    # gemini account on synthetic bars: a loss is booked at its exit, not at entry; the cross-midnight loss counts
    t = pd.date_range("2024-01-01 21:00", periods=600, freq="min", tz="UTC")  # synthetic, before PROTECTION_FLOOR
    px = np.r_[np.full(30, 2000.0), np.linspace(2000, 1990, 30), np.full(540, 1990.0)]
    m1 = pd.DataFrame({"TIME_DT": t, "OPEN": px, "HIGH": px + 0.05, "LOW": px - 0.05, "CLOSE": px, "SPREAD": 20.0})
    sc = pd.DataFrame({"bar_time": t[[10, 30, 100, 300]], "replay_buy_prob": 0.7, "rsi": 50.0, "atr": 2.0, "i": [10, 30, 100, 300]})
    sig = np.ones(4, bool)
    acc = {"sizing": "PCT", "rg": False, "daily_loss": True}
    tr, rj = gemini_account(m1, sc, sig, acc)
    assert tr["exit_reason"].iloc[0] == "sl" and tr["bal_before"].iloc[0] == 10000.0
    assert rj["reason"].iloc[0] == "occupied"  # signal at bar 30: first trade still open, balance untouched
    assert tr["bal_before"].iloc[1] == 10000.0 + tr["pnl"].iloc[0]  # booked once the first trade had closed
    assert tr["bal_after"].notna().all() and tr["bal_after"].iloc[-1] == tr["bal_before"].iloc[-1] + tr["pnl"].iloc[-1]
    big = {**REGISTRATION, "gemini": {**REGISTRATION["gemini"], "risk_per_trade": 0.3}}
    tr2, rj2 = gemini_account(m1, sc, sig, acc, reg=big)
    loss = -tr2["pnl"].iloc[0] / 10000.0
    assert loss > gemini.MAX_DAILY_LOSS_PCT and "daily_loss_lock" in set(rj2["reason"]), (loss, rj2)
    # bars at or after `end` are never used: the trade becomes open
    tr3, _ = gemini_account(m1, sc.iloc[:1], np.ones(1, bool), acc, end=t[20].tz_localize(None))
    assert tr3["status"].iloc[0] == "open" and np.isnan(tr3["pnl"].iloc[0])
    # LOT sizing uses the fixed lot; empty outputs keep their columns
    tl, _ = gemini_account(m1, sc, sig, {"sizing": "LOT", "rg": False, "daily_loss": False}, lot_fixed=0.0234)
    assert (tl["lot"] == 0.023).all()
    te, re_ = gemini_account(m1, sc, np.zeros(4, bool), acc)
    assert list(te.columns) == GEMINI_TRADE_COLS and list(re_.columns) == ["bar_time", "reason", "buy_prob"]
    # protocol v5: the only admissible start (winter UTC+2: 21:30Z Sunday is 23:30 server Sunday) ...
    assert first_monday_after(pd.Timestamp("2026-12-20 21:30", tz="UTC")) == pd.Timestamp("2026-12-21")
    assert first_monday_after(pd.Timestamp("2026-12-20 22:00", tz="UTC")) == pd.Timestamp("2026-12-28")
    assert first_monday_after(pd.Timestamp("2026-12-18 09:00", tz="UTC")) == pd.Timestamp("2026-12-21")
    # ... and no outcome for any part of an unfinished forward window, on any path
    global APPROVAL_FILE
    import tempfile
    saved = APPROVAL_FILE
    with tempfile.TemporaryDirectory() as tmp:
        APPROVAL_FILE = Path(tmp) / "a.json"
        APPROVAL_FILE.write_text(json.dumps({"forward_start_server": "2099-01-05 00:00"}), encoding="utf-8")
        for s_, e_ in (("2099-02-01", "2099-03-01"), ("2098-12-01", "2099-01-06")):
            try:
                guard_outcomes(s_, e_)
                raise AssertionError("guard let a protected window through")
            except SystemExit:
                pass
        guard_outcomes("2026-04-01", "2026-05-08")  # history stays allowed
        for text in ("{}", json.dumps({"forward_start_server": "NaT"}), json.dumps({"forward_start_server": "2099-01-05 00:00+02:00"})):
            APPROVAL_FILE.write_text(text, encoding="utf-8")  # invalid approvals keep the window closed
            try:
                guard_outcomes("2026-12-20", "2026-12-22")
                raise AssertionError("guard opened on an invalid approval")
            except SystemExit:
                pass
        APPROVAL_FILE = Path(tmp) / "missing.json"
        for s_, e_ in (("2026-12-20", "2026-12-22"), ("NaT", "2026-01-01")):
            try:
                guard_outcomes(s_, e_)
                raise AssertionError("guard opened without an approval or on NaT")
            except SystemExit:
                pass
        # a signal just before the floor whose exit bars run past it (r3 counterexample)
        tx = pd.date_range("2026-12-20 23:50", periods=60, freq="min", tz="UTC")
        m_x = pd.DataFrame({"TIME_DT": tx, "OPEN": 2000.0, "HIGH": 2000.05, "LOW": 1990.0, "CLOSE": 2000.0, "SPREAD": 20.0})
        s_x = pd.DataFrame({"bar_time": tx[[9]], "replay_buy_prob": 0.7, "rsi": 50.0, "atr": 2.0, "i": [9]})
        try:
            gemini_account(m_x, s_x, np.ones(1, bool), {"sizing": "PCT", "rg": False, "daily_loss": False})
            raise AssertionError("gemini_account read exit bars past the floor")
        except SystemExit:
            pass
        m_future = pd.DataFrame({"bar_time": pd.to_datetime(["2099-02-02 10:00"], utc=True)})
        try:
            gemini_account(None, m_future, np.ones(1, bool), {})
            raise AssertionError("gemini_account computed inside a protected window")
        except SystemExit:
            pass
    APPROVAL_FILE = saved
    # single final run: a completed run refuses another; an unfinished one needs a committed failure record
    global FINAL_RUN_FILE
    saved_final = FINAL_RUN_FILE
    with tempfile.TemporaryDirectory() as tmp:
        FINAL_RUN_FILE = Path(tmp) / "final.json"
        start_final_run(Path(tmp) / "run1", "t0")
        try:
            start_final_run(Path(tmp) / "run2", "t1")  # FAILURE_LOG does not name run1
            raise AssertionError("retry without a committed failure record")
        except SystemExit:
            pass
        FINAL_RUN_FILE.write_text(json.dumps({"status": "completed", "run_out": "x"}), encoding="utf-8")
        try:
            start_final_run(Path(tmp) / "run3", "t2")
            raise AssertionError("second final run after completion")
        except SystemExit:
            pass
    FINAL_RUN_FILE = saved_final
    print("selftest OK")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("snapshot").add_argument("--out", required=True)
    r = sub.add_parser("run"); r.add_argument("--snapshot", required=True); r.add_argument("--out", required=True)
    e = sub.add_parser("evaluate"); e.add_argument("--src", required=True); e.add_argument("--out", required=True)
    sub.add_parser("validate").add_argument("--out", required=True)
    sub.add_parser("freeze"); sub.add_parser("selftest"); sub.add_parser("check")
    rv = sub.add_parser("record-review"); rv.add_argument("run_dir"); rv.add_argument("--result", required=True)
    rv.add_argument("--review", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "snapshot":
        start, _, _, _ = check_gates()
        print(json.dumps(snapshot(a.out, start - pd.Timedelta(days=60)), indent=1))
    elif a.cmd == "run":
        print(json.dumps(run(a.snapshot, a.out), indent=1, default=str))
    elif a.cmd == "evaluate":
        evaluate(a.src, a.out)
    elif a.cmd == "validate":
        validate(a.out)
    elif a.cmd == "record-review":
        record_review(a.run_dir, a.result, a.review)
    elif a.cmd == "check":
        start, end, _, _ = check_gates()
        print(f"gates OK: observation period {start} .. {end} (server time)")
    elif a.cmd == "freeze":
        print(json.dumps(freeze(), indent=1))
    else:
        selftest()


if __name__ == "__main__":
    main()
