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
    return math.floor(min(raw, MAX_LOT) / step + 1e-9) * step


def simulate(t, balance0, risk, rg_mult, sizing, rule, step, fixed_lot=None):
    bal, closed, last_loss_exit, rows = balance0, [], None, []
    day_pnl = {}
    for x in t.itertuples():
        stop_cost = x.sl_distance * 100.0 + x.spread_points
        rg_on = False
        recent = closed[-30:]
        if len(recent) >= 18:
            gw = sum(p for p in recent if p > 0); gl = -sum(p for p in recent if p < 0)
            rg_on = gl > 0 and gw / gl < 1.15
        mult = x.risk_mult * (rg_mult if rg_on else 1.0)
        if last_loss_exit is not None and (x.bar_time - last_loss_exit).total_seconds() < 7200:
            mult = min(mult, 1.0)
        day = x.bar_time.astimezone(ATHENS).date()
        locked = day_pnl.get(day, 0.0) <= -bal * 0.05
        base = balance0 if sizing == "equal_risk" else bal
        raw = base * risk * mult / stop_cost
        lot = fixed_lot if sizing == "fixed" else lot_for(raw, rule, step)
        if locked:
            status = "daily_lock"
        elif lot is None:
            status = "skipped_min_lot"
        else:
            status = "taken"
        pnl = 0.0
        if status == "taken":
            pnl = x.r * lot * x.sl_distance * 100.0  # replay r = price move / SL distance (entry at ask)
            bal += pnl; closed.append(pnl)
            xd = x.exit_time.astimezone(ATHENS).date()
            day_pnl[xd] = day_pnl.get(xd, 0.0) + pnl
            if pnl < 0:
                last_loss_exit = x.exit_time
        intended = base * risk * mult
        rows.append((status, rg_on, mult, risk * mult, pnl, bal, (lot or 0) * stop_cost / intended if lot else np.nan))
    return pd.DataFrame(rows, columns=["status", "rg_on", "mult", "eff_risk", "pnl", "bal", "real_over_intended"])


def metrics(t, s, balance0):
    taken = s.status == "taken"
    bal = s.bal.to_numpy()
    peak = np.maximum.accumulate(np.r_[balance0, bal])
    dd = float(((peak[1:] - bal) / peak[1:]).max())
    daily = s.assign(d=t.exit_time.dt.tz_convert(ATHENS).dt.date).groupby("d").pnl.sum()
    days = pd.Series(0.0, index=sorted(set(t.exit_time.dt.tz_convert(ATHENS).dt.date)))
    days.update(daily)
    ret = days / balance0
    sharpe = float(ret.mean() / ret.std() * math.sqrt(252)) if ret.std() > 0 else float("nan")
    r = s.real_over_intended[taken]
    return {"taken": int(taken.sum()), "skipped_min_lot": int((s.status == "skipped_min_lot").sum()),
            "daily_lock": int((s.status == "daily_lock").sum()), "pnl_pct": round(100 * (bal[-1] / balance0 - 1), 2),
            "max_dd_pct": round(100 * dd, 2), "sharpe_daily_ann": round(sharpe, 3),
            "real_risk_max_x": round(float(r.max()), 3) if len(r) else None,
            "trades_over_limit_pct": round(100 * float((r > 1.5 + 1e-9).mean()), 1) if len(r) else None,
            "trades_above_intended_pct": round(100 * float((r > 1 + 1e-9).mean()), 1) if len(r) else None}


def block_ci(r, weeks, seed=20261218, n=2000):
    rng = np.random.default_rng(seed); u = np.unique(weeks)
    idx = {w: np.flatnonzero(weeks == w) for w in u}
    means = [np.mean(np.concatenate([r[idx[w]] for w in rng.choice(u, len(u))])) for _ in range(n)]
    return [round(float(np.percentile(means, 2.5)), 3), round(float(np.percentile(means, 97.5)), 3)]


def main():
    t = pd.read_csv(SRC)
    t["bar_time"] = pd.to_datetime(t.bar_time, utc=True); t["exit_time"] = pd.to_datetime(t.exit_time, utc=True)
    med_stop = float(np.median(t.sl_distance * 100 + t.spread_points))
    out, grid = {"source": SRC, "n_trades": len(t), "median_stop_cost_usd_per_lot": round(med_stop, 2)}, []
    for bal0, risk, rg, sizing, rule, step in itertools.product((500, 1000, 1781, 2500, 5000, 10000), (0.005, 0.01, 0.02),
                                                              (1.0, 0.75, 0.5), ("pct", "equal_risk", "fixed"),
                                                              ("current", "skip_below_min", "ideal_fractional", "roundup_always"),
                                                              (0.001, 0.01)):
        if sizing == "fixed" and (rule != "current" or step != 0.001):
            continue  # one fixed-lot row per (balance, risk, RG): lot = max(0.01, round(bal*risk/median stop, 0.01))
        fixed = max(MIN_LOT, round(bal0 * risk / med_stop, 2)) if sizing == "fixed" else None
        s = simulate(t, bal0, risk, rg, sizing, rule, step, fixed)
        grid.append({"balance": bal0, "risk": risk, "rg_mult": rg, "sizing": sizing, "lot_rule": rule, "step": step,
                     "fixed_lot": fixed, **metrics(t, s, bal0)})
    pd.DataFrame(grid).to_csv(HERE / "grid.csv", index=False)
    # C1: effective-risk distribution under the current production configuration
    prod = simulate(t, 1781, 0.005, 0.5, "pct", "current", 0.001)
    out["C1_production_eff_risk_share_pct"] = (prod.eff_risk.round(5).value_counts(normalize=True) * 100).round(1).to_dict()
    out["C1_rg_on_share_pct"] = round(100 * float(prod.rg_on.mean()), 1)
    out["C1_status_counts"] = prod.status.value_counts().to_dict()
    # C3: expectancy of trades skipped for min lot vs taken (production config), weekly block bootstrap
    weeks = t.bar_time.dt.strftime("%G-%V").to_numpy(); r = t.r.to_numpy()
    for name, m in (("skipped_min_lot", prod.status == "skipped_min_lot"), ("taken", prod.status == "taken")):
        m = m.to_numpy()
        out[f"C3_{name}"] = {"n": int(m.sum()), "mean_r": round(float(r[m].mean()), 3) if m.any() else None,
                             "ci95_week_block": block_ci(r[m], weeks[m]) if m.sum() > 5 else None,
                             "win_rate": round(float((r[m] > 0).mean()), 3) if m.any() else None,
                             "median_sl": round(float(t.sl_distance[m].median()), 2) if m.any() else None}
    g = pd.DataFrame(grid)
    key = (g.sizing == "pct") & (g.step == 0.001)
    out["C2_current_vs_ideal"] = g[key & g.lot_rule.isin(["current", "ideal_fractional"]) & (g.risk == 0.005)].pivot_table(
        index=["balance", "rg_mult"], columns="lot_rule", values=["taken", "pnl_pct", "max_dd_pct", "sharpe_daily_ann"]).round(2).to_string()
    out["C4_skip_by_balance"] = g[key & (g.lot_rule == "current") & (g.rg_mult == 0.5)].pivot_table(
        index="balance", columns="risk", values="skipped_min_lot").to_string()
    (HERE / "result.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if not k.startswith("C2") and not k.startswith("C4")}, indent=1, ensure_ascii=False))
    print(out["C2_current_vs_ideal"]); print(out["C4_skip_by_balance"])


if __name__ == "__main__":
    main()
