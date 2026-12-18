"""T-033 (diagnostic): position-sizing x risk-guard factorial ablation with risk-adjusted metrics.
Pre-declared in AGENT_TASKS.md (commit ca1e18e). barrier test slice (already inspected), cost spread x1.204 + 5.

`sim` is a port of barrier_classifier_strategy.simulate_barrier restricted to the FINAL_PARAMS feature set, with a
pluggable sizing rule, per-guard switches and a per-trade / per-episode log. It must reproduce simulate_barrier
exactly (checked by `verify`) before any result is computed.
  python sizing_risk_ablation_v1.py <out_dir>   |   python sizing_risk_ablation_v1.py selftest
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

SEED, BOOT, COST_MULT, EXTRA = 20261218, 2000, 1.204, 5.0
RISK, INIT = 0.028, 1000.0
GUARDS = ("DD", "LS", "LP", "RG", "DL")
LEVERAGE = 100  # illustrative only; XM's actual GOLD leverage was not verified


def guard_params(P, on):
    """simulate_barrier keyword values for the enabled guard set `on`."""
    return {
        "drawdown_guard_start_pct": P["drawdown_guard_start_pct"] if "DD" in on else None,
        "drawdown_guard_full_pct": P["drawdown_guard_full_pct"], "drawdown_guard_min_risk_mult": P["drawdown_guard_min_risk_mult"],
        "loss_streak_threshold": P["loss_streak_threshold"] if "LS" in on else None, "loss_streak_risk_mult": P["loss_streak_risk_mult"],
        "loss_streak_pause_threshold": P["loss_streak_pause_threshold"] if "LP" in on else None,
        "loss_streak_pause_ticks": P["loss_streak_pause_ticks"],
        "rolling_guard_window": P["rolling_guard_window"] if "RG" in on else None,
        "rolling_guard_min_trades": P["rolling_guard_min_trades"], "rolling_guard_min_profit_factor": P["rolling_guard_min_profit_factor"],
        "rolling_guard_min_win_rate": P["rolling_guard_min_win_rate"], "rolling_guard_risk_mult": P["rolling_guard_risk_mult"],
        "rolling_guard_pause_ticks": P["rolling_guard_pause_ticks"],
        "max_daily_loss_pct": P["max_daily_loss_pct"] if "DL" in on else None,
    }


def _rolling_bad(rewards, g):
    if g["rolling_guard_window"] is None or len(rewards) < g["rolling_guard_min_trades"]:
        return False
    r = np.asarray(rewards[-int(g["rolling_guard_window"]):], dtype=np.float64)
    gl = float(-r[r < 0].sum())
    pf = float(r[r > 0].sum()) / gl if gl > 0 else float("inf")
    bad = g["rolling_guard_min_profit_factor"] is not None and pf < g["rolling_guard_min_profit_factor"]
    wr = g["rolling_guard_min_win_rate"]
    return bad or (wr is not None and float((r > 0).mean()) < wr)


def sim(a, P, sizing, on, unit_lot=None, init=INIT, stop_out=0.0, lot_round=False, lot_step=0.01, min_lot=0.01):
    """a: dict of arrays (close, open, high, low, atr, p1, p2, spread, hour, wd, rsi, date).
    sizing: ONE (scale 1, guards' size multipliers skipped, as simulate_barrier with risk_per_trade=None),
    PCT (risk x balance / stop cost), USD (risk x INIT / stop cost), LOT (constant unit_lot)."""
    g = guard_params(P, on)
    thr, hours, wds = P["threshold"], set(P["allowed_entry_hours"]), set(P["allowed_entry_weekdays"])
    c, o, h, l, atr, p1, p2, spr = (a[k] for k in ("close", "open", "high", "low", "atr", "p1", "p2", "spread"))
    n = len(c)
    bal, peak, pos, scale = init, init, 0, 1.0
    prev_sig, cur_date, day_start, locked, ls, pause = 0, None, init, False, 0, 0
    rewards, trades, eps, bal_hist = [], [], [], [bal]
    stopped = False
    for i in range(n):
        if a["date"][i] != cur_date:
            cur_date, day_start, locked = a["date"][i], bal, False
        sig = 1 if p1[i] >= p2[i] else 2
        base = (sig == 1 and p1[i] >= thr and a["hour"][i] in hours and a["wd"][i] in wds
                and not any(lo <= a["rsi"][i] <= hi for lo, hi in P["excluded_rsi_ranges"]))
        has = base and not locked and pause <= 0
        ep_start = base and not a["base_prev"][i]  # S-episode start (alpha_ladder definition)
        if pos == 0:
            if has and sig != prev_sig:
                sp = float(spr[i]); sp = sp if np.isfinite(sp) and sp > 0 else 30.0
                tp, sl = max(atr[i] * P["tp_atr"], P["min_tp_price"]), max(atr[i] * P["sl_atr"], P["min_sl_price"])
                stop_cost = sl * 100.0 + sp * 0.01 * 100.0
                m_dd = m_ls = m_rg = 1.0
                if sizing == "ONE":
                    sc = 1.0
                else:
                    peak = max(peak, bal)
                    if g["drawdown_guard_start_pct"] is not None and peak > 0:
                        dd = max(0.0, 1.0 - bal / peak)
                        if dd >= g["drawdown_guard_start_pct"]:
                            prog = min((dd - g["drawdown_guard_start_pct"]) / (g["drawdown_guard_full_pct"] - g["drawdown_guard_start_pct"]), 1.0)
                            m_dd = 1.0 - (1.0 - max(0.0, min(g["drawdown_guard_min_risk_mult"], 1.0))) * prog
                    if g["loss_streak_threshold"] is not None and ls >= g["loss_streak_threshold"]:
                        m_ls = max(0.0, min(g["loss_streak_risk_mult"], 1.0))
                    if _rolling_bad(rewards, g):
                        m_rg = max(0.0, min(g["rolling_guard_risk_mult"], 1.0))
                    mult = m_dd * m_ls * m_rg
                    sc = {"PCT": max(bal, 0.0) * RISK * mult / max(stop_cost, 1e-9),
                          "USD": init * RISK * mult / max(stop_cost, 1e-9),  # fixed share of the INITIAL balance
                          "LOT": (unit_lot or 0.0) * mult}[sizing]
                if lot_round and math.floor(sc / lot_step + 1e-9) * lot_step < min_lot - 1e-12:
                    if ep_start:
                        eps.append((i, "min_lot"))
                else:
                    if lot_round:
                        sc = round(math.floor(sc / lot_step + 1e-9) * lot_step, 6)
                    pos, scale, entry, e_tp, e_sl, e_sp, hold = 1, sc, c[i], tp, sl, sp, 0
                    trades.append({"entry_i": i, "scale": sc, "stop_cost": stop_cost, "m_dd": m_dd, "m_ls": m_ls,
                                   "m_rg": m_rg, "bal_before": bal, "episode_start": bool(ep_start)})
                    if ep_start:
                        eps.append((i, "entered"))
            elif ep_start:
                eps.append((i, "locked" if locked else "paused" if pause > 0 else "same_signal"))
        else:
            if ep_start:
                eps.append((i, "occupied"))
            hold += 1
            take, stop = entry + e_tp, entry - e_sl
            take_hit, stop_hit = h[i] >= take, l[i] <= stop
            if o[i] <= stop:
                stop = o[i]
            elif o[i] >= take:
                take, take_hit, stop_hit = o[i], True, False
            reason, px = None, c[i]
            if stop_hit:
                reason, px = "sl", stop
            elif take_hit:
                reason, px = "tp", take
            elif c[i] - entry >= e_tp:
                reason = "tp"
            elif c[i] - entry <= -e_sl:
                reason = "sl"
            elif hold >= P["max_hold"]:
                reason = "timeout"
            if reason is not None:
                unit = (px - entry) * 100.0 - (e_sp + EXTRA) * 0.01 * 100.0
                rw = unit * scale
                bal += rw
                rewards.append(rw)
                ls = 0 if rw > 0 else ls + 1
                peak = max(peak, bal)
                if rw <= 0 and g["loss_streak_pause_threshold"] is not None and ls >= g["loss_streak_pause_threshold"]:
                    pause = max(pause, int(g["loss_streak_pause_ticks"]))
                if _rolling_bad(rewards, g):
                    pause = max(pause, int(g["rolling_guard_pause_ticks"]))
                trades[-1].update(exit_i=i, reason=reason, unit=unit, pnl=rw, bal_after=bal)
                pos, scale = 0, 1.0
                if stop_out is not None and bal <= stop_out:
                    bal = stop_out
                    trades[-1]["bal_after"] = bal
                    bal_hist.append(bal)
                    stopped = True
                    break
                if g["max_daily_loss_pct"] is not None and bal <= day_start * (1.0 - g["max_daily_loss_pct"]):
                    locked = True
        if pos == 0 and pause > 0:
            pause -= 1
        bal_hist.append(bal)
        prev_sig = sig if has else 0
    if pos and not stopped:
        unit = (c[-1] - entry) * 100.0 - (e_sp + EXTRA) * 0.01 * 100.0
        bal += unit * scale
        if stop_out is not None and bal <= stop_out:  # as simulate_barrier's tail close
            bal, stopped = stop_out, True
        rewards.append(unit * scale)
        trades[-1].update(exit_i=n - 1, reason="data_end", unit=unit, pnl=unit * scale, bal_after=bal)
        bal_hist[-1] = bal
    return {"balance": bal, "trades": trades, "episodes": eps, "rewards": rewards, "bal_hist": bal_hist, "stopped": stopped}


def pf_of(r):
    r = np.asarray(r, float)
    gl = -r[r < 0].sum()
    return float(r[r > 0].sum() / gl) if gl > 0 else float("inf")


def verify(a, P, df_cols, probs, cases):
    """Port vs simulate_barrier: balance, trade count, PF and max drawdown."""
    import barrier_classifier_strategy as bcs
    simulate_barrier = bcs.simulate_barrier
    captured = {}
    orig_summarize = bcs.summarize

    def spy(balance_history, rewards, *args, **kw):  # capture the reference path, then summarize as usual
        captured["bal"], captured["rw"] = list(balance_history), list(rewards)
        return orig_summarize(balance_history, rewards, *args, **kw)
    out = []
    for name, sizing, on, over in cases:
        kw = {k: v for k, v in P.items()}
        kw.update(guard_params(P, on))
        kw.update(over)
        bcs.summarize = spy
        try:
            ref = simulate_barrier(prices=a["close"], atr=a["atr"], probs=probs, hours=df_cols["hour"], weekdays=df_cols["wd"],
                                   dates=a["date"], rsi_values=a["rsi"], highs=a["high"], lows=a["low"], opens=a["open"],
                                   spread_points_values=a["spread"], **kw)
        finally:
            bcs.summarize = orig_summarize
        mine = sim(a, P, sizing, on, init=kw["initial_balance"], stop_out=kw["stop_out_balance"])
        eq = np.asarray(mine["bal_hist"])
        row = {"case": name, "ref_balance": ref["balance"], "port_balance": mine["balance"], "ref_trades": ref["trades"],
               "port_trades": len(mine["trades"]), "ref_pf": ref["profit_factor"], "port_pf": pf_of(mine["rewards"]),
               "ref_maxdd": ref["max_drawdown"], "port_maxdd": float((eq - np.maximum.accumulate(eq)).min())}
        tol = 1e-6  # absolute, as declared
        same_rewards = len(captured["rw"]) == len(mine["rewards"]) and bool(np.all(np.abs(np.subtract(captured["rw"], mine["rewards"])) <= tol))
        same_path = len(captured["bal"]) == len(mine["bal_hist"]) and bool(np.all(np.abs(np.subtract(captured["bal"], mine["bal_hist"])) <= tol))
        row.update(same_reward_sequence=same_rewards, same_balance_path=same_path, ref_stopped=ref.get("stopped_out"),
                   port_stopped=mine["stopped"])
        row["ok"] = (abs(row["ref_balance"] - row["port_balance"]) <= tol and row["ref_trades"] == row["port_trades"]
                     and (abs(row["ref_pf"] - row["port_pf"]) < 1e-6 or row["ref_pf"] == row["port_pf"])
                     and abs(row["ref_maxdd"] - row["port_maxdd"]) <= tol and same_rewards and same_path)
        out.append(row)
    return out


# ---------------- metrics ----------------

def longest_dd_days(eq, when, end):
    """Longest time from a peak to the first recovery to that peak (or to `end` if never recovered); a run of new
    highs is not a drawdown."""
    longest, peak, peak_t, in_dd = 0.0, eq[0], when[0], False
    for k in range(1, len(eq)):
        if eq[k] >= peak:
            if in_dd:
                longest = max(longest, (when[k] - peak_t) / np.timedelta64(1, "D"))
            peak, peak_t, in_dd = eq[k], when[k], False
        else:
            in_dd = True
    if in_dd:
        longest = max(longest, (end - peak_t) / np.timedelta64(1, "D"))
    return longest


def daily_series(res, times, days_all, init):
    t = pd.DataFrame(res["trades"])
    if t.empty:
        return pd.Series(0.0, index=days_all), pd.Series(init, index=days_all)
    t["day"] = times[t["exit_i"].to_numpy()].normalize()
    pnl = t.groupby("day")["pnl"].sum().reindex(days_all, fill_value=0.0)
    eq_end = init + pnl.cumsum()
    eq_prev = eq_end.shift(1).fillna(init)
    return pnl / eq_prev, eq_end


def sharpe(r):
    r = np.asarray(r, float)
    s = r.std(ddof=1)
    return float(r.mean() / s * np.sqrt(252)) if s > 0 else float("nan")


def sortino(r):
    r = np.asarray(r, float)
    dd = np.sqrt(np.mean(np.minimum(r, 0.0) ** 2))
    return float(r.mean() / dd * np.sqrt(252)) if dd > 0 else float("nan")


def metrics(res, times, close, days_all, init, years):
    t = pd.DataFrame(res["trades"])
    eq = np.r_[init, t["bal_after"].to_numpy()] if len(t) else np.array([init])
    peak = np.maximum.accumulate(eq)
    dd_usd, dd_pct = float((eq - peak).min()), float(((eq - peak) / peak).min())
    # longest drawdown duration in calendar days on exit-time realized equity
    tn = times.to_numpy()
    exit_t = np.r_[tn[:1], tn[t["exit_i"].to_numpy()]] if len(t) else tn[:1]
    longest = longest_dd_days(eq, exit_t, tn[-1])
    r, _ = daily_series(res, times, days_all, init)
    net = float(eq[-1] - init)
    ann = (eq[-1] / init) ** (1 / years) - 1 if eq[-1] > 0 else -1.0
    w = r.sort_values().to_numpy()
    k5 = max(1, int(round(0.05 * len(w))))
    streak = mx = 0
    for p in (t["pnl"] if len(t) else []):
        streak = streak + 1 if p <= 0 else 0
        mx = max(mx, streak)
    out = {"trades": int(len(t)), "net_usd": round(net, 2), "pf": round(pf_of(t["pnl"]) if len(t) else float("nan"), 4),
           "win_rate": round(float((t["pnl"] > 0).mean()), 4) if len(t) else None,
           "mean_R": round(float((t["pnl"] / (t["scale"] * t["stop_cost"])).mean()), 4) if len(t) else None,
           "max_dd_usd": round(dd_usd, 2), "max_dd_pct": round(dd_pct, 4), "longest_dd_days": round(longest, 1),
           "sharpe_daily_ann": round(sharpe(r), 3), "sortino_daily_ann": round(sortino(r), 3),
           "calmar": round(ann / -dd_pct, 3) if dd_pct < 0 else None, "ann_return": round(ann, 4),
           "worst_trade_usd": round(float(t["pnl"].min()), 2) if len(t) else None,
           "worst_day_ret": round(float(w[0]), 4), "cvar5_daily_ret": round(float(w[:k5].mean()), 4),
           "max_consec_losses": int(mx), "stopped_out": res["stopped"]}
    if len(t):
        lots = t["scale"].to_numpy()
        notional = lots * 100.0 * close[t["entry_i"].to_numpy()]
        expo = notional / t["bal_before"].to_numpy()
        out.update({"lots_median": round(float(np.median(lots)), 4), "lots_max": round(float(lots.max()), 4),
                    "exposure_median": round(float(np.median(expo)), 2), "exposure_max": round(float(expo.max()), 2),
                    "margin_gt_equity_share_1to100": round(float((notional / LEVERAGE > t["bal_before"]).mean()), 4),
                    "lot_below_0.01_share": round(float((lots < 0.01).mean()), 4),
                    "scaled_down_share": round(float(((t["m_dd"] * t["m_ls"] * t["m_rg"]) < 1).mean()), 4)})
    ep = pd.Series([s for _, s in res["episodes"]]).value_counts().to_dict()
    out["episodes"] = {k: int(v) for k, v in ep.items()}
    out["reentries_not_at_episode_start"] = int(sum(not x["episode_start"] for x in res["trades"]))
    return out, r


def week_boot_sharpe_diff(ra, rb, rng):
    wk = ra.index.to_period("W-SUN")
    weeks = np.unique(wk)
    A = [ra[wk == w].to_numpy() for w in weeks]
    B = [rb[wk == w].to_numpy() for w in weeks]
    d0 = sharpe(ra) - sharpe(rb)
    bs = np.empty(BOOT)
    for b in range(BOOT):
        k = rng.integers(0, len(weeks), len(weeks))
        bs[b] = sharpe(np.concatenate([A[j] for j in k])) - sharpe(np.concatenate([B[j] for j in k]))
    p = float(min(1.0, 2 * min(((bs <= 0).sum() + 1) / (BOOT + 1), ((bs >= 0).sum() + 1) / (BOOT + 1))))  # finite-draw floor
    return {"diff": round(d0, 3), "ci95": [round(float(np.quantile(bs, .025)), 3), round(float(np.quantile(bs, .975)), 3)],
            "p_two_sided": round(p, 4), "weeks": int(len(weeks))}


def holm(ps):
    order = np.argsort(ps)
    adj, run = np.empty(len(ps)), 0.0
    for rank, j in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[j]))
        adj[j] = run
    return adj


def standalone(a, P, idx):
    """Each S episode traded alone (no account): exit, unit net $/lot, stop cost, MAE/MFE in ATR."""
    rows = []
    c, o, h, l, atr = a["close"], a["open"], a["high"], a["low"], a["atr"]
    n = len(c)
    for i in idx:
        sp = float(a["spread"][i]); sp = sp if np.isfinite(sp) and sp > 0 else 30.0
        tp, sl = max(atr[i] * P["tp_atr"], P["min_tp_price"]), max(atr[i] * P["sl_atr"], P["min_sl_price"])
        e = c[i]; take, stop = e + tp, e - sl
        mae = mfe = 0.0
        px, why, j = c[-1], "data_end", n - 1
        for j in range(i + 1, min(n, i + 1 + P["max_hold"])):
            st, tk, th, sh = stop, take, h[j] >= take, l[j] <= stop
            if o[j] <= stop:
                st = o[j]
            elif o[j] >= take:
                tk, th, sh = o[j], True, False
            mae, mfe = min(mae, l[j] - e), max(mfe, h[j] - e)
            if sh:
                px, why = st, "sl"; break
            if th:
                px, why = tk, "tp"; break
            if c[j] - e >= tp:
                px, why = c[j], "tp"; break
            if c[j] - e <= -sl:
                px, why = c[j], "sl"; break
            if j - i >= P["max_hold"]:
                px, why = c[j], "timeout"; break
        cost = (sp + EXTRA) * 0.01 * 100.0
        gross = (px - e) * 100.0
        stop_cost = sl * 100.0 + sp * 0.01 * 100.0
        rows.append({"i": int(i), "exit_j": int(j), "why": why, "gross": gross, "cost": cost, "net": gross - cost,
                     "stop_cost": stop_cost, "R": (gross - cost) / stop_cost, "mae_atr": mae / atr[i], "mfe_atr": mfe / atr[i],
                     "p1": float(a["p1"][i]), "margin": float(a["p1"][i] - a["p2"][i]), "atr": float(atr[i]),
                     "hour": int(a["hour"][i])})
    return pd.DataFrame(rows)


def cluster_mean_ci(x, wk, rng):
    f = pd.DataFrame({"x": x, "w": wk}).dropna()
    g = f.groupby("w")["x"].agg(["sum", "count"]).to_numpy()
    k = rng.integers(0, len(g), size=(BOOT, len(g)))
    bs = g[k, 0].sum(1) / g[k, 1].sum(1)
    return {"n": int(len(f)), "mean": round(float(f["x"].mean()), 4),
            "ci95": [round(float(np.quantile(bs, .025)), 4), round(float(np.quantile(bs, .975)), 4)]}


def spearman_ci(x, y, wk, rng):
    f = pd.DataFrame({"x": x, "y": y, "w": wk}).dropna()
    rho = float(f["x"].rank().corr(f["y"].rank()))
    groups = [g.index.to_numpy() for _, g in f.groupby("w")]
    bs = []
    for _ in range(BOOT):
        k = rng.integers(0, len(groups), len(groups))
        s = f.loc[np.concatenate([groups[j] for j in k])]
        bs.append(s["x"].rank().corr(s["y"].rank()))
    return {"rho": round(rho, 3), "ci95": [round(float(np.nanquantile(bs, .025)), 3), round(float(np.nanquantile(bs, .975)), 3)]}


def load():
    from barrier_final_train import FINAL_PARAMS as P
    from barrier_meta_overlay import load_final_model, split_overlay_data
    _, features, _, _, _, df = split_overlay_data()
    probs = load_final_model().predict_proba(df[features]).astype("float32")
    P = dict(P, extra_cost_points=EXTRA)
    a = arrays(df, probs, P)
    return P, df, probs, a


def arrays(df, probs, P):
    a = {"close": df["CLOSE"].to_numpy(float), "open": df["OPEN"].to_numpy(float), "high": df["HIGH"].to_numpy(float),
         "low": df["LOW"].to_numpy(float), "atr": df["ATR"].to_numpy(float),
         "p1": probs[:, 1].astype(float), "p2": probs[:, 2].astype(float),  # float64 compare, as simulate_barrier
         "spread": df["SPREAD"].to_numpy(float) * COST_MULT, "hour": df["TIME_DT"].dt.hour.to_numpy(),
         "wd": df["TIME_DT"].dt.dayofweek.to_numpy(), "rsi": df["M1_RSI"].to_numpy(float),
         "date": df["TIME_DT"].dt.date.to_numpy()}
    base = ((a["p1"] >= a["p2"]) & (a["p1"] >= P["threshold"]) & np.isin(a["hour"], P["allowed_entry_hours"])
            & np.isin(a["wd"], P["allowed_entry_weekdays"]))
    for lo, hi in P["excluded_rsi_ranges"]:
        base &= ~((a["rsi"] >= lo) & (a["rsi"] <= hi))
    a["base"] = base
    a["base_prev"] = np.r_[False, base[:-1]]
    return a


def main(out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    P, df, probs, a = load()
    cols = {"hour": df["TIME_DT"].dt.hour.to_numpy(dtype=np.int16), "wd": df["TIME_DT"].dt.dayofweek.to_numpy(dtype=np.int8)}
    cases = [("M0_original", "PCT", set(GUARDS), {}),
             ("M1_unit_size", "ONE", set(GUARDS), {"risk_per_trade": None, "initial_balance": 1e9, "stop_out_balance": None}),
             ("M2_no_guards", "PCT", set(), {}),
             ("M3_unit_no_guards", "ONE", set(), {"risk_per_trade": None, "initial_balance": 1e9, "stop_out_balance": None})]
    ver = verify(a, P, cols, probs, cases)
    (out / "verify.json").write_text(json.dumps(ver, indent=1, default=float), encoding="utf-8")
    print(json.dumps(ver, default=float))
    if not all(v["ok"] for v in ver):
        raise SystemExit("port does not reproduce simulate_barrier: stop (pre-declared)")

    times = pd.DatetimeIndex(df["TIME_DT"]).tz_localize(None) if df["TIME_DT"].dt.tz is not None else pd.DatetimeIndex(df["TIME_DT"])
    times_np = times.to_numpy()
    days_all = pd.DatetimeIndex(np.unique(times.normalize()))
    years = (times[-1] - times[0]) / pd.Timedelta(days=365.25)
    S_idx = np.flatnonzero(a["base"] & ~a["base_prev"])
    sa = standalone(a, P, S_idx)
    unit_lot = INIT * RISK / float(np.median(sa["stop_cost"]))

    variants = {}
    for sz in ("LOT", "USD", "PCT"):
        sets = [("none", set())] + [(gname, {gname}) for gname in GUARDS] + [("all", set(GUARDS))] + \
               [(f"all-{gname}", set(GUARDS) - {gname}) for gname in GUARDS]
        for label, on in sets:
            variants[f"{sz}|{label}"] = sim(a, P, sz, on, unit_lot=unit_lot)
    variants["PCT|all|lot_round"] = sim(a, P, "PCT", set(GUARDS), lot_round=True)
    table, rets = {}, {}
    for k, res in variants.items():
        table[k], rets[k] = metrics(res, times, a["close"], days_all, INIT, years)
        print(k, {x: table[k][x] for x in ("trades", "net_usd", "pf", "max_dd_pct", "sharpe_daily_ann", "calmar")}, flush=True)

    # equal realized daily volatility (descriptive): re-simulate the guard-free fixed-lot rule with the lot size that
    # gives the same daily-return SD as USD|none (bisection on the lot; returns are on the re-simulated equity)
    ref_sd = rets["USD|none"].std(ddof=1)
    lo, hi = unit_lot * 0.05, unit_lot * 5
    for _ in range(40):
        mid = (lo + hi) / 2
        r_mid, _ = daily_series(sim(a, P, "LOT", set(), unit_lot=mid), times, days_all, INIT)
        lo, hi = (mid, hi) if r_mid.std(ddof=1) < ref_sd else (lo, mid)
    lot_eq = (lo + hi) / 2
    m_eq, r_eq = metrics(sim(a, P, "LOT", set(), unit_lot=lot_eq), times, a["close"], days_all, INIT, years)
    eqvol = {"target": "daily-return SD of USD|none", "target_sd": round(float(ref_sd), 6), "lot": round(lot_eq, 5),
             "lot_over_unit_lot": round(lot_eq / unit_lot, 3), "achieved_sd": round(float(r_eq.std(ddof=1)), 6),
             "LOT|none_equal_vol": {k: m_eq[k] for k in ("net_usd", "pf", "max_dd_usd", "max_dd_pct", "longest_dd_days",
                                                         "sharpe_daily_ann", "sortino_daily_ann", "calmar", "cvar5_daily_ret")},
             "USD|none": {k: table["USD|none"][k] for k in ("net_usd", "pf", "max_dd_usd", "max_dd_pct", "longest_dd_days",
                                                         "sharpe_daily_ann", "sortino_daily_ann", "calmar", "cvar5_daily_ret")}}

    rng = np.random.default_rng(SEED)
    q = {"Q1_lot_minus_usd_none": week_boot_sharpe_diff(rets["LOT|none"], rets["USD|none"], rng),
         "Q2_pct_minus_usd_none": week_boot_sharpe_diff(rets["PCT|none"], rets["USD|none"], rng),
         "Q3_pct_all_minus_pct_none": week_boot_sharpe_diff(rets["PCT|all"], rets["PCT|none"], rng)}
    adj = holm(np.array([v["p_two_sided"] for v in q.values()]))
    for (k, v), pa in zip(q.items(), adj):
        v["p_holm"] = round(float(pa), 4)
        v["significant"] = bool(pa <= 0.05)
    same_set = [x["entry_i"] for x in variants["LOT|none"]["trades"]] == [x["entry_i"] for x in variants["USD|none"]["trades"]]

    # pre-declared A/B/C/D
    q1, q3 = q["Q1_lot_minus_usd_none"], q["Q3_pct_all_minus_pct_none"]
    sizing_verdict = ("C" if q1["significant"] and q1["diff"] > 0 else
                      "inverse_stop_justified" if q1["significant"] and q1["diff"] < 0 else "D")
    dd_rel = 1 - table["PCT|all"]["max_dd_pct"] / table["PCT|none"]["max_dd_pct"]
    guard_verdict = ("B" if q3["significant"] and q3["diff"] < 0 else
                     "A" if dd_rel >= 0.20 and (q3["ci95"][0] <= 0 <= q3["ci95"][1] or q3["diff"] > 0) else "D")

    # groups in the original run (+ standalone counterfactuals for blocked episodes)
    wk_of = lambda idx: pd.DatetimeIndex(times_np[idx]).to_period("W-SUN").astype(str)
    sa["week"] = wk_of(sa["i"].to_numpy())
    orig = variants["PCT|all"]
    status = dict(orig["episodes"])
    tr = pd.DataFrame(orig["trades"])
    tr["mult"] = tr["m_dd"] * tr["m_ls"] * tr["m_rg"]
    sa["status"] = sa["i"].map(status).fillna("missing")
    sa.loc[sa["i"].isin(tr.loc[(tr["mult"] < 1), "entry_i"]), "status"] = "entered_scaled_down"
    sa.loc[sa["status"] == "entered", "status"] = "entered_full"
    groups = {}
    for s, gdf in sa.groupby("status"):
        groups[s] = {"n": int(len(gdf)), "gross": round(float(gdf["gross"].mean()), 3), "cost": round(float(gdf["cost"].mean()), 3),
                     "net": cluster_mean_ci(gdf["net"], gdf["week"], rng), "R": cluster_mean_ci(gdf["R"], gdf["week"], rng),
                     "mae_atr_median": round(float(gdf["mae_atr"].median()), 3), "mfe_atr_median": round(float(gdf["mfe_atr"].median()), 3),
                     "R_p10": round(float(gdf["R"].quantile(.1)), 3)}
    # guard premise: entered trades of the original run, R of unit outcome, triggered vs not, per guard
    tr["R_unit"] = tr["unit"] / tr["stop_cost"]
    tr["week"] = wk_of(tr["entry_i"].to_numpy())
    premise = {}
    for gname, col in (("DD", "m_dd"), ("LS", "m_ls"), ("RG", "m_rg")):
        f = tr[col] < 1
        premise[gname] = {"n_triggered": int(f.sum()), "R_triggered": cluster_mean_ci(tr.loc[f, "R_unit"], tr.loc[f, "week"], rng) if f.sum() >= 3 else {"n": int(f.sum())},
                          "R_not": cluster_mean_ci(tr.loc[~f, "R_unit"], tr.loc[~f, "week"], rng)}
    # loss-streak premise on the sizing-invariant G0 path: R after >=3 consecutive losses vs otherwise
    g0 = pd.DataFrame(variants["LOT|none"]["trades"])
    lsk = (g0["unit"] <= 0).astype(int)
    streak = lsk.groupby((lsk == 0).cumsum()).cumsum().shift(1).fillna(0)
    g0["R_unit"], g0["week"] = g0["unit"] / g0["stop_cost"], wk_of(g0["entry_i"].to_numpy())
    premise["LS_G0_path_after3losses"] = {"R_after": cluster_mean_ci(g0.loc[streak >= 3, "R_unit"], g0.loc[streak >= 3, "week"], rng) if (streak >= 3).sum() >= 3 else {"n": int((streak >= 3).sum())},
                                          "R_other": cluster_mean_ci(g0.loc[streak < 3, "R_unit"], g0.loc[streak < 3, "week"], rng)}

    # weighting decomposition on the common G0 trade set: PnL = sum w*u; LOT w const, USD w ~ 1/stop_cost
    g0["w_usd"] = INIT * RISK / g0["stop_cost"]
    weighting = {"corr_inv_stop_vs_unit_net": round(float(np.corrcoef(1 / g0["stop_cost"], g0["unit"])[0, 1]), 4),
                 "corr_stop_cost_vs_R": round(float(np.corrcoef(g0["stop_cost"], g0["R_unit"])[0, 1]), 4),
                 "per_trade_sharpe_unit": round(float(g0["unit"].mean() / g0["unit"].std(ddof=1)), 4),
                 "per_trade_sharpe_R": round(float(g0["R_unit"].mean() / g0["R_unit"].std(ddof=1)), 4)}
    sa_g0 = sa.set_index("i").loc[g0["entry_i"]]
    weighting["per_trade_sharpe_gross_unit"] = round(float(sa_g0["gross"].mean() / sa_g0["gross"].std(ddof=1)), 4)
    gR = sa_g0["gross"] / sa_g0["stop_cost"]
    weighting["per_trade_sharpe_gross_R"] = round(float(gR.mean() / gR.std(ddof=1)), 4)
    weighting["cost_R_mean_by_stop_tercile"] = [round(float(x), 4) for x in
                                                (sa_g0["cost"] / sa_g0["stop_cost"]).groupby(pd.qcut(sa_g0["stop_cost"], 3, labels=False)).mean()]

    # signal strength (section 4)
    sig = {}
    for xname in ("p1", "margin"):
        sig[xname] = {y: spearman_ci(sa[xname], sa[y], sa["week"], rng) for y in ("net", "R", "mae_atr", "mfe_atr", "cost", "gross")}
    terc = pd.qcut(sa["p1"], 3, labels=["low", "mid", "high"])
    sig["p1_tercile"] = {str(k): {"p1_range": [round(float(g["p1"].min()), 4), round(float(g["p1"].max()), 4)],
                                  "net": cluster_mean_ci(g["net"], g["week"], rng), "R": cluster_mean_ci(g["R"], g["week"], rng),
                                  "R_sd": round(float(g["R"].std()), 3), "mae_atr_median": round(float(g["mae_atr"].median()), 3),
                                  "mfe_atr_median": round(float(g["mfe_atr"].median()), 3), "cost": round(float(g["cost"].mean()), 3)}
                         for k, g in sa.groupby(terc, observed=True)}
    roll = sa["hour"].isin([23, 0, 1])
    atr_t = pd.qcut(sa["atr"], 3, labels=False)
    sig["by_state_spearman_p1_R"] = {"rollover": spearman_ci(sa.loc[roll, "p1"], sa.loc[roll, "R"], sa.loc[roll, "week"], rng),
                                    "non_rollover": spearman_ci(sa.loc[~roll, "p1"], sa.loc[~roll, "R"], sa.loc[~roll, "week"], rng)}
    for t_ in range(3):
        m_ = atr_t == t_
        if m_.sum() >= 15:
            sig["by_state_spearman_p1_R"][f"atr_tercile_{t_}"] = spearman_ci(sa.loc[m_, "p1"], sa.loc[m_, "R"], sa.loc[m_, "week"], rng)

    res = {"period": [str(times[0]), str(times[-1])], "years": round(float(years), 4), "trading_days": int(len(days_all)),
           "S_episodes": int(len(S_idx)), "unit_lot": round(unit_lot, 5), "verify_ok": True,
           "variants": table, "equal_vol_scaled": eqvol, "primary_tests": q, "same_trade_set_LOT_USD_none": same_set,
           "verdicts": {"sizing_inverse_stop_vs_fixed_lot": sizing_verdict, "guard_package": guard_verdict,
                        "guard_maxdd_rel_reduction": round(float(dd_rel), 4)},
           "groups_original_run": groups, "guard_premise": premise, "weighting": weighting, "signal_strength": sig}
    (out / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    sa.to_csv(out / "episodes_standalone.csv", index=False)
    tr.to_csv(out / "trades_original.csv", index=False)
    print(json.dumps({k: res[k] for k in ("primary_tests", "verdicts", "same_trade_set_LOT_USD_none")}, indent=1))


def selftest():
    """Synthetic data: port vs simulate_barrier across random guard sets and sizings; standalone vs barrier_exits."""
    from barrier_final_train import FINAL_PARAMS
    from barrier_classifier_strategy import simulate_barrier
    from alpha_ladder_v1 import barrier_exits
    rng = np.random.default_rng(1)
    n = 6000
    t = pd.date_range("2025-01-06", periods=n, freq="min")
    ret = rng.normal(0, 0.4, n)
    c = 2000 + np.cumsum(ret)
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.05, n)
    h = np.maximum(o, c) + rng.exponential(0.3, n)
    l = np.minimum(o, c) - rng.exponential(0.3, n)
    probs = np.zeros((n, 3), dtype="float32")
    probs[:, 1] = rng.uniform(0.3, 0.7, n)
    probs[:, 2] = rng.uniform(0.0, 1 - probs[:, 1])
    probs[:, 0] = 1 - probs[:, 1] - probs[:, 2]
    df = pd.DataFrame({"TIME_DT": t, "CLOSE": c, "OPEN": o, "HIGH": h, "LOW": l, "ATR": rng.uniform(0.3, 2.0, n),
                       "SPREAD": rng.choice([0.0, 20.0, 30.0, 45.0], n), "M1_RSI": rng.uniform(0, 100, n)})
    P = dict(FINAL_PARAMS, extra_cost_points=EXTRA, allowed_entry_hours=list(range(24)), allowed_entry_weekdays=list(range(7)),
             max_hold=60)
    a = arrays(df, probs, P)
    cols = {"hour": df["TIME_DT"].dt.hour.to_numpy(dtype=np.int16), "wd": df["TIME_DT"].dt.dayofweek.to_numpy(dtype=np.int8)}
    cases = []
    for k in range(12):
        on = {gname for gname in GUARDS if rng.random() < 0.5}
        one = k % 3 == 0
        over = {"risk_per_trade": None, "initial_balance": 1e9, "stop_out_balance": None} if one else {}
        cases.append((f"rand{k}", "ONE" if one else "PCT", on, over))
    cases.append(("tight_guards", "PCT", set(GUARDS), {"max_daily_loss_pct": 0.01, "loss_streak_threshold": 1,
                                                       "loss_streak_pause_threshold": 2, "rolling_guard_min_trades": 3}))
    # guard_params reads P, so pass tight values through P for the port as well
    ok = True
    for name, sz, on, over in cases:
        Pc = dict(P, **{k: v for k, v in over.items() if k in P and k not in ("risk_per_trade", "initial_balance", "stop_out_balance")})
        v = verify(a, Pc, cols, probs, [(name, sz, on, {k: v for k, v in over.items() if k in ("risk_per_trade", "initial_balance", "stop_out_balance")})])[0]
        print(v["case"], v["ok"], v["ref_trades"], round(v["ref_balance"], 4), round(v["port_balance"], 4))
        ok &= v["ok"]
    idx = np.flatnonzero(a["base"] & ~a["base_prev"])[:200]
    sa = standalone(a, P, idx)
    g, _ = barrier_exits(idx, a["open"], a["high"], a["low"], a["close"], a["atr"], P)
    same = np.allclose(sa["gross"].to_numpy(), g * 100.0)
    print("standalone vs barrier_exits", same, len(idx))
    ok &= same
    # USD / LOT sizing sanity: scale linear in PnL, same trade set when no guards
    r1, r2 = sim(a, P, "USD", set(), stop_out=None), sim(a, P, "LOT", set(), unit_lot=0.1, stop_out=None)
    same_set = [x["entry_i"] for x in r1["trades"]] == [x["entry_i"] for x in r2["trades"]]
    lin = np.allclose([x["pnl"] for x in r2["trades"]], [x["unit"] * 0.1 for x in r2["trades"]])
    print("same trade set", same_set, "LOT linear", lin)
    ok &= same_set and lin
    assert holm(np.array([0.01, 0.04, 0.03])).round(4).tolist() == [0.03, 0.06, 0.06]
    # drawdown duration: a run of new highs is not a drawdown; a dip and recovery counts from the peak
    d = np.array(["2025-01-01", "2025-01-11", "2025-01-21", "2025-01-31"], dtype="datetime64[ns]")
    assert longest_dd_days(np.array([1000., 1010, 1020, 1030]), d, d[-1]) == 0.0
    assert longest_dd_days(np.array([1000., 990, 995, 1001]), d, d[-1]) == 30.0
    assert longest_dd_days(np.array([1000., 1010, 990, 1005]), d, np.datetime64("2025-02-10")) == 30.0
    # tail close past the stop-out line: port and simulate_barrier both clamp to the line
    tail = {k: (v[-3:] if isinstance(v, np.ndarray) else v) for k, v in a.items()}
    tail["base"], tail["base_prev"] = np.array([True, False, False]), np.array([False, False, False])
    tail["p1"], tail["p2"] = np.array([0.9, 0.1, 0.1]), np.array([0.05, 0.1, 0.1])
    tail["high"], tail["low"] = tail["close"] + 0.01, tail["close"] - 0.01
    tail["close"] = np.array([2000.0, 1999.0, 1960.0]); tail["open"] = tail["close"].copy()
    tail["high"], tail["low"] = tail["close"] + 0.01, tail["close"] - 0.01
    tail["atr"] = np.array([100.0, 100.0, 100.0])  # stop far away: the position is still open at the data end
    cols_t = {"hour": tail["hour"].astype(np.int16), "wd": tail["wd"].astype(np.int8)}
    vt = verify(tail, P, cols_t, np.c_[1 - tail["p1"] - tail["p2"], tail["p1"], tail["p2"]].astype("float32"),
                [("tail_stopout", "ONE", set(), {"risk_per_trade": None, "initial_balance": 1.0, "stop_out_balance": 0.0})])[0]
    print("tail stop-out", vt["ok"], vt["ref_balance"], vt["port_balance"])
    ok &= vt["ok"] and vt["port_balance"] == 0.0
    print("selftest", "OK" if ok else "FAIL")
    if not ok:
        raise SystemExit(1)



def folds(out_dir):
    """Post-hoc descriptive (added after the main run, AGENTS.md s14 fold reporting): per-quarter net, PF, Sharpe and
    guard activity for the key variants. No test, no verdict."""
    P, df, probs, a = load()
    times = pd.DatetimeIndex(df["TIME_DT"]).tz_localize(None) if df["TIME_DT"].dt.tz is not None else pd.DatetimeIndex(df["TIME_DT"])
    days_all = pd.DatetimeIndex(np.unique(times.normalize()))
    S_idx = np.flatnonzero(a["base"] & ~a["base_prev"])
    unit_lot = INIT * RISK / float(np.median(standalone(a, P, S_idx)["stop_cost"]))
    out, daily = {}, {}
    for k, (sz, on) in {"LOT|none": ("LOT", set()), "USD|none": ("USD", set()), "PCT|none": ("PCT", set()),
                        "PCT|all": ("PCT", set(GUARDS)), "PCT|RG": ("PCT", {"RG"})}.items():
        res = sim(a, P, sz, on, unit_lot=unit_lot)
        r, _ = daily_series(res, times, days_all, INIT)
        daily[k] = r
        t = pd.DataFrame(res["trades"])
        t["q"] = times[t["exit_i"].to_numpy()].to_period("Q").astype(str)
        t["down"] = (t["m_dd"] * t["m_ls"] * t["m_rg"]) < 1
        rq = r.groupby(r.index.to_period("Q").astype(str))
        out[k] = {q: {"trades": int(len(g)), "net_usd": round(float(g["pnl"].sum()), 2), "pf": round(pf_of(g["pnl"]), 3),
                      "scaled_down_share": round(float(g["down"].mean()), 3), "mean_unit_R": round(float((g["unit"] / g["stop_cost"]).mean()), 4),
                      "sharpe": round(sharpe(rq.get_group(q)), 2)} for q, g in t.groupby("q")}
    keep = daily["LOT|none"].index.to_period("Q").astype(str) != "2026Q1"
    rng = np.random.default_rng(SEED)
    out["excl_2026Q1"] = {"Q1_lot_minus_usd_none": week_boot_sharpe_diff(daily["LOT|none"][keep], daily["USD|none"][keep], rng),
                          "Q3_pct_all_minus_pct_none": week_boot_sharpe_diff(daily["PCT|all"][keep], daily["PCT|none"][keep], rng),
                          "sharpe": {k: round(sharpe(v[keep]), 3) for k, v in daily.items()}}
    Path(out_dir, "folds_posthoc.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in out.items():
        print(k)
        for q, x in v.items():
            print("  ", q, x)


if __name__ == "__main__":
    {"selftest": lambda: selftest(), "folds": lambda: folds(sys.argv[2])}.get(sys.argv[1], lambda: main(sys.argv[1]))()
