"""E-0xx experiment module for H-025 (intraday momentum): on a GOLD# server day, does the sign of the early-session
return (01:00 open -> 16:30 open) predict the sign of the late-session return (16:31 open -> 22:50 open, flat before
the rollover; on early-close days the position runs to the next session and longs pay swap)? One fixed rule, no search. Times are the MT5 server clock.

Cost: bars are bid. Long buys at ask (entry bar open + SPREAD x 0.01 x k), sells at bid; short sells at bid, buys back
at ask (exit bar SPREAD). One spread per round trip, plus 0.085 USD/oz. k = 1.21 (E-014 Q3 tick/bar).

Run only through research_run_v1.py after preregistration and reviews. Self-test on synthetic data only:
    python -B exp_intraday_momentum_v1.py selftest
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from exp_h012_v1 import load_csv

ROOT = Path(__file__).resolve().parent
SPEC_DEFAULT = {
    "csv": "GOLD#_M1_201401020000_202605082357.csv", "csv_until": "2024-01-10",
    "raw_m1": "training_runs/20261218T085516Z_gold_long_train_v2/raw_bars/M1.csv.gz", "raw_from": "2024-01-10",
    "raw_m1_sha256": "d6872c8987881f8833bc4b360479fa31e08d06f92de6fcc0668b2b5ab52b7e3e",  # v2 manifest; data end 2026-12-15 23:58
    "start": "2019-01-01", "end": "2026-12-12", "read_until": "2026-12-16", "protection_floor": "2026-12-21",
    "split": "2023-01-01", "t_open": "01:00", "t_signal": "16:30", "t_entry": "16:31", "t_exit": "22:50",
    "t_us_hour": "15:20", "tolerance_min": 5, "k": 1.21, "extra_cost": 0.085, "stress": [1.5, 2.0],
    "swap_long_bp": 74.84 * 0.01 / 4449.02 * 1e4,  # T-026/T-044: long pays ~1.682 bp of price per server night
    "csv_sha256": "6cd87c0c4518bc8e2ae090cef0a750fc90711e31b9d838cf9a27337cb58c49eb", "stitch_max_open_diff": 0.01,
    "min_days": 1000, "bootstrap_draws": 5000, "seed": 20261219, "trials_declared": 1,
}


# ---------------------------------------------------------------- data

def load_raw(path, start, end, pinned_sha256):
    """The v2 run's M1 file, hash-checked before parsing so only its known content (ends 2026-12-15) is ever read."""
    if sha256(path) != pinned_sha256:
        raise SystemExit(f"{path} does not match the v2 manifest SHA-256")
    f = pd.read_csv(path, usecols=["TIME_DT", "OPEN", "HIGH", "LOW", "CLOSE", "SPREAD"])
    f["TIME_DT"] = pd.to_datetime(f["TIME_DT"]).dt.tz_localize(None)  # UTC tag, server-clock values
    return f[(f["TIME_DT"] >= pd.Timestamp(start)) & (f["TIME_DT"] < pd.Timestamp(end))].reset_index(drop=True)


def stitch(a, b, cut, max_diff):
    """a before cut, b from cut on: each minute from exactly one source. The overlap (b's first 20 days, also in a)
    must agree to max_diff on OPEN, and every minute must be unique, else abort."""
    cut = pd.Timestamp(cut)
    both = a[a["TIME_DT"] >= cut].merge(b[b["TIME_DT"] < cut + pd.Timedelta(days=20)], on="TIME_DT", suffixes=("_a", "_b"))
    check = {"overlap_rows": int(len(both)),
             "max_abs_open_diff": float((both["OPEN_a"] - both["OPEN_b"]).abs().max()) if len(both) else None}
    if not len(both) or check["max_abs_open_diff"] > max_diff:
        raise SystemExit(f"stitch overlap check failed: {check}")
    bars = pd.concat([a[a["TIME_DT"] < cut], b[b["TIME_DT"] >= cut]], ignore_index=True)
    bars = bars.sort_values("TIME_DT").reset_index(drop=True)
    if not bars["TIME_DT"].is_unique:
        raise SystemExit("duplicate minutes after stitching")
    return bars, check


# ---------------------------------------------------------------- days

def bar_at(bars, when, tol):
    """Index of the first bar opening in [when, when + tol]; -1 when none."""
    t = bars["TIME_DT"].to_numpy("datetime64[ns]")
    w = np.asarray(when, "datetime64[ns]")
    i = np.searchsorted(t, w)
    ii = np.minimum(i, len(t) - 1)
    return np.where((i < len(t)) & ((t[ii] - w) <= np.timedelta64(tol, "m")), ii, -1)


def last_bar_before(bars, when):
    """Index of the last bar opening before when; -1 when none."""
    return np.searchsorted(bars["TIME_DT"].to_numpy("datetime64[ns]"), np.asarray(when, "datetime64[ns]")) - 1


def build_days(bars, spec):
    """All weekdays, each with a skip reason that is known before entry: a trade needs 01:00 bar < signal bar <
    entry bar (each the first bar in [time, time + tol]). Exit: the first bar opening at or after t_exit, whatever day
    it falls on (no calendar, no hindsight); when that is a later day (early close) the position was held over the
    rollover, flagged overnight and charged swap in trade(). Returns (all days with reasons, counts)."""
    # every weekday of the window, also days without a single bar (they are skipped with that reason, not lost)
    days = pd.bdate_range(spec["start"], pd.Timestamp(spec["end"]) - pd.Timedelta(days=1))
    tol, T = spec["tolerance_min"], bars["TIME_DT"].to_numpy("datetime64[ns]")
    at = lambda hhmm: bar_at(bars, days + pd.Timedelta(hhmm + ":00"), tol)
    i0, i1, ie, iu = (at(spec[k]) for k in ("t_open", "t_signal", "t_entry", "t_us_hour"))
    ix = np.searchsorted(T, np.asarray(days + pd.Timedelta(spec["t_exit"] + ":00"), "datetime64[ns]"))
    tm = lambda i: np.where((i >= 0) & (i < len(T)), T[np.clip(i, 0, len(T) - 1)], np.datetime64("NaT"))
    timed = (i0 >= 0) & (i1 >= 0) & (ie >= 0) & (tm(i0) < tm(i1)) & (tm(i1) < tm(ie))
    if (timed & (ix >= len(T))).any():
        raise SystemExit("data end before an exit bar: extend the read range, do not drop entered days")
    px = lambda i, col: np.where((i >= 0) & (i < len(T)), bars[col].to_numpy(float)[np.clip(i, 0, len(T) - 1)], np.nan)
    d = pd.DataFrame({"day": days, "p_open": px(i0, "OPEN"), "p_signal": px(i1, "OPEN"), "p_entry": px(ie, "OPEN"),
                      "spr_entry": px(ie, "SPREAD"), "p_exit": px(ix, "OPEN"), "spr_exit": px(ix, "SPREAD"),
                      "p_us": px(iu, "OPEN"), "t_open": tm(i0), "t_us": tm(iu), "t_signal": tm(i1), "t_entry": tm(ie),
                      "t_exit": tm(ix), "kept": timed})
    d["overnight"] = d["kept"] & (pd.to_datetime(d["t_exit"]).dt.normalize() > d["day"])
    has_bar = days.isin(bars["TIME_DT"].dt.normalize().unique())
    d["skip_reason"] = np.where(timed, "", np.where(has_bar, "missing_or_out_of_order_before_entry", "no_bars_that_day"))
    sign = np.sign(d["p_signal"] - d["p_open"])
    why = {"total": int((~timed).sum()), "no_bars_that_day": int((~has_bar).sum()),
           "missing_or_out_of_order_before_entry": int((~timed & has_bar).sum()),
           "overnight_exit_days": int(d["overnight"].sum()),
           "by_weekday": {int(k): int(v) for k, v in d.loc[~timed, "day"].dt.dayofweek.value_counts().items()},
           "early_sign_of_dropped": {str(int(k)): int(v) for k, v in sign[~timed].dropna().value_counts().items()},
           "early_sign_of_kept": {str(int(k)): int(v) for k, v in sign[timed].value_counts().items()}}
    return d, why


def used_bar_index(bars, d, spec):
    """Every bar inside any rule window [time, time + tol] on any weekday (kept or skipped), plus the exit bars."""
    t = bars["TIME_DT"]
    mins = (t - t.dt.normalize()).dt.total_seconds() / 60
    hit = pd.Series(False, index=bars.index)
    for k in ("t_open", "t_signal", "t_entry", "t_exit", "t_us_hour"):
        h, m = map(int, spec[k].split(":"))
        hit |= mins.between(h * 60 + m, h * 60 + m + spec["tolerance_min"])
    return hit | t.isin(d["t_exit"].dropna())


def nights(entry_time, exit_time):
    """Server rollovers crossed; Wednesday->Thursday counts 3 (conservative: weekends are counted as nights too)."""
    day = lambda x: (pd.to_datetime(x).dt.normalize() - pd.Timestamp("1970-01-01")).dt.days.to_numpy()  # day 0 = Thursday
    a, b = day(entry_time), day(exit_time)
    return b - a + 2 * (b // 7 - a // 7)


def trade(d, spec, mult=1.0, early=None):
    """Per-day signed net return (bp and USD/oz). early: early-session return deciding the side (default 01:00->16:30)."""
    early = d["p_signal"] - d["p_open"] if early is None else early
    side = np.sign(early)
    late = d["p_exit"] - d["p_entry"]                      # raw bid-to-bid late-session move
    spread = np.where(side > 0, d["spr_entry"], d["spr_exit"]) * 0.01 * spec["k"] * mult
    # early-close days held over the rollover: longs pay swap, shorts get no credit (conservative)
    swap = np.where(side > 0, nights(d["t_entry"], d["t_exit"]) * spec["swap_long_bp"] * 1e-4 * d["p_entry"], 0.0)
    usd = side * late - (spread + spec["extra_cost"]) - swap
    t = pd.DataFrame({"day": d["day"], "side": side, "early": early, "early_bp": early / d["p_open"] * 1e4,
                      "late": late, "usd": usd,
                      "bp": usd / d["p_entry"] * 1e4, "late_bp": late / d["p_entry"] * 1e4})
    t["overnight"] = d["overnight"].to_numpy()
    entered = d["kept"].to_numpy() & np.isfinite(side) & (side != 0)  # side NaN only for the 15:20 diagnostic signal
    if not np.isfinite(usd[entered]).all():
        raise SystemExit("an entered trade lacks an exit price or spread: abort, do not drop it")
    return t[entered].reset_index(drop=True)


def always(d, spec, side, days):
    """Same cost model on exactly the days the primary rule traded (days)."""
    d = d[d["day"].isin(days)]
    spread = (d["spr_entry"] if side > 0 else d["spr_exit"]) * 0.01 * spec["k"]
    swap = nights(d["t_entry"], d["t_exit"]) * spec["swap_long_bp"] * 1e-4 * d["p_entry"] if side > 0 else 0.0
    return (side * (d["p_exit"] - d["p_entry"]) - spread - spec["extra_cost"] - swap) / d["p_entry"] * 1e4


# ---------------------------------------------------------------- statistics

def week_ids(days):
    iso = pd.DatetimeIndex(days).isocalendar()
    return (iso["year"] * 100 + iso["week"]).to_numpy()


def block_boot(stat, weeks, draws, seed):
    """Week-block bootstrap of stat(index array); returns 95% CI."""
    uw, inv = np.unique(weeks, return_inverse=True)
    groups = [np.flatnonzero(inv == g) for g in range(len(uw))]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(draws):
        pick = rng.integers(0, len(uw), len(uw))
        v = stat(np.concatenate([groups[p] for p in pick]))
        if v is not None and np.isfinite(v):
            vals.append(v)
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def cond_diff(early, late):
    up, dn = late[early > 0], late[early < 0]
    return float(up.mean() - dn.mean()) if len(up) and len(dn) else None


def describe(bp):
    r = np.asarray(bp, float)
    if not len(r):
        return {"n": 0}
    wins, losses = r[r > 0], -r[r < 0]
    eq = np.cumsum(r)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    sd = r.std(ddof=1) if len(r) > 1 else 0.0
    be = losses.mean() / (losses.mean() + wins.mean()) if len(wins) and len(losses) else None
    years = len(r) / 252
    return {"n": int(len(r)), "net_mean": float(r.mean()), "win_rate": float((r > 0).mean()),
            "pf": float(wins.sum() / losses.sum()) if len(losses) else None,
            "avg_win": float(wins.mean()) if len(wins) else None, "avg_loss": float(-losses.mean()) if len(losses) else None,
            "break_even_wr": be, "sharpe": float(r.mean() / sd * np.sqrt(252)) if sd > 0 else None,
            "max_dd": min(dd, 0.0), "calmar": float(r.sum() / years / -dd) if dd < 0 else None, "total": float(r.sum())}


def decide(n_days, mean, ci, d_ci, mean_a, mean_b, mean_15, spec):
    if n_days < spec["min_days"]:
        return "inconclusive"
    if mean <= 0:
        return "refuted"
    if ci[0] > 0 and d_ci[0] > 0 and mean_a > 0 and mean_b > 0 and mean_15 > 0:
        return "supported"
    return "inconclusive"


# ---------------------------------------------------------------- run

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(run_dir, spec, trials):
    spec = {**SPEC_DEFAULT, **spec}
    if pd.Timestamp(spec["read_until"]) >= pd.Timestamp(spec["protection_floor"]):
        raise SystemExit("read_until reaches the S4 v5 protection floor")
    if sha256(ROOT / spec["csv"]) != spec["csv_sha256"]:
        raise SystemExit("CSV does not match its preregistered SHA-256")
    a = load_csv(ROOT / spec["csv"], pd.Timestamp(spec["start"]), pd.Timestamp(spec["csv_until"]) + pd.Timedelta(days=20))
    b = load_raw(ROOT / spec["raw_m1"], spec["raw_from"], spec["read_until"], spec["raw_m1_sha256"])
    bars, check = stitch(a, b, spec["raw_from"], spec["stitch_max_open_diff"])
    print(f"stitch check: {check}")
    d, skipped = build_days(bars, spec)
    # durable snapshot: every bar the rule reads (both sources), so the statistics can be recomputed from git
    snap = bars[used_bar_index(bars, d, spec)]
    snap.to_csv(run_dir / "used_bars.csv.gz", index=False)
    d.drop(columns=[c for c in d.columns if c.startswith("p_") or c.startswith("spr_")]).to_csv(
        run_dir / "day_decisions.csv", index=False)  # every weekday: bar times used, kept / skip reason, overnight
    t = trade(d, spec)
    w = week_ids(t["day"])
    bp, D, B = t["bp"].to_numpy(), spec["bootstrap_draws"], spec["seed"]
    ci = block_boot(lambda i: bp[i].mean(), w, D, B)
    e, l = t["early_bp"].to_numpy(), t["late_bp"].to_numpy()
    d_point = cond_diff(e, l)
    d_ci = block_boot(lambda i: cond_diff(e[i], l[i]), w, D, B)
    split = t["day"] < pd.Timestamp(spec["split"])
    stress = {m: float(trade(d, spec, m)["bp"].mean()) for m in spec["stress"]}
    outcome = decide(len(t), float(bp.mean()), ci, d_ci, float(bp[split].mean()), float(bp[~split].mean()), stress[1.5], spec)
    us = trade(d, spec, early=d["p_signal"] - d["p_us"])
    res = {"outcome": outcome, "days_traded": int(len(t)), "days_skipped_missing_bar": skipped["total"], "skipped_breakdown": skipped,
           "days_zero_early": int((d["kept"] & (np.sign(d["p_signal"] - d["p_open"]) == 0)).sum()), "stitch_check": check,
           "primary": {**describe(bp), "ci95": ci}, "conditional_diff_bp": {"D": d_point, "ci95": d_ci},
           "segments": {"2019-2022": describe(bp[split]), "2023-2026-12-12": describe(bp[~split])},
           "stress_spread": {f"x{m}": v for m, v in stress.items()},
           "always_long": describe(always(d, spec, 1, t["day"])), "always_short": describe(always(d, spec, -1, t["day"])),
           "rank_corr_early_late": float(pd.Series(e).corr(pd.Series(l), method="spearman")),
           "by_year": {str(y): describe(g["bp"]) for y, g in t.groupby(t["day"].dt.year)},
           "by_side": {("long" if s > 0 else "short"): describe(g["bp"]) for s, g in t.groupby("side")},
           "by_early_quintile": {str(q): describe(g["bp"]) for q, g in t.groupby(pd.qcut(t["early_bp"], 5, labels=False))},
           "us_hour_signal_15_20_to_16_30": describe(us["bp"]),
           "usd_per_oz_mean": float(t["usd"].mean()),
           "overnight_exit_days": describe(t.loc[t["overnight"], "bp"])}
    summary = (f"H-025 {outcome}: {len(t)} days 2019..2026-12-12, early 01:00->16:30 sign, late 16:31->22:50; net "
               f"{res['primary']['net_mean']:.3f} bp CI {[round(x, 3) for x in ci]}; D {d_point:.3f} bp CI "
               f"{[round(x, 3) for x in d_ci]}; 2019-22 {res['segments']['2019-2022']['net_mean']:.3f}, 2023+ "
               f"{res['segments']['2023-2026-12-12']['net_mean']:.3f}; spread x1.5 {stress[1.5]:.3f} bp")
    report = "\n".join(["# H-025 日內動能（前段方向 → 後段）", "", summary, "",
                        "成本：一個來回一次點差（多單付進場分鐘、空單付出場分鐘）× 1.21，另加 0.085 USD/oz 的保守附加成本（滑價與未建模成本）；一般日 22:50 平倉不跨換日、沒有 swap，提早收盤日持倉過夜時多單扣 swap、空單不計收入。",
                        "D 只抵消共同的加性漂移，不能排除前段方向與市場狀態共同變動造成的混淆。出場一律取 22:50 或之後的第一根 bar；提早收盤日因此持倉過夜到下一個交易時段，多單計 swap、空單不計 swap 收入（overnight_exit_days）。",
                        "證據等級：development（2019–2026 的價格已被其他研究看過）。", "",
                        "```json", json.dumps(res, indent=1, default=str), "```"])
    sources = [{"path": spec["csv"], "sha256": sha256(ROOT / spec["csv"]),
                "retention_status": "local_only_not_durable (gitignored; identity by sha256)"},
               {"path": spec["raw_m1"], "sha256": sha256(ROOT / spec["raw_m1"]),
                "retention_status": "git (tracked with the v2 run directory; sha256 checked before parsing)"}]
    manifest = {"symbols": ["GOLD#"], "data_sources": [spec["csv"], spec["raw_m1"]], "source_files": sources,
                "timezone": "bars in MT5 server time (UTC+2 winter / UTC+3 summer); the v2 raw file carries a UTC tag on server-clock values",
                "data_start_utc": str(bars["TIME_DT"].iloc[0]) + " (server clock)", "data_end_utc": str(bars["TIME_DT"].iloc[-1]) + " (server clock)",
                "train_start_utc": "not_applicable_no_training", "train_end_utc": "not_applicable_no_training",
                "train_rows": "not_applicable_no_training", "validation_start_utc": "not_applicable_no_training",
                "validation_end_utc": "not_applicable_no_training", "validation_rows": "not_applicable_no_training",
                "test_start_utc": spec["start"] + " (server clock)", "test_end_utc": spec["end"] + " (server clock)",
                "test_rows": int(len(t)), "purge_details": "not_applicable_no_training", "embargo_details": "not_applicable_no_training",
                "raw_snapshot_retained": True,
                "raw_snapshot_note": f"used_bars.csv.gz: all {len(snap)} bars inside the five rule windows ([time, time+5 min] for 01:00, 15:20, 16:30, 16:31, 22:50) on every weekday, kept or skipped, plus the overnight exit bars, from both sources; day_decisions.csv: every weekday with the bar times used, kept/skip reason and overnight flag. The full CSV (2019..2024-01-29 parsed) stays local, identified by sha256",
                "reproducibility_claim": "day selection, skip reasons and all statistics recomputable from used_bars.csv.gz + day_decisions.csv (git); only the stitch overlap check needs the local CSV with this sha256",
                "stitch_check": check, "mt5_fetch": {"used": False, "not_applicable_reason": "CSV input"}}
    return {"outcome": outcome, "evidence_class": "development", "summary": summary,
            "failure_cause": {"supported": "none", "refuted": "information", "inconclusive": "method"}[outcome],
            "lessons": f"intraday momentum early->late session: {outcome}",
            "next_questions": {"supported": "freeze the rule and record a new forward start",
                               "refuted": "early-session direction does not carry into the late session net of cost",
                               "inconclusive": "evidence insufficient either way; no rule change from this result"}[outcome],
            "metrics": {**res, "mean_r": "n/a (bp per trade)", "trades_per_day": len(t) / max(int(d["kept"].sum()), 1),
                        "realized_win_rate": res["primary"].get("win_rate"), "pf": res["primary"].get("pf"),
                        "pnl": f"{res['primary'].get('total', 0):.1f} bp", "max_dd": f"{res['primary'].get('max_dd', 0):.1f} bp"},
            "report": report, "manifest_data": manifest, "model_note": "no model; fixed time-of-day rule"}


# ---------------------------------------------------------------- selftest (synthetic only)

def selftest():
    spec = dict(SPEC_DEFAULT, start="2024-03-04", end="2024-03-12", tolerance_min=5)
    rows = []
    days = pd.to_datetime(["2024-03-04", "2024-03-05", "2024-03-06", "2024-03-07", "2024-03-08", "2024-03-11"])
    for day, up in zip(days, [1, -1, 1, 0, 1, 1]):
        for hhmm, px in (("01:00", 100.0), ("16:30", 100.0 + up), ("16:31", 200.0), ("20:00", 200.0 + 2 * up),
                         ("22:50", 200.0 + 2 * up)):
            if (day.day == 8 and hhmm == "22:50") or (day.day == 11 and hhmm == "16:30"):
                continue  # 03-08 early close (exit on the 20:00 bar); 03-11 no signal bar (16:31 must not double as it)
            t = day + pd.Timedelta(hhmm + ":00") + (pd.Timedelta(minutes=3) if hhmm == "16:31" and day.day == 6 else pd.Timedelta(0))
            rows.append({"TIME_DT": t, "OPEN": px, "HIGH": px, "LOW": px, "CLOSE": px, "SPREAD": 10.0 if hhmm == "16:31" else 20.0})
    bars = pd.DataFrame(rows).sort_values("TIME_DT").reset_index(drop=True)
    d, skipped = build_days(bars, spec)
    assert skipped["total"] == 1 and skipped["missing_or_out_of_order_before_entry"] == 1 and len(d) == 6
    assert list(d["kept"]) == [True, True, True, True, True, False] and skipped["overnight_exit_days"] == 1
    k = d[d["kept"]]
    assert (k["t_signal"] < k["t_entry"]).all() and (k["t_entry"] < k["t_exit"]).all()
    # 03-08 has no 22:50 bar: no hindsight early exit; the position runs to the next bar at/after 22:50 (03-11 01:00)
    assert d.loc[4, "t_exit"] == pd.Timestamp("2024-03-11 01:00") and d.loc[4, "overnight"]
    used = used_bar_index(bars, d, spec)
    assert bars.loc[used, "TIME_DT"].dt.strftime("%H:%M").isin(["01:00", "16:30", "16:31", "16:34", "22:50"]).all()
    assert used.sum() == len(bars) - 6  # every window bar on every weekday (incl. skipped 03-11), not the 20:00 bars
    assert nights(pd.Series(pd.to_datetime(["2024-03-08 16:31", "2024-03-06 16:31"])),
                  pd.Series(pd.to_datetime(["2024-03-11 01:00", "2024-03-07 01:00"]))).tolist() == [3, 3]
    t = trade(d, spec)
    assert len(t) == 4 and list(t["side"]) == [1, -1, 1, 1]  # 03-07 early return 0 -> no trade; 03-11 skipped
    # 03-08 long held over 3 nights: exit at 03-11 01:00 open (100.0) and pays 3 nights of long swap
    sw = 3 * spec["swap_long_bp"] * 1e-4 * 200.0
    assert t["overnight"].tolist() == [False, False, False, True]
    assert np.isclose(t["usd"][3], (100.0 - 200.0) - (10 * 0.01 * 1.21 + 0.085) - sw)
    # controls use exactly the traded days (03-07 zero-signal day excluded)
    assert len(always(d, spec, 1, t["day"])) == len(t) == 4
    # a weekday without any bar is recorded and skipped, not lost
    d7, s7 = build_days(bars, dict(spec, end="2024-03-13"))
    assert len(d7) == 7 and s7["no_bars_that_day"] == 1 and d7.loc[6, "skip_reason"] == "no_bars_that_day"
    # an entered trade whose exit value is missing aborts instead of disappearing
    bad = d.copy()
    bad.loc[0, "p_exit"] = np.nan
    try:
        trade(bad, spec)
        raise AssertionError("missing exit value was dropped silently")
    except SystemExit:
        pass
    # long pays the entry spread, short the exit spread, once
    assert np.isclose(t["usd"][0], 2 - (10 * 0.01 * 1.21 + 0.085))
    assert np.isclose(t["usd"][1], 2 - (20 * 0.01 * 1.21 + 0.085))
    assert np.isclose(trade(d, spec, 2.0)["usd"][0], 2 - (10 * 0.01 * 1.21 * 2 + 0.085))
    assert np.isclose(cond_diff(t["early"].to_numpy(), t["late"].to_numpy()), np.mean([2, 2, -100]) - (-2))
    # stitch: each minute from one source; overlap must agree; duplicates abort
    a = pd.DataFrame({"TIME_DT": pd.date_range("2024-01-08", periods=4, freq="D"), "OPEN": [1.0, 2, 3, 4], "SPREAD": 1.0})
    b = pd.DataFrame({"TIME_DT": pd.date_range("2024-01-10", periods=3, freq="D"), "OPEN": [3.0, 4.5, 5], "SPREAD": 1.0})
    s, chk = stitch(a, b, "2024-01-10", 1.0)
    assert len(s) == 5 and s["TIME_DT"].is_unique and chk == {"overlap_rows": 2, "max_abs_open_diff": 0.5}
    for bad in ((a, b, 0.01), (pd.concat([a, a.iloc[:1]]), b, 1.0)):
        try:
            stitch(bad[0], bad[1], "2024-01-10", bad[2])
            raise AssertionError("stitch accepted bad input")
        except SystemExit:
            pass
    # week-block bootstrap brackets a known mean
    rng = np.random.default_rng(0)
    x = rng.normal(1.0, 1.0, 400)
    wk = week_ids(pd.date_range("2019-01-01", periods=400, freq="D"))
    ci = block_boot(lambda i: x[i].mean(), wk, 500, 1)
    assert ci[0] < x.mean() < ci[1] and ci[0] > 0.7
    # decision branches
    s15 = dict(spec)
    assert decide(999, 1, [1, 2], [1, 2], 1, 1, 1, s15) == "inconclusive"
    assert decide(2000, -0.1, [1, 2], [1, 2], 1, 1, 1, s15) == "refuted"
    assert decide(2000, 1, [0.1, 2], [0.1, 2], 1, 1, 1, s15) == "supported"
    assert decide(2000, 1, [-0.1, 2], [0.1, 2], 1, 1, 1, s15) == "inconclusive"
    assert decide(2000, 1, [0.1, 2], [-0.1, 2], 1, 1, 1, s15) == "inconclusive"
    assert decide(2000, 1, [0.1, 2], [0.1, 2], -1, 1, 1, s15) == "inconclusive"
    assert decide(2000, 1, [0.1, 2], [0.1, 2], 1, 1, -1, s15) == "inconclusive"
    m = describe([1.0, -2.0, 1.0])
    assert m["max_dd"] == -2 and np.isclose(m["pf"], 1.0)
    print("selftest OK")


def probe():
    """Feasibility only: tradable-day counts per year, no returns."""
    spec = SPEC_DEFAULT
    a = load_csv(ROOT / spec["csv"], pd.Timestamp(spec["start"]), pd.Timestamp(spec["csv_until"]) + pd.Timedelta(days=20))
    b = load_raw(ROOT / spec["raw_m1"], spec["raw_from"], spec["read_until"], spec["raw_m1_sha256"])
    bars, check = stitch(a, b, spec["raw_from"], spec["stitch_max_open_diff"])
    d, skipped = build_days(bars, spec)
    print("stitch", check, "skipped", {k: v for k, v in skipped.items() if not k.startswith("early_sign")})
    print(d["day"].dt.year.value_counts().sort_index().to_dict())


if __name__ == "__main__":
    {"selftest": selftest, "probe": probe}[sys.argv[1]]()
