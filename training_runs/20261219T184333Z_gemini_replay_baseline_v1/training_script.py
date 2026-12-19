"""Account-level replay of the gemini rules as deployed after the P0 server-clock fix (POST) and as they behaved
before it (PRE), on the development replay already archived by E-039 (no new data is fetched or read).

    python -B gemini_replay_baseline_v1.py            # writes training_runs/<utc>_gemini_replay_baseline_v1/
    python -B gemini_replay_baseline_v1.py selftest

Inputs: E-039 run directory files replay_m1.csv.gz and scored.csv.gz (live model gold_long_recent_candidate_xgb.json,
scored by shadow_replay_v1 with gemini's hours, weekdays, RSI and 0.65 threshold; `signal` = shadow_replay_v1.entry_signal).
Their sha256 must equal E-039 FINALIZED.json. Replay bars 2026-06-01..2026-12-11 (server clock); the model was fit on
data before 2026-06-01, but this period was already examined (E-039/E-040), so this is a development baseline,
never new out-of-sample evidence. No parameter is searched.

Account (both variants): balance 10,000, risk 0.5% of balance x rolling-PF multiplier (30 trades / min 18 / PF 1.15
-> x0.5), broker lots (min 0.01, step 0.001, floor; below min allowed up to 1.5x risk), one position, spread limit,
daily-loss lock at -5% of balance, 15-min loss cooldown. As in gemini.py the spread gate and the lot size use the
quoted spread only (bar SPREAD), and SL/TP are placed from the requested ask (next bar open + SPREAD). The fill is
that ask + measured entry slippage 0.035; long exits on bid bars, stop first when a bar touches both; stop exits a
further 0.133 worse (gemini live orders before 2026-12-21: 90 entries, 42 stop exits); positive target slippage is
ignored. 0.085 USD/oz per round trip (project cost convention, not seen by gemini's gates) is charged in P&L only.
POST: daily window = server day 00:00 .. now; cooldown and rolling PF see a trade at its exit; timeout 90 minutes.
PRE: daily window = parallel_shadow_v1.live_daily_window (host UTC+8 naive query); cooldown and rolling PF see a
trade only when gemini's history sync wrote it, i.e. server-clock offset (2-3 h) after the exit, and the cooldown
then blocks 15 minutes from that moment; timeout after 90 minutes + offset.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
E039 = ROOT / "training_runs" / "20261219T113026Z_research_e039_exp_gemini_cost_gate_v1"
READ_UNTIL = pd.Timestamp("2026-12-17", tz="UTC")  # E-039 read_until (its manifest); nothing at or after it is used
SLIP_ENTRY, SLIP_STOP, EXTRA = 0.035, 0.133, 0.085
INIT, RISK = 10000.0, 0.005
BROKER = {"min_lot": 0.01, "lot_step": 0.001, "max_lot": 50.0}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def offset(dt):
    """Server clock minus UTC at a server-clock timestamp (Europe/Athens)."""
    from zoneinfo import ZoneInfo
    naive = pd.Timestamp(dt).tz_localize(None).to_pydatetime()
    return pd.Timedelta(naive.replace(tzinfo=ZoneInfo("Europe/Athens")).utcoffset())


def live_daily_window(dt):
    """Same as parallel_shadow_v1.live_daily_window (imported there; copied to keep this tool standalone-testable)."""
    utc = dt - offset(dt)
    return (utc + pd.Timedelta(hours=8)).normalize() - pd.Timedelta(hours=8), utc


def normalize_lot(raw, mult_limit=1.5):
    if raw < BROKER["min_lot"]:
        return BROKER["min_lot"] if raw * mult_limit >= BROKER["min_lot"] else None
    step = BROKER["lot_step"]
    return round(math.floor(min(raw, BROKER["max_lot"]) / step) * step, 3)


def rolling_mult(pnls, g):
    """gemini rolling-PF guard: last WINDOW closed trades, needs MIN_TRADES, PF strictly below the limit -> RISK_MULT."""
    if len(pnls) < g.ROLLING_GUARD_MIN_TRADES:
        return 1.0
    r = np.asarray(pnls[-g.ROLLING_GUARD_WINDOW:])
    gl = -r[r < 0].sum()
    return g.ROLLING_GUARD_RISK_MULT if (r[r > 0].sum() / gl if gl > 0 else np.inf) < g.ROLLING_GUARD_MIN_PROFIT_FACTOR else 1.0


def run_account(m1, scored, signal, variant, g, simulate_exit, spread_mult=1.0, slip=True):
    """g: the gemini module (constants, spread limit). Returns trades DataFrame and reject counts."""
    times = m1["TIME_DT"]
    bal, trades, rejects, closed = INIT, [], {}, []   # closed: (exit_time, seen_time, pnl)
    pending, exits = None, {}
    hold = g.MAX_HOLD_MINUTES
    for row in scored[signal].itertuples(index=False):
        dt = row.bar_time + pd.Timedelta(minutes=1)
        if pending is not None and (dt > pending["exit_time"] or (dt == pending["exit_time"] and pending["exit_reason"] == "timeout")):
            bal += pending["pnl"]
            lag = offset(pending["exit_time"]) if variant == "PRE" else pd.Timedelta(0)
            closed.append((pending["exit_time"], pending["exit_time"] + lag, pending["pnl"]))
            pending = None
        why = None
        sl = max(row.atr * g.SL_ATR_MULT, g.MIN_SL_PRICE)
        tp = max(row.atr * g.TP_ATR_MULT, g.MIN_TP_PRICE)
        seen = [(e, s, p) for e, s, p in closed if s <= dt]
        last_loss = next(((s for e, s, p in reversed(seen) if True)), None) if seen and seen[-1][2] < 0 else None
        if pending is not None:
            why = "occupied"
        elif last_loss is not None and dt - last_loss < pd.Timedelta(minutes=g.LOSS_COOLDOWN_MINUTES):
            why = "loss_cooldown"
        elif row.i + 1 >= len(m1):
            why = "no_next_bar"
        sp = np.nan
        if why is None:
            sp = float(m1["SPREAD"].iloc[row.i + 1]) * spread_mult
            if sp > g.get_spread_limit_points(tp):
                why = "spread_limit"
        if why is None:
            if variant == "PRE":
                w0, w1 = live_daily_window(dt.tz_localize(None))
            else:
                w0, w1 = dt.tz_localize(None).normalize(), dt.tz_localize(None) + pd.Timedelta(minutes=5)
            realised = sum(p for e, s, p in closed if w0 <= e.tz_localize(None) < w1)
            if realised <= -bal * g.MAX_DAILY_LOSS_PCT:
                why = "daily_loss_lock"
        mult = 1.0
        if why is None:
            mult = rolling_mult([p for e, s, p in seen], g)
            stop_cost = sl * 100.0 + sp * g.PRICE_PER_POINT * 100.0
            lot = normalize_lot(bal * RISK * mult / stop_cost, g.MIN_LOT_MAX_RISK_MULT)
            if lot is None:
                why = "lot_below_minimum"
        if why is not None:
            rejects[why] = rejects.get(why, 0) + 1
            continue
        ask = m1["OPEN"].iloc[row.i + 1] + sp * g.PRICE_PER_POINT          # request price; SL/TP placed from it
        entry = ask + (SLIP_ENTRY if slip else 0.0)                       # fill
        limit = hold + (offset(dt).total_seconds() / 60 if variant == "PRE" else 0)
        x = simulate_exit(m1.iloc[row.i + 1:row.i + 1 + int(limit) + 60], ask, sl, tp, limit)
        if x["exit_reason"] == "data_end":
            rejects["data_end"] = rejects.get("data_end", 0) + 1
            continue
        px = x["exit_price"] - (SLIP_STOP if slip and x["exit_reason"] == "sl" else 0.0)
        pending = {"bar_time": row.bar_time, "entry": entry, "sl": sl, "tp": tp, "lot": lot, "rg_mult": mult, "bal_before": bal,
                   "exit_time": x["exit_time"], "exit_reason": x["exit_reason"], "exit_price": px,
                   "pnl": (px - entry - EXTRA) * 100.0 * lot, "r": (px - entry - EXTRA) / sl}
        trades.append(pending)
    return pd.DataFrame(trades), rejects


def make_exit(intrabar_evidence):
    def simulate_exit(bars, entry, sl, tp, hold_minutes):
        deadline = bars["TIME_DT"].iloc[0] + pd.Timedelta(minutes=hold_minutes)
        for bar in bars.itertuples(index=False):
            if bar.TIME_DT >= deadline:
                return {"exit_time": bar.TIME_DT, "exit_reason": "timeout", "exit_price": bar.OPEN}
            hit = intrabar_evidence("long", entry, tp, sl, bar.HIGH, bar.LOW)["observed_order"]
            if hit in ("sl", "Unknown"):
                return {"exit_time": bar.TIME_DT, "exit_reason": "sl", "exit_price": min(bar.OPEN, entry - sl)}
            if hit == "tp":
                return {"exit_time": bar.TIME_DT, "exit_reason": "tp", "exit_price": max(bar.OPEN, entry + tp)}
        return {"exit_time": bars["TIME_DT"].iloc[-1], "exit_reason": "data_end", "exit_price": np.nan}
    return simulate_exit


def metrics(t, days):
    if not len(t):
        return {"trades": 0, "net_usd": 0.0, "net_usd_per_day": 0.0}
    p = t["pnl"].to_numpy()
    eq = INIT + np.cumsum(p)
    peak = np.maximum.accumulate(np.r_[INIT, eq])[1:]
    gl = -p[p < 0].sum()
    return {"trades": int(len(t)), "win_rate": float((p > 0).mean()), "pf": float(p[p > 0].sum() / gl) if gl else None,
            "net_usd": float(p.sum()), "net_pct": float(p.sum() / INIT * 100), "max_dd_pct": float(((eq - peak) / peak).min() * 100),
            "mean_r": float(t["r"].mean()), "net_usd_per_day": float(p.sum() / days),
            "exit_reasons": t["exit_reason"].value_counts().to_dict(), "rg_half_risk_trades": int((t["rg_mult"] < 1).sum())}


def daily(t, days_index):
    s = t.groupby(t["exit_time"].dt.tz_localize(None).dt.normalize())["pnl"].sum() if len(t) else pd.Series(dtype=float)
    return s.reindex(days_index, fill_value=0.0)


def week_boot(diff, draws=5000, seed=20261220):
    weeks = diff.groupby(diff.index.to_period("W")).sum().to_numpy()
    rng = np.random.default_rng(seed)
    b = rng.choice(weeks, size=(draws, len(weeks)), replace=True).sum(1)
    return float(weeks.sum()), [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def load():
    fin = json.loads((E039 / "FINALIZED.json").read_text(encoding="utf-8"))["file_sha256"]
    for f in ("replay_m1.csv.gz", "scored.csv.gz"):
        if sha256(E039 / f) != fin[f]:
            raise SystemExit(f"{f} does not match the E-039 FINALIZED.json sha256")
    m1 = pd.read_csv(E039 / "replay_m1.csv.gz", parse_dates=["TIME_DT"])
    sc = pd.read_csv(E039 / "scored.csv.gz", parse_dates=["bar_time"])
    if m1["TIME_DT"].max() >= READ_UNTIL or sc["bar_time"].max() >= READ_UNTIL:
        raise SystemExit("data at or after read_until")
    return m1, sc


def main():
    sys.path.insert(0, str(ROOT))
    import gemini
    from shadow_replay_v1 import intrabar_evidence
    import subprocess
    import training_run_history as history
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    run = history.create_run("gemini_replay_baseline_v1", Path(__file__), "python -B gemini_replay_baseline_v1.py")
    m1, sc = load()
    sig = sc["signal"].astype(bool).to_numpy()
    sim = make_exit(intrabar_evidence)
    days_index = pd.bdate_range(sc["bar_time"].min().tz_localize(None).normalize(), sc["bar_time"].max().tz_localize(None).normalize())
    n_days = len(days_index)
    out, tr = {"inputs": {"e039_dir": E039.name, "bars_scored": int(len(sc)), "signal_bars": int(sig.sum()),
                          "window_server": [str(sc["bar_time"].min()), str(sc["bar_time"].max())], "weekdays": n_days,
                          "gemini_sha256": sha256(ROOT / "gemini.py"), "model_sha256": sha256(ROOT / gemini.MODEL_FILE),
                          "risk": RISK, "threshold": gemini.CONF_THRESHOLD}}, {}
    for name, kw in {"POST": {}, "PRE": {}, "POST_no_slippage": {"slip": False}, "POST_spread_x1.5": {"spread_mult": 1.5},
                     "PRE_spread_x1.5": {"spread_mult": 1.5}}.items():
        variant = name.split("_")[0]
        t, rj = run_account(m1, sc, sig, variant, gemini, sim, **kw)
        tr[name] = t
        out[name] = {**metrics(t, n_days), "rejects": rj}
    d_post, d_pre = daily(tr["POST"], days_index), daily(tr["PRE"], days_index)
    total, ci = week_boot(d_post - d_pre)
    out["POST_minus_PRE"] = {"net_usd": total, "ci95_week_block": ci,
                             "same_entries": int(len(set(tr["POST"]["bar_time"]) & set(tr["PRE"]["bar_time"]))),
                             "only_post": int(len(set(tr["POST"]["bar_time"]) - set(tr["PRE"]["bar_time"]))),
                             "only_pre": int(len(set(tr["PRE"]["bar_time"]) - set(tr["POST"]["bar_time"])))}
    out["no_trade"] = {"trades": 0, "net_usd": 0.0, "max_dd_pct": 0.0}
    for k, t in tr.items():
        t.to_csv(run / f"trades_{k}.csv", index=False)
    (run / "metrics.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps(out, indent=1, default=str))
    fill_manifest(run, out, m1, sc, dirty)
    errors = history.finalize_run(run, "research_only")
    print("finalize errors:", errors)
    if not errors:
        history.register_run(run)
    print("run dir:", run)


def fill_manifest(run, out, m1, sc, dirty):
    fin = json.loads((E039 / "FINALIZED.json").read_text(encoding="utf-8"))["file_sha256"]
    mp = run / "manifest.json"
    man = json.loads(mp.read_text(encoding="utf-8"))
    src = [{"path": f"{E039.name}/{f}", "sha256": fin[f], "retention_status": "git (E-039 run directory)"}
           for f in ("replay_m1.csv.gz", "scored.csv.gz")]
    man["random_seed_note"] = "week-block bootstrap seed 20261220 (week_boot); the replay itself is deterministic"
    man["random_seeds"] = {"bootstrap": "20261220"}
    man["git_dirty_paths_before_run"] = dirty or ["(clean)"]
    man["git_dirty_reason"] = ("uncommitted paths listed in git_dirty_paths_before_run; none is read by this script "
                               "(inputs are the hash-checked E-039 files, gemini.py and the model, whose sha256 are in metrics inputs)")
    na = "not_applicable_replay_of_archived_scores"
    man["data"].update({
        "symbols": ["GOLD#"], "data_sources": [s["path"] for s in src], "source_files": src,
        "timezone": "MT5 server clock (Europe/Athens, UTC+2/+3); timestamps carry a UTC tag on server-clock values",
        "data_start_utc": f"{m1['TIME_DT'].iloc[0]} (server clock)", "data_end_utc": f"{m1['TIME_DT'].iloc[-1]} (server clock)",
        "train_start_utc": na, "train_end_utc": na, "train_rows": na,
        "validation_start_utc": na, "validation_end_utc": na, "validation_rows": na,
        "test_start_utc": f"{sc['bar_time'].min()} (server clock)", "test_end_utc": f"{sc['bar_time'].max()} (server clock)",
        "test_rows": int(len(sc)), "purge_details": na, "embargo_details": na, "raw_snapshot_retained": True,
        "reproducibility_claim": "inputs are the hash-checked E-039 files; trades and metrics recompute exactly with this script"})
    man["data"]["mt5_fetch"]["not_applicable_reason"] = "no MT5 access; reads only the archived E-039 M1 and scores"
    man["model"]["not_applicable_reason"] = "no model trained; live model scores archived by E-039 (gold_long_recent_candidate_xgb.json)"
    man["search"]["not_applicable_reason"] = "no parameter search; gemini.py constants as deployed"
    p_ = out["POST"]
    man["registry"].update({"parent_or_incumbent": "gemini.py (deployed 2026-12-20, P0 clock fix)",
                            "selected_configuration": "POST (deployed rules) vs PRE (pre-fix behaviour)",
                            "trades_per_day": round(p_["trades"] / out["inputs"]["weekdays"], 3),
                            "realized_win_rate": round(p_["win_rate"], 4), "pf": round(p_["pf"], 4), "mean_r": round(p_["mean_r"], 4),
                            "pnl": f"{p_['net_usd']:.2f} USD on 10,000", "max_dd": f"{p_['max_dd_pct']:.2f}%",
                            "validator_result": "selftest OK; Codex review research_evidence/agent_tasks/gemini_replay_baseline_v1_codex_review.md"})
    mp.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    d = out["POST_minus_PRE"]
    rows = "\n".join(f"| {k} | {v['trades']} | {v['win_rate']:.3f} | {v['pf']:.3f} | {v['net_usd']:.0f} | {v['max_dd_pct']:.2f}% | {v['mean_r']:.3f} |"
                     for k, v in out.items() if isinstance(v, dict) and "pf" in v)
    (run / "report.md").write_text("\n".join([
        "# gemini 帳戶層級基準回放（P0 時鐘修正前後）", "",
        "證據等級：development。模型以 2026-06-01 前資料擬合；2026-06-01..12-11 的回放已在 E-039/E-040 看過，不是新的樣本外證據。沒有參數搜尋。", "",
        "| 情境 | 筆數 | 勝率 | PF | 淨損益 USD（起始 10,000） | 最大回撤 | 平均 R |", "|---|---:|---:|---:|---:|---:|---:|", rows,
        "| 不交易 | 0 | – | – | 0 | 0% | – |", "",
        f"POST − PRE：{d['net_usd']:.0f} USD，週區塊 95% CI {[round(x) for x in d['ci95_week_block']]}；共同進場 {d['same_entries']}、只有 POST {d['only_post']}、只有 PRE {d['only_pre']}。",
        "解讀限制：在既有開發資料與本模擬假設下，POST 比 PRE 少虧，兩者都低於不交易；被冷卻拒絕的是訊號列，不是避開的交易筆數；不能宣稱時鐘修正帶來可持續的獲利改善。",
        "", "```json", json.dumps(out, indent=1, default=str), "```"]), encoding="utf-8")


def selftest():
    import types
    g = types.SimpleNamespace(MAX_HOLD_MINUTES=90, SL_ATR_MULT=1.6, TP_ATR_MULT=1.3, MIN_SL_PRICE=0.6, MIN_TP_PRICE=1.5,
                              LOSS_COOLDOWN_MINUTES=15, PRICE_PER_POINT=0.01, MAX_DAILY_LOSS_PCT=0.05,
                              ROLLING_GUARD_MIN_TRADES=18, ROLLING_GUARD_WINDOW=30, ROLLING_GUARD_MIN_PROFIT_FACTOR=1.15,
                              ROLLING_GUARD_RISK_MULT=0.5, MIN_LOT_MAX_RISK_MULT=1.5, get_spread_limit_points=lambda tp: 1e9)
    t0 = pd.Timestamp("2026-12-01 10:00", tz="UTC")  # server clock, winter: offset 2 h
    n = 400
    tt = [t0 + pd.Timedelta(minutes=k) for k in range(n)]
    m1 = pd.DataFrame({"TIME_DT": tt, "OPEN": 100.0, "HIGH": 100.2, "LOW": 99.8, "CLOSE": 100.0, "SPREAD": 20})
    m1.loc[5, "LOW"] = 90.0   # first trade (entered at bar 1) is stopped at bar 5
    sc = pd.DataFrame({"i": [0, 10, 200], "bar_time": [tt[0], tt[10], tt[200]], "atr": 1.0})
    sig = np.ones(3, bool)
    ev = lambda side, e, tp, sl, h, l: {"observed_order": "sl" if l <= e - sl else ("tp" if h >= e + tp else None)}
    sim = make_exit(ev)
    post, rj_post = run_account(m1, sc, sig, "POST", g, sim)
    pre, rj_pre = run_account(m1, sc, sig, "PRE", g, sim)
    # POST: bar 10 is within 15 min of the stop at bar 5 -> cooldown; bar 200 trades and times out after 90 min.
    assert rj_post == {"loss_cooldown": 1} and len(post) == 2, (rj_post, post)
    assert post.iloc[1]["exit_reason"] == "timeout" and post.iloc[1]["exit_time"] == tt[201] + pd.Timedelta(minutes=90)
    # PRE: the loss is not seen until 2 h later, so bar 10 trades (and is not blocked); the timeout comes 2 h later.
    assert "loss_cooldown" not in rj_pre and len(pre) >= 2, (rj_pre, pre)
    assert pre.iloc[-1]["exit_time"] - pre.iloc[-1]["bar_time"] >= pd.Timedelta(minutes=200), pre
    # stop slippage and entry costs
    e = post.iloc[0]
    ask = 100.0 + 0.2   # SL placed from the request ask, not from the slipped fill
    assert abs(e["entry"] - (ask + SLIP_ENTRY)) < 1e-9 and abs(e["exit_price"] - (ask - e["sl"] - SLIP_STOP)) < 1e-9
    assert abs(e["pnl"] - (e["exit_price"] - e["entry"] - EXTRA) * 100 * e["lot"]) < 1e-9
    # PRE: the loss becomes visible 2 h after the stop; a signal 2 h 5 min after the stop is blocked by the cooldown
    sc2 = pd.DataFrame({"i": [0, 5 + 125], "bar_time": [tt[0], tt[5 + 125]], "atr": 1.0})
    pre2, rj2 = run_account(m1, sc2, np.ones(2, bool), "PRE", g, sim)
    assert rj2 == {"loss_cooldown": 1} and len(pre2) == 1, rj2
    # daily loss: a big loss (> 5% of balance) locks the rest of the server day in POST
    g2 = types.SimpleNamespace(**{**vars(g), "MIN_LOT_MAX_RISK_MULT": 1.5, "LOSS_COOLDOWN_MINUTES": 0})
    big = m1.copy(); big.loc[5, "LOW"] = 0.0; big.loc[5, "OPEN"] = 40.0   # gap far below the stop
    sc3 = pd.DataFrame({"i": [0, 20], "bar_time": [tt[0], tt[20]], "atr": 1.0})
    tr3, rj3 = run_account(big, sc3, np.ones(2, bool), "POST", g2, sim)
    assert tr3.iloc[0]["pnl"] < -0.05 * INIT and rj3 == {"daily_loss_lock": 1}, (tr3, rj3)
    # ... and the lock is released on the next server day (signal at 10:10 the following day trades)
    big2 = pd.concat([big, pd.DataFrame({"TIME_DT": [t0 + pd.Timedelta(minutes=k) for k in range(n, 1700)], "OPEN": 100.0,
                                          "HIGH": 100.2, "LOW": 99.8, "CLOSE": 100.0, "SPREAD": 20})], ignore_index=True)
    sc3b = pd.DataFrame({"i": [0, 20, 1450], "bar_time": [tt[0], tt[20], big2["TIME_DT"][1450]], "atr": 1.0})
    tr3b, rj3b = run_account(big2, sc3b, np.ones(3, bool), "POST", g2, sim)
    assert len(tr3b) == 2 and rj3b == {"daily_loss_lock": 1} and tr3b.iloc[1]["bar_time"] == big2["TIME_DT"][1450], (tr3b, rj3b)
    # rolling-PF rule: min trades, last-30 window, strict PF threshold (equal -> no cut)
    assert rolling_mult([-1.0] * 17, g) == 1.0 and rolling_mult([-1.0] * 18, g) == 0.5
    assert rolling_mult([1.15, -1.0] * 15, g) == 1.0                       # PF exactly 1.15
    assert rolling_mult([1.14, -1.0] * 15, g) == 0.5                       # PF 1.14
    assert rolling_mult([-1.0] * 10 + [1.2, -1.0] * 15, g) == 1.0          # older losses fall out of the 30-trade window
    assert rolling_mult([1.0] * 20, g) == 1.0                              # no losses -> PF infinite
    # rolling PF: after 18 losing trades the risk multiplier halves
    m4 = pd.DataFrame({"TIME_DT": [t0 + pd.Timedelta(minutes=k) for k in range(2000)], "OPEN": 100.0, "HIGH": 100.2,
                       "LOW": 99.8, "CLOSE": 100.0, "SPREAD": 20})
    for k in range(19):
        m4.loc[50 * k + 3, "LOW"] = 98.0
    sc4 = pd.DataFrame({"i": [50 * k for k in range(19)], "bar_time": [m4["TIME_DT"][50 * k] for k in range(19)], "atr": 1.0})
    g4 = types.SimpleNamespace(**{**vars(g2), "MAX_DAILY_LOSS_PCT": 1.0})   # isolate the rolling-PF rule
    tr4, _ = run_account(m4, sc4, np.ones(19, bool), "POST", g4, sim)
    assert len(tr4) == 19 and (tr4["rg_mult"].iloc[:18] == 1).all() and tr4["rg_mult"].iloc[18] == 0.5, tr4["rg_mult"].tolist()
    assert normalize_lot(0.0071) == 0.01 and normalize_lot(0.006) is None and normalize_lot(0.12345) == 0.123
    lo, hi = live_daily_window(pd.Timestamp("2026-12-01 10:00"))
    assert (lo, hi) == (pd.Timestamp("2026-11-30 16:00"), pd.Timestamp("2026-12-01 08:00"))
    global READ_UNTIL
    saved, READ_UNTIL = READ_UNTIL, pd.Timestamp("2026-12-01", tz="UTC")   # archived data reaches past this
    try:
        load()
        raise AssertionError("data past read_until accepted")
    except SystemExit as exc:
        assert "read_until" in str(exc), exc
    finally:
        READ_UNTIL = saved
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
