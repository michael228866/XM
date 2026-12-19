"""E-0xx experiment module for H-026 (cross-asset information): do the last 1 h and 4 h returns of EURUSD, USDJPY,
US500 and SILVER, added to gold's own, predict GOLD#'s next 4-hour return well enough to trade it net of cost?

Rows: GOLD# H1 bar t (server clock). Features use only bars closed by t's close (bar t itself included); target is
gold's open(entry) -> open(exit) log return; entry = bar t+1 at server 05/09/13/17 (must exist: known at entry);
exit = first gold bar opening at or after entry + 4 h, whatever day (no hindsight; an overnight hold pays long swap).
Cost: the M1 spread of the entry / exit minute (E-028's stitched M1, x 1.21), H1 x 1.06 only where M1 lacks the minute. Ridge (alpha 10, standardised on the training rows only), FULL
(10 features) vs OWN (gold's 2), monthly walk-forward 2021-01..2026-10, expanding from 2019-01-01, 5-hour purge.

Run only through research_run_v1.py after preregistration and reviews. Self-test on synthetic data only:
    python -B exp_cross_asset_v1.py selftest
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from exp_intraday_momentum_v1 import bar_at, block_boot, describe, load_raw, nights, sha256, stitch, week_ids
from exp_h012_v1 import load_csv

ROOT = Path(__file__).resolve().parent
SYMBOLS = {"GOLD": "GOLD#", "EURUSD": "EURUSD", "USDJPY": "USDJPY", "US500": "US500Cash#", "SILVER": "SILVER#"}
SPEC_DEFAULT = {
    "fetch_start": "2018-12-01 00:00", "fetch_end": "2026-11-10 23:00", "read_until": "2026-11-11",
    "protection_floor": "2026-12-21", "train_from": "2019-01-01", "first_eval": "2021-01-01", "last_eval": "2026-10-01",
    "split": "2024-01-01", "entry_hours": [5, 9, 13, 17], "hold_h": 4, "purge_h": 5, "alpha": 10.0,
    "k": 1.21, "h1_fallback_ratio": 1.06,  # E-014 tick/bar on M1 spreads; H1 SPREAD = hour's min M1 spread (fallback only)
    "swap_long_bp": 74.84 * 0.01 / 4449.02 * 1e4,
    "csv": "GOLD#_M1_201401020000_202605082357.csv", "csv_sha256": "6cd87c0c4518bc8e2ae090cef0a750fc90711e31b9d838cf9a27337cb58c49eb",
    "csv_until": "2024-01-10", "raw_m1": "training_runs/20261218T085516Z_gold_long_train_v2/raw_bars/M1.csv.gz",
    "raw_m1_sha256": "d6872c8987881f8833bc4b360479fa31e08d06f92de6fcc0668b2b5ab52b7e3e", "raw_from": "2024-01-10",
    "stitch_max_open_diff": 0.01, "m1_start": "2019-01-01", "h1_m1_open_tol": 0.05, "h1_m1_max_mismatch_share": 0.01,
    "extra_cost": 0.085, "stress": [1.5, 2.0], "min_trades": 1000, "bootstrap_draws": 5000,
    "seed": 20261220, "trials_declared": 1,
}
FEATURES = [f"{s}_{h}" for s in SYMBOLS for h in ("r1", "r4")]
OWN = ["GOLD_r1", "GOLD_r4"]


# ---------------------------------------------------------------- rows

def build_rows(frames, spec):
    """frames: name -> bars (TIME_DT, OPEN, CLOSE, SPREAD), server clock. Returns (rows, drop counts).
    r1/r4 = log(close_t / close of the bar 1 or 4 rows earlier in that symbol's own series), in bp.
    shortcut: row-based lags span weekend/holiday gaps (the 'previous bar'); fine at H1, revisit for event studies."""
    g = frames["GOLD"].set_index("TIME_DT")
    x = pd.DataFrame(index=g.index)
    for name, f in frames.items():
        c = np.log(f.set_index("TIME_DT")["CLOSE"])
        x[f"{name}_r1"] = (c - c.shift(1)) * 1e4
        x[f"{name}_r4"] = (c - c.shift(4)) * 1e4
    t = g.index
    h = pd.Timedelta(hours=1)
    entry = t + h
    entry_ok = entry.isin(t)                               # the entry bar opens: known at entry
    in_hours = entry.hour.isin(spec["entry_hours"])
    feat_ok = x[FEATURES].notna().all(axis=1).to_numpy()
    keep = in_hours & entry_ok & feat_ok
    xi = np.searchsorted(t.values, (entry + spec["hold_h"] * h).values)
    if (keep & (xi >= len(t))).any():
        raise SystemExit("data end before an exit bar: extend the fetch, do not drop entered trades")
    drops = {"gold_bars": int(len(t)), "not_entry_hour": int((~in_hours).sum()),
             "entry_bar_missing": int((in_hours & ~entry_ok).sum()),
             "entry_ok_but_missing_feature": int((in_hours & entry_ok & ~feat_ok).sum()), "kept": int(keep.sum())}
    r = x[keep].copy()
    e, xx = entry[keep], t[xi[keep]]
    r["entry_time"], r["exit_time"] = e, xx
    r["overnight"] = (xx.normalize() > e.normalize())
    r["p_entry"], r["spr_entry_h1"] = g.loc[e, "OPEN"].to_numpy(), g.loc[e, "SPREAD"].to_numpy()
    r["p_exit"], r["spr_exit_h1"] = g.loc[xx, "OPEN"].to_numpy(), g.loc[xx, "SPREAD"].to_numpy()
    r["ret_bp"] = np.log(r["p_exit"] / r["p_entry"]) * 1e4
    drops["overnight"] = int(r["overnight"].sum())
    return r.rename_axis("t").reset_index(), drops


def attach_m1_spread(rows, m1, spec):
    """spr_entry / spr_exit = SPREAD of the M1 bar opening at exactly that minute; H1 SPREAD x h1_fallback_ratio where
    M1 has no such bar (counted). Returns the rows and the fallback counts."""
    out, n = rows.copy(), {}
    for side in ("entry", "exit"):
        i = bar_at(m1, rows[f"{side}_time"], 0)
        m1s = np.where(i >= 0, m1["SPREAD"].to_numpy(float)[np.maximum(i, 0)], np.nan)
        out[f"spr_{side}"] = np.where(i >= 0, m1s, rows[f"spr_{side}_h1"] * spec["h1_fallback_ratio"])
        n[f"{side}_h1_fallback"] = int((i < 0).sum())
    return out, n


def net_bp(rows, side, spec, mult=1.0):
    """Signed net bp: long pays the entry minute's spread, short the exit minute's, once; plus extra_cost (not
    stressed); overnight longs pay swap per server rollover, shorts get no credit (conservative)."""
    spr = np.where(side > 0, rows["spr_entry"], rows["spr_exit"]) * 0.01 * spec["k"] * mult
    swap = np.where(side > 0, nights(rows["entry_time"], rows["exit_time"]) * spec["swap_long_bp"], 0.0)
    return np.where(side != 0, side * rows["ret_bp"] - (spr + spec["extra_cost"]) / rows["p_entry"] * 1e4 - swap, 0.0)


def source_check(rows, m1, spec):
    """H1 (fetched now) and M1 (CSV + v2 snapshot) must be one quote source and clock: the H1 OPEN at each entry and
    exit minute must equal the M1 OPEN of that exact minute within h1_m1_open_tol; abort when more than
    h1_m1_max_mismatch_share of the pairs differ. Returns the summary that goes into the report."""
    m = m1.set_index("TIME_DT")["OPEN"]
    h1 = pd.concat([pd.Series(rows["p_entry"].to_numpy(), index=rows["entry_time"]),
                    pd.Series(rows["p_exit"].to_numpy(), index=rows["exit_time"])])
    h1 = h1[~h1.index.duplicated()]
    both = pd.concat([h1.rename("h1"), m.reindex(h1.index).rename("m1")], axis=1).dropna()
    diff = (both["h1"] - both["m1"]).abs()
    out = {"pairs": int(len(both)), "h1_minutes_without_m1": int(len(h1) - len(both)), "max_abs_diff": float(diff.max()),
           "median_abs_diff": float(diff.median()), "share_over_tol": float((diff > spec["h1_m1_open_tol"]).mean())}
    if not len(both) or out["share_over_tol"] > spec["h1_m1_max_mismatch_share"]:
        raise SystemExit(f"H1 and M1 do not look like one source and clock: {out}")
    return out


def per_trade(bp):
    """describe() without its annualised fields (they assume one trade per day)."""
    return {k: v for k, v in describe(bp).items() if k not in ("sharpe", "calmar")}


def daily_stats(bp, entry_time, all_days):
    """Per-day sums over every evaluation weekday (zero on days without trades); Sharpe sqrt(252), Calmar."""
    s = pd.Series(np.asarray(bp, float), index=pd.to_datetime(entry_time).dt.normalize()).groupby(level=0).sum()
    s = s.reindex(all_days, fill_value=0.0)
    eq = s.cumsum().to_numpy()
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    sd = s.std(ddof=1)
    return {"days": int(len(s)), "days_with_trades": int((s != 0).sum()), "mean_daily_bp": float(s.mean()),
            "sharpe": float(s.mean() / sd * np.sqrt(252)) if sd > 0 else None, "max_dd": min(dd, 0.0),
            "calmar": float(s.mean() * 252 / -dd) if dd < 0 else None}


def check_window(spec):
    """Fetch window must end before read_until, which must be before the S4 v5 protection floor."""
    a, b, c, d = (pd.Timestamp(spec[k]) for k in ("fetch_start", "fetch_end", "read_until", "protection_floor"))
    if not (a <= b < c < d):
        raise SystemExit("fetch_start <= fetch_end < read_until < protection_floor does not hold")


# ---------------------------------------------------------------- model

def fit_predict(train, test, cols, alpha):
    """Ridge on features standardised with the training rows only; returns predictions and the saved parameters."""
    from sklearn.linear_model import Ridge
    mu, sd = train[cols].mean(), train[cols].std(ddof=0).replace(0, 1.0)
    m = Ridge(alpha=alpha).fit((train[cols] - mu) / sd, train["ret_bp"])
    pred = m.predict((test[cols] - mu) / sd)
    params = {"features": cols, "coef": m.coef_.tolist(), "intercept": float(m.intercept_), "alpha": alpha,
              "mean": mu.tolist(), "scale": sd.tolist(), "train_target_mean": float(train["ret_bp"].mean())}
    return pred, params


def walk_forward(rows, spec, model_dir):
    """Monthly: train on rows from train_from whose exit is <= month start - purge; predict the month's entries."""
    out, index = [], []
    for m in pd.date_range(spec["first_eval"], spec["last_eval"], freq="MS"):
        cut = m - pd.Timedelta(hours=spec["purge_h"])
        train = rows[(rows["t"] >= pd.Timestamp(spec["train_from"])) & (rows["exit_time"] <= cut)]
        test = rows[(rows["entry_time"] >= m) & (rows["entry_time"] < m + pd.DateOffset(months=1))].copy()
        if not len(test):
            continue
        for name, cols in (("FULL", FEATURES), ("OWN", OWN)):
            test[f"pred_{name}"], params = fit_predict(train, test, cols, spec["alpha"])
            test[f"base_{name}"] = params["train_target_mean"]
            path = model_dir / f"{m:%Y%m}_{name}.json"
            path.write_text(json.dumps(params), encoding="utf-8")
            index.append({"month": f"{m:%Y-%m}", "model": name, "file": f"models/{path.name}",
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "train_rows": int(len(train)),
                          "train_first_t": str(train["t"].min()), "train_last_exit": str(train["exit_time"].max())})
        out.append(test)
    return pd.concat(out, ignore_index=True), index


def model_data(index, model_dir, run_dir, spec):
    path = model_dir / "index.json"
    path.write_text(json.dumps(index, indent=1), encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (run_dir / "model.sha256").write_text(f"{digest}  models/index.json\n", encoding="utf-8")
    return {"trained": True, "model_type": f"sklearn Ridge, FULL and OWN, one per evaluation month ({len(index)} fits)",
            "parameters": {"alpha": spec["alpha"], "fit_intercept": True, "standardisation": "training-row mean and population sd"},
            "boosted_rounds_or_estimators": "not_applicable (linear model)", "features": FEATURES, "feature_count": len(FEATURES),
            "label_definition": "GOLD# log return from the entry bar open (t+1) to the open of the first gold bar at or after entry + 4 h, in bp (regression target)",
            "horizon": "4 hours (exit = first bar at or after entry + 4 h; later on early-close days)", "label_tp_sl_semantics": "none: time exit, no TP/SL",
            "execution_tp_sl_semantics": "sign of prediction, enter at the entry bar open, exit at the first bar at or after entry + 4 h (overnight on early closes, long swap); no TP/SL",
            "calibration_method": "none", "artifact_path": "models/index.json", "artifact_sha256": digest,
            "retention_status": "stored_in_run_directory (models/*.json, committed with the run)", "not_applicable_reason": None}


# ---------------------------------------------------------------- statistics

def oos_r2(y, pred, base):
    return float(1 - ((y - pred) ** 2).sum() / ((y - base) ** 2).sum())


def decide(n, mean, ci, d_ci, mean_a, mean_b, mean_15, spec):
    if n < spec["min_trades"]:
        return "inconclusive"
    if mean <= 0:
        return "refuted"
    if ci[0] > 0 and d_ci[0] > 0 and mean_a > 0 and mean_b > 0 and mean_15 > 0:
        return "supported"
    return "inconclusive"


# ---------------------------------------------------------------- data

def fetch(spec):
    import MetaTrader5 as mt5
    check_window(spec)
    # MT5 reads naive datetimes in the host zone (UTC+8 here); a UTC tag passes the server-clock values unchanged
    start, end = (datetime.fromisoformat(spec[k]).replace(tzinfo=timezone.utc) for k in ("fetch_start", "fetch_end"))
    if not mt5.initialize():
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        frames = {}
        for name, sym in SYMBOLS.items():
            mt5.symbol_select(sym, True)
            f = pd.DataFrame(mt5.copy_rates_range(sym, mt5.TIMEFRAME_H1, start, end))
            f["TIME_DT"] = pd.to_datetime(f["time"], unit="s")
            f = f.rename(columns={"open": "OPEN", "close": "CLOSE", "spread": "SPREAD"})
            f = f[f["TIME_DT"] < pd.Timestamp(spec["read_until"])]
            frames[name] = f[["TIME_DT", "OPEN", "CLOSE", "SPREAD"]].sort_values("TIME_DT").reset_index(drop=True)
        from research_run_v1 import mt5_manifest_data
        manifest = mt5_manifest_data(mt5, list(SYMBOLS.values()), start, end, int(sum(len(f) for f in frames.values())),
                                     [[spec["first_eval"], spec["last_eval"]]], "raw H1 bars retained in raw_bars/")
    finally:
        mt5.shutdown()
    return frames, manifest


# ---------------------------------------------------------------- run

def run(run_dir, spec, trials):
    spec = {**SPEC_DEFAULT, **spec}
    run_dir = Path(run_dir)
    frames, manifest = fetch(spec)
    (run_dir / "raw_bars").mkdir()
    sources = []
    for name, f in frames.items():
        p = run_dir / "raw_bars" / f"{name}_H1.csv.gz"
        f.to_csv(p, index=False)
        sources.append({"path": f"raw_bars/{p.name}", "symbol": SYMBOLS[name], "rows": int(len(f)),
                        "first": str(f["TIME_DT"].iloc[0]), "last": str(f["TIME_DT"].iloc[-1]),
                        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "retention_status": "stored_in_run_directory (git)"})
    rows, drops = build_rows(frames, spec)
    # entry / exit minute spreads from the hash-checked M1 sources (same stitching as E-028)
    if sha256(ROOT / spec["csv"]) != spec["csv_sha256"]:
        raise SystemExit("CSV does not match its preregistered SHA-256")
    a = load_csv(ROOT / spec["csv"], pd.Timestamp(spec["m1_start"]), pd.Timestamp(spec["csv_until"]) + pd.Timedelta(days=20))
    b = load_raw(ROOT / spec["raw_m1"], spec["raw_from"], spec["read_until"], spec["raw_m1_sha256"])
    m1, stitch_check = stitch(a, b, spec["raw_from"], spec["stitch_max_open_diff"])
    rows, fallback = attach_m1_spread(rows, m1, spec)
    h1_m1 = source_check(rows, m1, spec)
    sources += [{"path": spec["csv"], "sha256": spec["csv_sha256"], "use": "M1 SPREAD at entry/exit minutes 2019..2024-01-09",
                 "retention_status": "local_only_not_durable (gitignored; identity by sha256); the minutes used are in rows.csv.gz"},
                {"path": spec["raw_m1"], "sha256": spec["raw_m1_sha256"], "use": "M1 SPREAD 2024-01-10..",
                 "retention_status": "git (v2 run directory; sha256 checked before parsing)"}]
    model_dir = run_dir / "models"
    model_dir.mkdir()
    ev, index = walk_forward(rows, spec, model_dir)
    ev.drop(columns=[c for c in ev.columns if c.startswith("base_")]).to_csv(run_dir / "rows.csv.gz", index=False)
    side = {k: np.sign(ev[f"pred_{k}"]).to_numpy() for k in ("FULL", "OWN")}
    net = {k: net_bp(ev, side[k], spec) for k in side}
    net["LONG"] = net_bp(ev, np.ones(len(ev)), spec)
    traded = side["FULL"] != 0
    all_days = pd.bdate_range(spec["first_eval"], pd.Timestamp(spec["last_eval"]) + pd.offsets.MonthEnd(0))
    full, w = net["FULL"][traded], week_ids(ev["entry_time"][traded])
    D, B = spec["bootstrap_draws"], spec["seed"]
    ci = block_boot(lambda i: full[i].mean(), w, D, B)
    delta = net["FULL"] - net["OWN"]
    d_ci = block_boot(lambda i: delta[i].mean(), week_ids(ev["entry_time"]), D, B)
    seg = (ev["entry_time"] < pd.Timestamp(spec["split"])).to_numpy()[traded]
    stress = {m: float(net_bp(ev, side["FULL"], spec, m)[traded].mean()) for m in spec["stress"]}
    outcome = decide(len(full), float(full.mean()), ci, d_ci, float(full[seg].mean()), float(full[~seg].mean()),
                     stress[1.5], spec)
    y = ev["ret_bp"].to_numpy()
    years = ev["entry_time"].dt.year.to_numpy()[traded]
    res = {"outcome": outcome, "row_drops": drops, "eval_rows": int(len(ev)), "full_trades": int(len(full)),
           "m1_spread_fallbacks": fallback, "stitch_check": stitch_check, "h1_m1_source_check": h1_m1,
           "primary_FULL": {**per_trade(full), "ci95": ci}, "delta_FULL_minus_OWN": {"mean": float(delta.mean()), "ci95": d_ci},
           "daily_FULL": daily_stats(full, ev["entry_time"][traded], all_days),
           "daily_OWN": daily_stats(net["OWN"], ev["entry_time"], all_days),
           "daily_ALWAYS_LONG": daily_stats(net["LONG"], ev["entry_time"], all_days),
           "trades_per_weekday": len(full) / len(all_days), "evaluation_weekdays": int(len(all_days)),
           "OWN": per_trade(net["OWN"][side["OWN"] != 0]), "ALWAYS_LONG": per_trade(net["LONG"]),
           "overnight_FULL": per_trade(full[ev["overnight"].to_numpy()[traded]]),
           "oos_r2": {k: oos_r2(y, ev[f"pred_{k}"].to_numpy(), ev[f"base_{k}"].to_numpy()) for k in ("FULL", "OWN")},
           "hit_rate": {k: float((np.sign(y) == side[k])[side[k] != 0].mean()) for k in ("FULL", "OWN")},
           "segments": {"2021-2023": per_trade(full[seg]), "2024-2026-10": per_trade(full[~seg])},
           "stress_spread": {f"x{m}": v for m, v in stress.items()},
           "by_year": {str(yr): per_trade(full[years == yr]) for yr in np.unique(years)},
           "by_side": {"long": per_trade(net["FULL"][side["FULL"] > 0]), "short": per_trade(net["FULL"][side["FULL"] < 0])},
           "by_entry_hour": {str(hh): per_trade(full[ev["entry_time"].dt.hour.to_numpy()[traded] == hh])
                             for hh in spec["entry_hours"]}}
    month = ev["entry_time"].dt.strftime("%Y-%m")
    s15 = {name: net_bp(ev, side[name], spec, 1.5) for name in ("FULL", "OWN")}
    folds = []
    for mth in pd.date_range(spec["first_eval"], spec["last_eval"], freq="MS").strftime("%Y-%m"):  # every planned month
        k = (month == mth).to_numpy()
        mdays = int(((all_days >= pd.Timestamp(mth + "-01")) & (all_days < pd.Timestamp(mth + "-01") + pd.DateOffset(months=1))).sum())
        for name in ("FULL", "OWN"):
            kk = k & (side[name] != 0)
            folds.append({"month": mth, "model": name, "eval_weekdays": mdays, "trades_per_weekday": kk.sum() / mdays,
                          **per_trade(net[name][kk]), "stress15_mean": float(s15[name][kk].mean()) if kk.any() else None,
                          "note": "" if kk.any() else "no evaluation rows this month"})
    pd.DataFrame(folds).to_csv(run_dir / "folds.csv", index=False)
    res["by_month"] = folds
    summary = (f"H-026 {outcome}: FULL {len(full)} trades 2021-01..2026-10, net {full.mean():.3f} bp CI "
               f"{[round(v, 3) for v in ci]}; FULL-OWN {delta.mean():.3f} bp CI {[round(v, 3) for v in d_ci]}; "
               f"OOS R2 FULL {res['oos_r2']['FULL']:.4f} OWN {res['oos_r2']['OWN']:.4f}; spread x1.5 {stress[1.5]:.3f} bp")
    report = "\n".join(["# H-026 跨資產資訊（EURUSD、USDJPY、US500、SILVER）→ GOLD# 未來 4 小時", "", summary, "",
                        "成本：多單付進場分鐘、空單付出場分鐘的 M1 SPREAD × 0.01 × 1.21（精確同一分鐘；M1 缺該分鐘時用 H1 SPREAD × 1.06，次數見 m1_spread_fallbacks），"
                        "另加 0.085 USD/oz 的保守附加成本。一般 4 小時持倉不跨換日、沒有 swap；提早收盤時持倉過夜，多單扣 swap、空單不計收入。H1 與 M1 同源核對見 h1_m1_source_check。",
                        "證據等級：development。黃金價格已被其他研究看過；跨資產資訊在專案中已有其他嘗試（cross_asset_combo_v1、ratio_lab_v1、Gen21 的 XAG），"
                        "本次只是這個固定 H1／4 小時、Ridge、逐月前推設計的第一次測試；評估區間與 40 次既有使用重疊（research_critic 對 E-031 的計數）。Sharpe／Calmar 用逐日彙總（daily_*）；逐筆統計不年化。逐月結果見 folds.csv。", "",
                        "```json", json.dumps(res, indent=1, default=str), "```"])
    first, last = rows["t"].min(), rows["t"].max()
    manifest.update({"source_files": sources, "raw_snapshot_retained": True,
                     "reproducibility_claim": "raw H1 bars and all monthly models in the run directory",
                     "data_start_utc": f"{frames['GOLD']['TIME_DT'].iloc[0]} (server clock)",
                     "data_end_utc": f"{frames['GOLD']['TIME_DT'].iloc[-1]} (server clock)",
                     "train_start_utc": spec["train_from"] + " (server clock, expanding)",
                     "train_end_utc": "each month: exit time <= month start - 5 h", "train_rows": "per month in models/index.json",
                     "validation_start_utc": "not_applicable (fixed alpha, no tuning)", "validation_end_utc": "not_applicable (fixed alpha, no tuning)",
                     "validation_rows": "not_applicable (fixed alpha, no tuning)",
                     "test_start_utc": spec["first_eval"], "test_end_utc": "2026-10-31 (server clock)", "test_rows": int(len(ev)),
                     "purge_details": "training rows must exit at least 5 h before the evaluation month starts",
                     "embargo_details": "none beyond the purge", "rows_first_last": [str(first), str(last)]})
    return {"outcome": outcome, "evidence_class": "development", "summary": summary,
            "failure_cause": {"supported": "none", "refuted": "information", "inconclusive": "method"}[outcome],
            "lessons": f"cross-asset 1h/4h returns -> gold next 4h: {outcome}",
            "next_questions": {"supported": "freeze FULL and record a new forward start",
                               "refuted": "this fixed Ridge design on these cross-asset returns did not pay net of the estimated cost; other designs are not ruled out",
                               "inconclusive": "evidence insufficient either way; no rule change from this result"}[outcome],
            "metrics": {**res, "mean_r": "n/a (bp per trade)", "trades_per_day": len(full) / len(all_days),
                        "realized_win_rate": res["primary_FULL"].get("win_rate"), "pf": res["primary_FULL"].get("pf"),
                        "pnl": f"{res['primary_FULL'].get('total', 0):.1f} bp", "max_dd": f"{res['primary_FULL'].get('max_dd', 0):.1f} bp"},
            "report": report, "manifest_data": manifest, "model_data": model_data(index, model_dir, run_dir, spec)}


# ---------------------------------------------------------------- selftest (synthetic only)

def synthetic(n_days, rng):
    """Gold and four other symbols, H1 bars 01:00..22:00 server on weekdays."""
    times = [d + pd.Timedelta(hours=h) for d in pd.bdate_range("2019-01-01", periods=n_days) for h in range(1, 23)]
    t = pd.DatetimeIndex(times)
    frames = {}
    for name in SYMBOLS:
        c = 100 * np.exp(np.cumsum(rng.normal(0, 1e-3, len(t))))
        frames[name] = pd.DataFrame({"TIME_DT": t, "OPEN": np.r_[c[0], c[:-1]], "CLOSE": c, "SPREAD": 20.0})
    return frames


def selftest():
    import tempfile
    rng = np.random.default_rng(0)
    spec = dict(SPEC_DEFAULT)
    frames = synthetic(30, rng)
    rows, drops = build_rows(frames, spec)
    # entry hours only; regular rows exit exactly 4 h later
    assert set(rows["entry_time"].dt.hour) == {5, 9, 13, 17} and drops["kept"] == len(rows) and drops["overnight"] == 0
    assert ((rows["exit_time"] - rows["entry_time"]) == pd.Timedelta(hours=4)).all()
    # features use only bars closed by t: changing every bar after t leaves row t's features unchanged
    t0 = rows["t"].iloc[20]
    future = {k: f.assign(CLOSE=np.where(f["TIME_DT"] > t0, f["CLOSE"] * 1.5, f["CLOSE"])) for k, f in frames.items()}
    r2, _ = build_rows(future, spec)
    assert np.allclose(r2.loc[r2["t"] == t0, FEATURES].to_numpy(), rows.loc[rows["t"] == t0, FEATURES].to_numpy())
    # ...whereas a feature leaking the next bar would change (counterexample)
    g = frames["GOLD"].set_index("TIME_DT")["CLOSE"]
    leak = lambda gg: np.log(gg.shift(-1) / gg).loc[t0]
    assert not np.isclose(leak(g), leak(future["GOLD"].set_index("TIME_DT")["CLOSE"]))
    # a gap inside the hold keeps the trade (no post-entry exclusion); a missing exit bar moves the exit to the next bar
    e0 = rows["entry_time"].iloc[0]
    gap = {k: f[f["TIME_DT"] != e0 + pd.Timedelta(hours=2)] for k, f in frames.items()}
    rg, _ = build_rows(gap, spec)
    assert rg.loc[rg["entry_time"] == e0, "exit_time"].iloc[0] == e0 + pd.Timedelta(hours=4)
    nox = {k: f[f["TIME_DT"] != e0 + pd.Timedelta(hours=4)] for k, f in frames.items()}
    rx, _ = build_rows(nox, spec)
    assert rx.loc[rx["entry_time"] == e0, "exit_time"].iloc[0] == e0 + pd.Timedelta(hours=5)
    # early close after a 17:00 entry: exit at the next session's first bar, overnight
    e17 = rows.loc[rows["entry_time"].dt.hour == 17, "entry_time"].iloc[0]
    early = {k: f[~((f["TIME_DT"] > e17) & (f["TIME_DT"].dt.normalize() == e17.normalize()))] for k, f in frames.items()}
    re_, de = build_rows(early, spec)
    row17 = re_.loc[re_["entry_time"] == e17].iloc[0]
    assert row17["overnight"] and row17["exit_time"] == e17.normalize() + pd.Timedelta(days=1, hours=1) and de["overnight"] == 1
    # M1 spreads at the entry/exit minute; H1 x 1.06 fallback where the minute is missing
    m1 = pd.DataFrame({"TIME_DT": [e0, e0 + pd.Timedelta(minutes=240), e0 + pd.Timedelta(minutes=241)], "SPREAD": [33.0, 44.0, 55.0]})
    ra, fb = attach_m1_spread(rows.iloc[:1], m1, spec)
    assert ra["spr_entry"].iloc[0] == 33.0 and ra["spr_exit"].iloc[0] == 44.0 and fb == {"entry_h1_fallback": 0, "exit_h1_fallback": 0}
    rf, fb = attach_m1_spread(rows.iloc[:1], m1.assign(TIME_DT=m1["TIME_DT"] + pd.Timedelta(minutes=1)), spec)  # a minute late: no match
    assert np.isclose(rf["spr_entry"].iloc[0], 20 * 1.06) and fb == {"entry_h1_fallback": 1, "exit_h1_fallback": 1}
    # H1/M1 source check: equal opens pass, a shifted clock aborts
    r0 = rows.iloc[:50]
    m1o = pd.DataFrame({"TIME_DT": pd.concat([r0["entry_time"], r0["exit_time"]]), "OPEN": np.r_[r0["p_entry"], r0["p_exit"]]})
    m1o = m1o.drop_duplicates("TIME_DT").sort_values("TIME_DT")
    assert source_check(r0, m1o, spec)["share_over_tol"] == 0
    try:
        source_check(r0, m1o.assign(OPEN=m1o["OPEN"].shift(1)), spec)
        raise AssertionError("source check accepted a shifted series")
    except SystemExit:
        pass
    # cost: long pays the entry spread, short the exit spread; overnight longs pay swap, shorts no credit
    one = pd.DataFrame({"ret_bp": [10.0, 10.0], "spr_entry": [10.0, 10.0], "spr_exit": [30.0, 30.0], "p_entry": [2000.0, 2000.0],
                        "entry_time": pd.to_datetime(["2024-03-04 05:00"] * 2), "exit_time": pd.to_datetime(["2024-03-04 09:00"] * 2)})
    nb = net_bp(one, np.array([1, -1]), spec)
    assert np.isclose(nb[0], 10 - (0.121 + 0.085) / 2000 * 1e4) and np.isclose(nb[1], -10 - (0.363 + 0.085) / 2000 * 1e4)
    assert np.isclose(net_bp(one, np.array([1, 1]), spec, 2.0)[0], 10 - (0.242 + 0.085) / 2000 * 1e4)
    on = one.assign(exit_time=pd.to_datetime(["2024-03-05 01:00"] * 2))
    no = net_bp(on, np.array([1, -1]), spec)
    assert np.isclose(no[0], nb[0] - spec["swap_long_bp"]) and np.isclose(no[1], nb[1])
    # daily stats: zero-filled weekdays, annualised from daily sums
    ds = daily_stats([1.0, 1.0, -1.0], pd.Series(pd.to_datetime(["2024-03-04 05:00", "2024-03-04 09:00", "2024-03-06 05:00"])),
                     pd.bdate_range("2024-03-04", "2024-03-08"))
    assert ds["days"] == 5 and ds["days_with_trades"] == 2 and np.isclose(ds["mean_daily_bp"], 0.2) and ds["max_dd"] == -1.0
    # fetch window guard
    check_window(spec)
    for bad in (dict(spec, fetch_end="2026-12-22 00:00"), dict(spec, read_until="2026-12-21")):
        try:
            check_window(bad)
            raise AssertionError("window guard accepted a bad window")
        except SystemExit:
            pass
    # walk-forward: purge boundary, standardisation from training rows only, models saved with hashes
    frames = synthetic(800, np.random.default_rng(1))
    rows, _ = build_rows(frames, spec)
    spec2 = dict(spec, first_eval="2020-06-01", last_eval="2020-08-01")
    with tempfile.TemporaryDirectory() as d:
        run_dir = Path(d)
        (run_dir / "models").mkdir()
        ev, index = walk_forward(rows, spec2, run_dir / "models")
        assert len(index) == 6 and {i["month"] for i in index} == {"2020-06", "2020-07", "2020-08"}
        for i in index:
            m = pd.Timestamp(i["month"] + "-01")
            assert pd.Timestamp(i["train_last_exit"]) <= m - pd.Timedelta(hours=5)
            p = json.loads((run_dir / i["file"]).read_text(encoding="utf-8"))
            tr = rows[(rows["t"] >= pd.Timestamp(spec["train_from"])) & (rows["exit_time"] <= m - pd.Timedelta(hours=5))]
            assert np.allclose(p["mean"], tr[p["features"]].mean().to_numpy()) and i["train_rows"] == len(tr)
            assert hashlib.sha256((run_dir / i["file"]).read_bytes()).hexdigest() == i["sha256"]
        md = model_data(index, run_dir / "models", run_dir, spec2)
        assert (run_dir / "model.sha256").read_text().split()[0] == md["artifact_sha256"] == \
            hashlib.sha256((run_dir / "models" / "index.json").read_bytes()).hexdigest()
        assert ev["entry_time"].min() >= pd.Timestamp("2020-06-01") and ev["entry_time"].max() < pd.Timestamp("2020-09-01")
    # week-block bootstrap brackets a known mean
    x = np.random.default_rng(2).normal(1.0, 1.0, 400)
    ci = block_boot(lambda i: x[i].mean(), week_ids(pd.date_range("2021-01-01", periods=400, freq="D")), 500, 1)
    assert ci[0] < x.mean() < ci[1]
    # decision branches
    assert decide(999, 1, [1, 2], [1, 2], 1, 1, 1, spec) == "inconclusive"
    assert decide(2000, -0.1, [1, 2], [1, 2], 1, 1, 1, spec) == "refuted"
    assert decide(2000, 1, [0.1, 2], [0.1, 2], 1, 1, 1, spec) == "supported"
    for args in (([-0.1, 2], [0.1, 2], 1, 1, 1), ([0.1, 2], [-0.1, 2], 1, 1, 1), ([0.1, 2], [0.1, 2], -1, 1, 1),
                 ([0.1, 2], [0.1, 2], 1, -1, 1), ([0.1, 2], [0.1, 2], 1, 1, -1)):
        assert decide(2000, 1, *args, spec) == "inconclusive"
    print("selftest OK")


def probe():
    """Feasibility only: rows, ranges and usable rows per year; no returns, no predictions."""
    frames, _ = fetch(SPEC_DEFAULT)
    for name, f in frames.items():
        print(name, len(f), f["TIME_DT"].iloc[0], f["TIME_DT"].iloc[-1])
    rows, drops = build_rows(frames, SPEC_DEFAULT)
    print("drops", drops)
    print("rows per year", rows["entry_time"].dt.year.value_counts().sort_index().to_dict())
    print("rows per entry hour", rows["entry_time"].dt.hour.value_counts().sort_index().to_dict())


if __name__ == "__main__":
    {"selftest": selftest, "probe": probe}[sys.argv[1]]()
