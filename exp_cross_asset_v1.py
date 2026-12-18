"""E-0xx experiment module for H-026 (cross-asset information): do the last 1 h and 4 h returns of EURUSD, USDJPY,
US500 and SILVER, added to gold's own, predict GOLD#'s next 4-hour return well enough to trade it net of cost?

Rows: GOLD# H1 bar t (server clock). Features use only bars closed by t's close (bar t itself included); target is
gold's open(t+1) -> open(t+5) log return, entries only at server 05/09/13/17 with t+1..t+5 consecutive bars of
the same day (flat before the daily break: no swap). Ridge (alpha 10, standardised on the training rows only), FULL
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

from exp_intraday_momentum_v1 import block_boot, describe, week_ids

ROOT = Path(__file__).resolve().parent
SYMBOLS = {"GOLD": "GOLD#", "EURUSD": "EURUSD", "USDJPY": "USDJPY", "US500": "US500Cash#", "SILVER": "SILVER#"}
SPEC_DEFAULT = {
    "fetch_start": "2018-12-01 00:00", "fetch_end": "2026-11-10 23:00", "read_until": "2026-11-11",
    "protection_floor": "2026-12-21", "train_from": "2019-01-01", "first_eval": "2021-01-01", "last_eval": "2026-10-01",
    "split": "2024-01-01", "entry_hours": [5, 9, 13, 17], "hold_h": 4, "purge_h": 5, "alpha": 10.0,
    "k": 1.30,  # 1.21 (E-014 tick/bar, M1) x 1.06: H1 SPREAD is the hour's minimum M1 spread (median M1/H1 at entry minutes 1.059, 2025-06..08)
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
    hold, h = spec["hold_h"], pd.Timedelta(hours=1)
    entry, exit_ = t + h, t + hold * h + h
    pos = {v: i for i, v in enumerate(t)}
    consecutive = np.array([all((e + k * h) in pos for k in range(hold + 1)) for e in entry])
    same_day = (entry.normalize() == exit_.normalize())
    in_hours = entry.hour.isin(spec["entry_hours"])
    feat_ok = x[FEATURES].notna().all(axis=1).to_numpy()
    keep = in_hours & consecutive & same_day & feat_ok
    drops = {"gold_bars": int(len(t)), "not_entry_hour": int((~in_hours).sum()),
             "entry_hour_but_gap_or_cross_day": int((in_hours & ~(consecutive & same_day)).sum()),
             "entry_ok_but_missing_feature": int((in_hours & consecutive & same_day & ~feat_ok).sum()),
             "kept": int(keep.sum())}
    r = x[keep].copy()
    e, xx = entry[keep], exit_[keep]
    r["entry_time"], r["exit_time"] = e, xx
    r["p_entry"], r["spr_entry"] = g.loc[e, "OPEN"].to_numpy(), g.loc[e, "SPREAD"].to_numpy()
    r["p_exit"], r["spr_exit"] = g.loc[xx, "OPEN"].to_numpy(), g.loc[xx, "SPREAD"].to_numpy()
    r["ret_bp"] = np.log(r["p_exit"] / r["p_entry"]) * 1e4
    return r.rename_axis("t").reset_index(), drops


def net_bp(rows, side, spec, mult=1.0):
    """Signed net bp: long pays the entry bar's spread, short the exit bar's, once; plus extra_cost (not stressed)."""
    spr = np.where(side > 0, rows["spr_entry"], rows["spr_exit"]) * 0.01 * spec["k"] * mult
    return np.where(side != 0, side * rows["ret_bp"] - (spr + spec["extra_cost"]) / rows["p_entry"] * 1e4, 0.0)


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
            "label_definition": "GOLD# log return open(t+1) -> open(t+5) in bp (regression target)",
            "horizon": "4 H1 bars", "label_tp_sl_semantics": "none: fixed 4-hour hold, no TP/SL",
            "execution_tp_sl_semantics": "sign of prediction, enter at open(t+1), exit at open(t+5); no TP/SL",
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
    if pd.Timestamp(spec["read_until"]) >= pd.Timestamp(spec["protection_floor"]):
        raise SystemExit("read_until reaches the S4 v5 protection floor")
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
    model_dir = run_dir / "models"
    model_dir.mkdir()
    ev, index = walk_forward(rows, spec, model_dir)
    side = {k: np.sign(ev[f"pred_{k}"]).to_numpy() for k in ("FULL", "OWN")}
    net = {k: net_bp(ev, side[k], spec) for k in side}
    net["LONG"] = net_bp(ev, np.ones(len(ev)), spec)
    traded = side["FULL"] != 0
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
           "primary_FULL": {**describe(full), "ci95": ci}, "delta_FULL_minus_OWN": {"mean": float(delta.mean()), "ci95": d_ci},
           "OWN": describe(net["OWN"][side["OWN"] != 0]), "ALWAYS_LONG": describe(net["LONG"]),
           "oos_r2": {k: oos_r2(y, ev[f"pred_{k}"].to_numpy(), ev[f"base_{k}"].to_numpy()) for k in ("FULL", "OWN")},
           "hit_rate": {k: float((np.sign(y) == side[k])[side[k] != 0].mean()) for k in ("FULL", "OWN")},
           "segments": {"2021-2023": describe(full[seg]), "2024-2026-10": describe(full[~seg])},
           "stress_spread": {f"x{m}": v for m, v in stress.items()},
           "by_year": {str(yr): describe(full[years == yr]) for yr in np.unique(years)},
           "by_side": {"long": describe(net["FULL"][side["FULL"] > 0]), "short": describe(net["FULL"][side["FULL"] < 0])},
           "by_entry_hour": {str(hh): describe(full[ev["entry_time"].dt.hour.to_numpy()[traded] == hh])
                             for hh in spec["entry_hours"]}}
    summary = (f"H-026 {outcome}: FULL {len(full)} trades 2021-01..2026-10, net {full.mean():.3f} bp CI "
               f"{[round(v, 3) for v in ci]}; FULL-OWN {delta.mean():.3f} bp CI {[round(v, 3) for v in d_ci]}; "
               f"OOS R2 FULL {res['oos_r2']['FULL']:.4f} OWN {res['oos_r2']['OWN']:.4f}; spread x1.5 {stress[1.5]:.3f} bp")
    report = "\n".join(["# H-026 跨資產資訊（EURUSD、USDJPY、US500、SILVER）→ GOLD# 未來 4 小時", "", summary, "",
                        "成本：多單付進場 bar、空單付出場 bar 的 H1 SPREAD × 0.01 × 1.30（1.21 × H1→進場分鐘的 1.06），另加 0.085 USD/oz 的保守附加成本；"
                        "4 小時內在換日休市前平倉，沒有 swap。",
                        "證據等級：development（2019–2026 的價格已被其他研究看過；這組跨資產特徵沒有被看過）。", "",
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
                               "refuted": "these cross-asset returns carry no tradable 4-hour gold information net of cost",
                               "inconclusive": "evidence insufficient either way; no rule change from this result"}[outcome],
            "metrics": {**res, "mean_r": "n/a (bp per trade)", "trades_per_day": len(full) / max(ev.loc[traded, "entry_time"].dt.normalize().nunique(), 1),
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
    # entry hours only, 4 consecutive same-day bars; 01:00 entries need a 00:00 bar t, absent here
    assert set(rows["entry_time"].dt.hour) == {5, 9, 13, 17} and drops["kept"] == len(rows)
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
    # a gap inside the hold drops the row
    gap = {k: f[f["TIME_DT"] != rows["entry_time"].iloc[0] + pd.Timedelta(hours=2)] for k, f in frames.items()}
    assert build_rows(gap, spec)[1]["entry_hour_but_gap_or_cross_day"] == drops["entry_hour_but_gap_or_cross_day"] + 1
    # cost: long pays the entry spread, short the exit spread
    one = pd.DataFrame({"ret_bp": [10.0, 10.0], "spr_entry": [10.0, 10.0], "spr_exit": [30.0, 30.0], "p_entry": [2000.0, 2000.0]})
    nb = net_bp(one, np.array([1, -1]), spec)
    assert np.isclose(nb[0], 10 - (0.130 + 0.085) / 2000 * 1e4) and np.isclose(nb[1], -10 - (0.390 + 0.085) / 2000 * 1e4)
    assert np.isclose(net_bp(one, np.array([1, 1]), spec, 2.0)[0], 10 - (0.260 + 0.085) / 2000 * 1e4)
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
