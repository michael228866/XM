"""T-041: offline ablation of gemini sizing, RG multiplier, min-lot/step rules and account size (development evidence).

Input: T-009 strict replay trades (2026-05-18..12-11, 537 trades: bar_time, sl_distance, spread_points, r, risk_mult=meta
multiplier, exit_time). That period's outcomes were already viewed (T-009/T-031): development only, not forward evidence.
Approximation (stated): the replay's trade sequence is kept; a skipped trade does not free the slot or change cooldown.
Rules reproduced from gemini.py: stop_cost = sl*100 + spread_points; budget = balance*RISK*meta*RG (capped at x1.0 for
120 min after a loss); RG = x mult when the last 30 closed trades (>=18) have PF < 1.15 (USD PnL, taken trades only);
daily loss lock at -5% of balance per broker-server day; min lot 0.01, max 50.
No configuration is selected; every row is reported. Run: .venv\\Scripts\\python.exe -B research_evidence\\sizing_minlot_ablation_v1\\ablation.py
"""
import itertools, json, math, sys
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
SRC = "forward_reports/20261217_130439_t009_replay_v1_strict/trades.csv"
ATHENS = ZoneInfo("Europe/Athens")
MIN_LOT, MAX_LOT = 0.01, 50.0


def lot_for(raw, rule, step):
    if rule == "ideal_fractional":
        return raw
    if raw < MIN_LOT:
        if rule == "current":  # gemini.normalize_lot
            return MIN_LOT if raw * 1.5 >= MIN_LOT else None
        if rule == "skip_below_min":
            return None
        if rule == "roundup_always":  # diagnostic only: breaks the risk limit by construction
            return MIN_LOT
    return round(math.floor(min(raw, MAX_LOT) / step) * step, 3)  # as gemini.normalize_lot: no epsilon


def simulate(t, balance0, risk, rg_mult, sizing, rule, step, fixed_lot=None, meta="current"):
    """Event order (review r1): a trade's PnL is booked at its exit_time, before any later decision.
    Decision time = bar_time + 1 min (replay enters at the next bar's open). Times are the broker server clock.
    meta="current": gemini.USE_META_OVERLAY is False, so meta = 1; meta="v1": the replay's 1/1.45/1.65."""
    bal, closed, pending, rows, day_pnl = balance0, [], [], [], {}
    last_exit = None  # (exit_time, pnl) of the last closed trade

    def settle(until):
        nonlocal bal, last_exit
        pending.sort(key=lambda p: p[0])
        while pending and pending[0][0] < until:  # an exit in the decision minute is not yet visible (r2)
            when, pnl = pending.pop(0)
            bal += pnl; closed.append(pnl); last_exit = (when, pnl)
            day = when.tz_localize(None).date()
            day_pnl[day] = day_pnl.get(day, 0.0) + pnl

    for x in t.itertuples():
        decision = x.bar_time + pd.Timedelta(minutes=1)
        settle(decision)
        stop_cost = x.sl_distance * 100.0 + x.spread_points
        recent = closed[-30:]
        rg_on = False
        if len(recent) >= 18:
            gw = sum(p for p in recent if p > 0); gl = -sum(p for p in recent if p < 0)
            rg_on = gl > 0 and gw / gl < 1.15
        mult = (x.risk_mult if meta == "v1" else 1.0) * (rg_mult if rg_on else 1.0)
        if last_exit is not None and last_exit[1] < 0 and (decision - last_exit[0]).total_seconds() < 7200:
            mult = min(mult, 1.0)  # gemini: only while the last closed trade is a loss, within 120 min
        locked = day_pnl.get(decision.tz_localize(None).date(), 0.0) <= -bal * 0.05  # realized only
        base = balance0 if sizing == "equal_risk" else bal
        raw = base * risk * mult / stop_cost
        lot = fixed_lot if sizing == "fixed" else lot_for(raw, rule, step)
        status = "daily_lock" if locked else ("skipped_min_lot" if lot is None else "taken")
        pnl = 0.0
        if status == "taken":
            pnl = x.r * lot * x.sl_distance * 100.0  # replay r = price move / SL distance (entry at ask)
            pending.append((x.exit_time, pnl))
        intended = base * risk * mult
        rows.append((status, rg_on, mult, risk * mult, pnl, x.exit_time, (lot or 0) * stop_cost / intended if lot else np.nan))
    settle(pd.Timestamp.max.tz_localize("UTC"))
    s = pd.DataFrame(rows, columns=["status", "rg_on", "mult", "eff_risk", "pnl", "exit_time", "real_over_intended"])
    return s, bal


def metrics(t, sim, balance0):
    s, final = sim
    taken = s.status == "taken"
    ev = s[taken].sort_values("exit_time")
    bal = balance0 + ev.pnl.cumsum().to_numpy()
    peak = np.maximum.accumulate(np.r_[balance0, bal])
    dd = float(((peak[1:] - bal) / peak[1:]).max()) if len(bal) else 0.0
    # every weekday of the window (zero-trade days included), PnL by exit server day / initial balance
    days = pd.bdate_range(t.bar_time.min().tz_localize(None).normalize(), t.exit_time.max().tz_localize(None).normalize())
    daily = ev.groupby(ev.exit_time.dt.tz_localize(None).dt.normalize()).pnl.sum().reindex(days, fill_value=0.0)
    ret = daily / balance0
    sharpe = float(ret.mean() / ret.std() * math.sqrt(252)) if ret.std() > 0 else float("nan")
    r = s.real_over_intended[taken]
    return {"taken": int(taken.sum()), "skipped_min_lot": int((s.status == "skipped_min_lot").sum()),
            "daily_lock": int((s.status == "daily_lock").sum()), "pnl_pct": round(100 * (final / balance0 - 1), 2),
            "max_dd_pct": round(100 * dd, 2), "sharpe_weekday_ann": round(sharpe, 3),
            "real_risk_max_x": round(float(r.max()), 3) if len(r) else None,
            "trades_over_limit_pct": round(100 * float((r > 1.5 + 1e-9).mean()), 1) if len(r) else None,
            "trades_above_intended_pct": round(100 * float((r > 1 + 1e-9).mean()), 1) if len(r) else None}


def diff_ci(r, weeks, a, b, seed=20261218, n=2000):
    """Week-block bootstrap CI of mean(r[a]) - mean(r[b]) (review r1: compare the groups directly)."""
    rng = np.random.default_rng(seed); u = np.unique(weeks)
    idx = {w: np.flatnonzero(weeks == w) for w in u}
    out = []
    for _ in range(n):
        k = np.concatenate([idx[w] for w in rng.choice(u, len(u))])
        if a[k].any() and b[k].any():
            out.append(r[k][a[k]].mean() - r[k][b[k]].mean())
    return [round(float(np.percentile(out, 2.5)), 3), round(float(np.percentile(out, 97.5)), 3)]


def block_ci(r, weeks, seed=20261218, n=2000):
    rng = np.random.default_rng(seed); u = np.unique(weeks)
    idx = {w: np.flatnonzero(weeks == w) for w in u}
    means = [np.mean(np.concatenate([r[idx[w]] for w in rng.choice(u, len(u))])) for _ in range(n)]
    return [round(float(np.percentile(means, 2.5)), 3), round(float(np.percentile(means, 97.5)), 3)]


def main():
    t = pd.read_csv(SRC)
    t["bar_time"] = pd.to_datetime(t.bar_time, utc=True); t["exit_time"] = pd.to_datetime(t.exit_time, utc=True)
    med_stop = float(np.median(t.sl_distance * 100 + t.spread_points))
    out, grid = {"source": SRC, "n_trades": len(t), "median_stop_cost_usd_per_lot": round(med_stop, 2),
                 "notes": ["r2: exits booked at exit_time; post-loss cap only while the last closed trade is a loss; "
                           "meta=current (USE_META_OVERLAY False -> 1) is primary, meta=v1 is the T-009-era counterfactual",
                           "fixed lot = max(0.01, round(balance*risk / median stop cost of the whole sample, 0.01)); "
                           "one fixed-lot row per (balance, risk, RG, meta); its lot does not follow RG",
                           "daily loss lock uses realized PnL only (live also counts floating PnL)",
                           "Sharpe: every weekday of the window, zero-trade days included, PnL / initial balance"]}, []
    for meta, bal0, risk, rg, sizing, rule, step in itertools.product(
            ("current", "v1"), (500, 1000, 1781, 2500, 5000, 10000), (0.005, 0.01, 0.02), (1.0, 0.75, 0.5),
            ("pct", "equal_risk", "fixed"), ("current", "skip_below_min", "ideal_fractional", "roundup_always"), (0.001, 0.01)):
        if sizing == "fixed" and (rule != "current" or step != 0.001):
            continue
        fixed = max(MIN_LOT, round(bal0 * risk / med_stop, 2)) if sizing == "fixed" else None
        grid.append({"meta": meta, "balance": bal0, "risk": risk, "rg_mult": rg, "sizing": sizing, "lot_rule": rule,
                     "step": step, "fixed_lot": fixed, **metrics(t, simulate(t, bal0, risk, rg, sizing, rule, step, fixed, meta), bal0)})
    g = pd.DataFrame(grid); g.to_csv(HERE / "grid.csv", index=False)
    weeks = t.bar_time.dt.strftime("%G-%V").to_numpy(); r = t.r.to_numpy()
    for meta in ("current", "v1"):
        s, _ = simulate(t, 1781, 0.005, 0.5, "pct", "current", 0.001, meta=meta)
        o = {"eff_risk_share_pct": (s.eff_risk.round(5).value_counts(normalize=True) * 100).round(1).to_dict(),
             "rg_on_rows_pct": round(100 * float(s.rg_on.mean()), 1), "status_counts": s.status.value_counts().to_dict(),
             "skip_pct_by_rg": s.groupby("rg_on").status.apply(lambda x: round(100 * float((x == "skipped_min_lot").mean()), 1)).to_dict()}
        sk, tk = (s.status == "skipped_min_lot").to_numpy(), (s.status == "taken").to_numpy()
        for name, m in (("skipped_min_lot", sk), ("taken", tk)):
            o[name] = {"n": int(m.sum()), "mean_r": round(float(r[m].mean()), 3) if m.any() else None,
                       "ci95_week_block": block_ci(r[m], weeks[m]) if m.sum() > 5 else None,
                       "win_rate": round(float((r[m] > 0).mean()), 3) if m.any() else None,
                       "median_sl": round(float(t.sl_distance[m].median()), 2) if m.any() else None}
        o["mean_r_diff_skipped_minus_taken_ci95"] = diff_ci(r, weeks, sk, tk) if sk.sum() > 5 else None
        out[f"C1_C3_meta_{meta}"] = o
        key = (g.meta == meta) & (g.sizing == "pct") & (g.step == 0.001) & (g.risk == 0.005)
        out[f"C2_meta_{meta}"] = g[key & g.lot_rule.isin(["current", "ideal_fractional"])].pivot_table(
            index=["balance", "rg_mult"], columns="lot_rule",
            values=["taken", "pnl_pct", "max_dd_pct", "sharpe_weekday_ann"]).round(2).to_string()
        out[f"C4_meta_{meta}"] = g[(g.meta == meta) & (g.sizing == "pct") & (g.step == 0.001) & (g.lot_rule == "current")
                                   & (g.rg_mult == 0.5)].pivot_table(index="balance", columns="risk", values="skipped_min_lot").to_string()
    (HERE / "result.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in out.items():
        print(k, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))


if __name__ == "__main__":
    main()
