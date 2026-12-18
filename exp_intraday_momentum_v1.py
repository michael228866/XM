"""E-0xx experiment module for H-025 (intraday momentum): on a GOLD# server day, does the sign of the early-session
return (01:00 open -> 16:30 open) predict the sign of the late-session return (16:31 open -> 22:50 open, flat before
the rollover, so no swap)? One fixed rule, no search. Times are the MT5 server clock.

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


def stitch(a, b, cut):
    """a before cut, b from cut on: each minute from exactly one source. Overlap check on b's first days in a."""
    cut = pd.Timestamp(cut)
    both = a[a["TIME_DT"] >= cut].merge(b[b["TIME_DT"] < cut + pd.Timedelta(days=20)], on="TIME_DT", suffixes=("_a", "_b"))
    check = {"overlap_rows": int(len(both)),
             "max_abs_open_diff": float((both["OPEN_a"] - both["OPEN_b"]).abs().max()) if len(both) else None}
    bars = pd.concat([a[a["TIME_DT"] < cut], b[b["TIME_DT"] >= cut]], ignore_index=True)
    return bars.sort_values("TIME_DT").reset_index(drop=True), check


# ---------------------------------------------------------------- days

def price_at(bars, when, tol):
    """Open and spread of the first bar opening in [when, when + tol]; NaN when none."""
    t = bars["TIME_DT"].to_numpy("datetime64[ns]")
    w = np.asarray(when, "datetime64[ns]")
    i = np.searchsorted(t, w)
    ok = i < len(t)
    ii = np.minimum(i, len(t) - 1)
    ok &= (t[ii] - w) <= np.timedelta64(tol, "m")
    return np.where(ok, bars["OPEN"].to_numpy()[ii], np.nan), np.where(ok, bars["SPREAD"].to_numpy()[ii], np.nan)


def build_days(bars, spec):
    days = pd.DatetimeIndex(sorted(bars["TIME_DT"].dt.normalize().unique()))
    days = days[(days >= pd.Timestamp(spec["start"])) & (days < pd.Timestamp(spec["end"])) & (days.dayofweek < 5)]
    at = lambda hhmm: price_at(bars, days + pd.Timedelta(hhmm + ":00"), spec["tolerance_min"])
    (p0, _), (p1, _), (pe, se), (px, sx), (pu, _) = (at(spec[k]) for k in ("t_open", "t_signal", "t_entry", "t_exit", "t_us_hour"))
    d = pd.DataFrame({"day": days, "p_open": p0, "p_signal": p1, "p_entry": pe, "spr_entry": se, "p_exit": px,
                      "spr_exit": sx, "p_us": pu})
    need = ["p_open", "p_signal", "p_entry", "p_exit"]
    ok = d[need].notna().all(axis=1)
    # count-only breakdown of skipped days (no returns): which bar is missing, and the weekday
    why = {"total": int((~ok).sum()), **{f"missing_{c[2:]}": int(d[c].isna().sum()) for c in need},
           "by_weekday": {int(k): int(v) for k, v in d.loc[~ok, "day"].dt.dayofweek.value_counts().items()}}
    return d[ok].reset_index(drop=True), why


def trade(d, spec, mult=1.0, early=None):
    """Per-day signed net return (bp and USD/oz). early: early-session return deciding the side (default 01:00->16:30)."""
    early = d["p_signal"] - d["p_open"] if early is None else early
    side = np.sign(early)
    late = d["p_exit"] - d["p_entry"]                      # raw bid-to-bid late-session move
    spread = np.where(side > 0, d["spr_entry"], d["spr_exit"]) * 0.01 * spec["k"] * mult
    usd = side * late - (spread + spec["extra_cost"])
    t = pd.DataFrame({"day": d["day"], "side": side, "early": early, "early_bp": early / d["p_open"] * 1e4,
                      "late": late, "usd": usd,
                      "bp": usd / d["p_entry"] * 1e4, "late_bp": late / d["p_entry"] * 1e4})
    return t[(side != 0) & np.isfinite(usd)].reset_index(drop=True)


def always(d, spec, side):
    spread = (d["spr_entry"] if side > 0 else d["spr_exit"]) * 0.01 * spec["k"]
    return (side * (d["p_exit"] - d["p_entry"]) - spread - spec["extra_cost"]) / d["p_entry"] * 1e4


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
    a = load_csv(ROOT / spec["csv"], pd.Timestamp(spec["start"]) - pd.Timedelta(days=1), pd.Timestamp(spec["csv_until"]) + pd.Timedelta(days=20))
    b = load_raw(ROOT / spec["raw_m1"], spec["raw_from"], spec["read_until"], spec["raw_m1_sha256"])
    bars, check = stitch(a, b, spec["raw_from"])
    print(f"stitch check: {check}")
    d, skipped = build_days(bars, spec)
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
           "days_zero_early": int((np.sign(d["p_signal"] - d["p_open"]) == 0).sum()), "stitch_check": check,
           "primary": {**describe(bp), "ci95": ci}, "conditional_diff_bp": {"D": d_point, "ci95": d_ci},
           "segments": {"2019-2022": describe(bp[split]), "2023-2026-12-12": describe(bp[~split])},
           "stress_spread": {f"x{m}": v for m, v in stress.items()},
           "always_long": describe(always(d, spec, 1).dropna()), "always_short": describe(always(d, spec, -1).dropna()),
           "rank_corr_early_late": float(pd.Series(e).corr(pd.Series(l), method="spearman")),
           "by_year": {str(y): describe(g["bp"]) for y, g in t.groupby(t["day"].dt.year)},
           "by_side": {("long" if s > 0 else "short"): describe(g["bp"]) for s, g in t.groupby("side")},
           "by_early_quintile": {str(q): describe(g["bp"]) for q, g in t.groupby(pd.qcut(t["early_bp"], 5, labels=False))},
           "us_hour_signal_15_20_to_16_30": describe(us["bp"]),
           "usd_per_oz_mean": float(t["usd"].mean())}
    summary = (f"H-025 {outcome}: {len(t)} days 2019..2026-12-12, early 01:00->16:30 sign, late 16:31->22:50; net "
               f"{res['primary']['net_mean']:.3f} bp CI {[round(x, 3) for x in ci]}; D {d_point:.3f} bp CI "
               f"{[round(x, 3) for x in d_ci]}; 2019-22 {res['segments']['2019-2022']['net_mean']:.3f}, 2023+ "
               f"{res['segments']['2023-2026-12-12']['net_mean']:.3f}; spread x1.5 {stress[1.5]:.3f} bp")
    report = "\n".join(["# H-025 日內動能（前段方向 → 後段）", "", summary, "",
                        "成本：一個來回一次點差（多單付進場分鐘、空單付出場分鐘）× 1.21 + 0.085 USD/oz；換日前平倉，沒有 swap。",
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
                "raw_snapshot_retained": False,
                "raw_snapshot_note": "2019..2024-01-09 from a local CSV (not durable; identity by sha256); 2024-01-10.. from the v2 run's raw bars in git",
                "reproducibility_claim": "reproducible while the CSV with this sha256 is kept",
                "stitch_check": check, "mt5_fetch": {"used": False, "not_applicable_reason": "CSV input"}}
    return {"outcome": outcome, "evidence_class": "development", "summary": summary,
            "failure_cause": "none" if outcome == "supported" else "information",
            "lessons": f"intraday momentum early->late session: {outcome}",
            "next_questions": "freeze the rule and record a new forward start" if outcome == "supported"
            else "early-session direction does not carry into the late session net of cost",
            "metrics": {**res, "mean_r": "n/a (bp per trade)", "trades_per_day": len(t) / max(len(d), 1),
                        "realized_win_rate": res["primary"].get("win_rate"), "pf": res["primary"].get("pf"),
                        "pnl": f"{res['primary'].get('total', 0):.1f} bp", "max_dd": f"{res['primary'].get('max_dd', 0):.1f} bp"},
            "report": report, "manifest_data": manifest, "model_note": "no model; fixed time-of-day rule"}


# ---------------------------------------------------------------- selftest (synthetic only)

def selftest():
    spec = dict(SPEC_DEFAULT, start="2024-03-04", end="2024-03-09", tolerance_min=5)
    rows = []
    for day, up in zip(pd.date_range("2024-03-04", periods=5, freq="D"), [1, -1, 1, 0, 1]):
        for hhmm, px in (("01:00", 100.0), ("16:30", 100.0 + up), ("16:31", 200.0), ("22:50", 200.0 + 2 * up)):
            if day.day == 8 and hhmm == "22:50":
                continue  # missing exit bar -> day skipped
            t = day + pd.Timedelta(hhmm + ":00") + (pd.Timedelta(minutes=3) if hhmm == "16:31" and day.day == 6 else pd.Timedelta(0))
            rows.append({"TIME_DT": t, "OPEN": px, "HIGH": px, "LOW": px, "CLOSE": px, "SPREAD": 10.0 if hhmm == "16:31" else 20.0})
    bars = pd.DataFrame(rows).sort_values("TIME_DT").reset_index(drop=True)
    d, skipped = build_days(bars, spec)
    assert skipped["total"] == 1 and skipped["missing_exit"] == 1 and len(d) == 4  # 03-08 has no exit bar; 03-06 entry 3 min late is within tolerance
    t = trade(d, spec)
    assert len(t) == 3 and list(t["side"]) == [1, -1, 1]  # 03-07 early return 0 -> no trade
    # long pays the entry spread, short the exit spread, once
    assert np.isclose(t["usd"][0], 2 - (10 * 0.01 * 1.21 + 0.085))
    assert np.isclose(t["usd"][1], 2 - (20 * 0.01 * 1.21 + 0.085))
    assert np.isclose(trade(d, spec, 2.0)["usd"][0], 2 - (10 * 0.01 * 1.21 * 2 + 0.085))
    assert np.isclose(cond_diff(t["early"].to_numpy(), t["late"].to_numpy()), 2 - (-2))
    # stitch: each minute from one source, overlap compared
    a = pd.DataFrame({"TIME_DT": pd.date_range("2024-01-08", periods=4, freq="D"), "OPEN": [1.0, 2, 3, 4], "SPREAD": 1.0})
    b = pd.DataFrame({"TIME_DT": pd.date_range("2024-01-10", periods=3, freq="D"), "OPEN": [3.0, 4.5, 5], "SPREAD": 1.0})
    s, chk = stitch(a, b, "2024-01-10")
    assert len(s) == 5 and s["TIME_DT"].is_unique and chk == {"overlap_rows": 2, "max_abs_open_diff": 0.5}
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
    a = load_csv(ROOT / spec["csv"], pd.Timestamp(spec["start"]) - pd.Timedelta(days=1), pd.Timestamp(spec["csv_until"]) + pd.Timedelta(days=20))
    b = load_raw(ROOT / spec["raw_m1"], spec["raw_from"], spec["read_until"], spec["raw_m1_sha256"])
    bars, check = stitch(a, b, spec["raw_from"])
    d, skipped = build_days(bars, spec)
    print("stitch", check, "skipped", skipped)
    print(d["day"].dt.year.value_counts().sort_index().to_dict())


if __name__ == "__main__":
    {"selftest": selftest, "probe": probe}[sys.argv[1]]()
