"""T-024: H-012 cost calibration (cost only; pre-declared in AGENT_TASKS.md, commit 0ed7c5b).

Reads spreads (ask-bid), tick counts, and OHLC of the spike bar and the bars before it. It never computes a price
change after a spike bar: no reversion, no PnL. MT5 ticks/M1 bars 2023-08-04 .. 2026-09-01 (exclusive, before the
gold_s4_v4 holdout); the H-012 dev-period CSV is read only for SPREAD, TICKVOL and pre-event OHLC.

  python h012_cost_calibration_v1.py fetch     # MT5 -> per-minute tick table cache (read-only, minutes)
  python h012_cost_calibration_v1.py analyze   # cache + CSV -> forward_reports/20261217_t024_h012_cost/
  python h012_cost_calibration_v1.py selftest
"""
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

START, END = "2023-08-04", "2026-09-01"  # END exclusive
CACHE = Path("research_cache/t024")  # v1.1: durable local copy (not in git; sha256 recorded in result.json)
OUT = Path("forward_reports/20261217_t024_h012_cost")
CSV = "GOLD#_M1_201401020000_202605082357.csv"
SESSIONS = {"rollover_23_01": (23, 0, 1), "asia_02_09": tuple(range(2, 10)), "london_10_15": tuple(range(10, 16)),
            "new_york_16_20": tuple(range(16, 21)), "late_21_22": (21, 22)}
HORIZONS = (15, 30, 60)
FULL_YEARS = (2024, 2025)  # tick window 2023-08-04 .. 2026-09-01 covers these calendar years completely
SEED, BOOT = 20261217, 2000


def minute_agg(tm, bid, ask):
    """Per-minute tick stats. Spread in points ((ask-bid)/0.01); zero or crossed quotes are missing."""
    ok = (bid > 0) & (ask > bid)
    tm, bid, ask = tm[ok], bid[ok], ask[ok]
    sp = np.round((ask - bid) / 0.01)
    f = pd.DataFrame({"m": tm // 60000, "sp": sp, "bid": bid})
    g = f.groupby("m", sort=True)
    out = pd.DataFrame({"s_first": g["sp"].first(), "s_min": g["sp"].min(), "s_max": g["sp"].max(),
                        "s_mean": g["sp"].mean(), "n": g["sp"].size(), "bid_first": g["bid"].first()})
    out.index = pd.to_datetime(out.index * 60, unit="s")
    return out


def fetch():
    import MetaTrader5 as mt5
    CACHE.mkdir(parents=True, exist_ok=True)
    assert mt5.initialize(path=r"D:\XM2\terminal64.exe"), mt5.last_error()
    try:
        utc = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
        r = mt5.copy_rates_range("GOLD#", mt5.TIMEFRAME_M1, utc(START) - timedelta(days=3), utc(END))
        bars = pd.DataFrame(r)
        bars["TIME_DT"] = pd.to_datetime(bars["time"], unit="s")
        bars = bars.rename(columns={"open": "OPEN", "high": "HIGH", "low": "LOW", "close": "CLOSE",
                                    "spread": "SPREAD", "tick_volume": "TICKVOL"})
        bars[["TIME_DT", "OPEN", "HIGH", "LOW", "CLOSE", "SPREAD", "TICKVOL"]].to_pickle(CACHE / "bars.pkl")
        d, parts, rows = utc(START), [], 0
        while d < utc(END):
            t = mt5.copy_ticks_range("GOLD#", d, d + timedelta(days=1), mt5.COPY_TICKS_ALL)
            if t is not None and len(t):
                rows += len(t)
                parts.append(minute_agg(t["time_msc"].astype(np.int64), t["bid"], t["ask"]))
            d += timedelta(days=1)
            if d.day == 1:
                print(d.date(), rows, flush=True)
        mins = pd.concat(parts)
        mins = mins[~mins.index.duplicated()]
        mins.to_pickle(CACHE / "minutes.pkl")
        (CACHE / "fetch.json").write_text(json.dumps({"tick_rows": rows, "minutes": len(mins), "bars": len(bars),
                                                     "fetched_utc": datetime.now(timezone.utc).isoformat()}))
    finally:
        mt5.shutdown()


def add_events(b):
    """ATR = mean true range of the 14 bars before t. Spike: |C-O| > 3 ATR; first per 60 min; gap = >5 min since
    previous bar. Uses only bar t and earlier."""
    b = b.sort_values("TIME_DT").reset_index(drop=True)
    pc = b["CLOSE"].shift(1)
    tr = pd.concat([b["HIGH"] - b["LOW"], (b["HIGH"] - pc).abs(), (b["LOW"] - pc).abs()], axis=1).max(axis=1)
    b["ATR"] = tr.rolling(14).mean().shift(1)
    b["MULT"] = (b["CLOSE"] - b["OPEN"]).abs() / b["ATR"]
    b["GAP"] = b["TIME_DT"].diff() > pd.Timedelta(minutes=5)
    raw = (b["MULT"] > 3).to_numpy()
    ev = np.zeros(len(b), bool)
    last = None
    times = b["TIME_DT"].to_numpy()
    for i in np.flatnonzero(raw):
        if last is None or times[i] - last >= np.timedelta64(60, "m"):
            ev[i], last = True, times[i]
    b["RAW_SPIKE"], b["EVENT"] = raw, ev
    return b


def session_of(h):
    for k, hs in SESSIONS.items():
        if h in hs:
            return k
    return "other"


def qstats(x):
    x = pd.Series(x, dtype=float).dropna()
    if not len(x):
        return {"n": 0}
    q = x.quantile([.5, .75, .9, .95, .99]).round(3).tolist()
    return {"n": int(len(x)), "mean": round(float(x.mean()), 3), "p50": q[0], "p75": q[1], "p90": q[2],
            "p95": q[3], "p99": q[4]}


def ratio_of_sums(num, den, day, rng):
    """sum(num)/sum(den) with a day-cluster bootstrap 95% CI."""
    f = pd.DataFrame({"a": num, "b": den, "d": day}).dropna()
    if f.empty or f["b"].sum() <= 0:
        return {"n": 0}
    g = f.groupby("d")[["a", "b"]].sum().to_numpy()
    idx = rng.integers(0, len(g), size=(BOOT, len(g)))
    bs = g[idx, 0].sum(1) / g[idx, 1].sum(1)
    return {"n": int(len(f)), "days": int(len(g)), "ratio": round(float(f["a"].sum() / f["b"].sum()), 4),
            "ci95": [round(float(np.quantile(bs, .025)), 4), round(float(np.quantile(bs, .975)), 4)]}


def cost_table(b, mins):
    """Per bar: entry = next bar, exits = first bar at/after entry + h; first-quote spreads from ticks."""
    # v1.1 (Codex T-024 #1/#2): exact minutes as declared. Entry = the bar at t+1 minute, exit = the bar at
    # t+1+h minutes; a missing minute (data end, weekend, break) leaves the cost missing instead of searching ahead.
    b = b.reset_index(drop=True)
    j = b.join(mins, on="TIME_DT")
    idx = pd.Index(b["TIME_DT"])

    def at(times):
        k = idx.get_indexer(times)
        return k, k >= 0

    b["ENTRY_T"] = b["TIME_DT"] + pd.Timedelta(minutes=1)
    k, ok = at(b["ENTRY_T"])
    pick = lambda col, k, ok: np.where(ok, col.to_numpy(float)[np.where(ok, k, 0)], np.nan)
    b["ENTRY_BAR_SPREAD"] = pick(b["SPREAD"], k, ok)
    b["ENTRY_Q"], b["ENTRY_MEAN"], b["ENTRY_MAX"] = (pick(j[c], k, ok) for c in ("s_first", "s_mean", "s_max"))
    b["T_Q_MEAN"], b["T_N"] = j["s_mean"].to_numpy(), j["n"].to_numpy()
    for h in HORIZONS:
        k, ok = at(b["ENTRY_T"] + pd.Timedelta(minutes=h))
        b[f"EXIT{h}_Q"] = pick(j["s_first"], k, ok)
        b[f"EXIT{h}_BAR_SPREAD"] = pick(b["SPREAD"], k, ok)
        # Post-hoc sensitivity (not declared; H-012 draft's exit rule): first bar at/after the target, at most
        # 180 min late (crosses the ~1 h daily break, never a weekend), missing past the data end.
        target = (b["ENTRY_T"] + pd.Timedelta(minutes=h)).to_numpy()
        k = np.searchsorted(b["TIME_DT"].to_numpy(), target)
        inside = k < len(b)
        kk = np.where(inside, k, 0)
        ok = inside & ~np.isnan(b["ENTRY_BAR_SPREAD"].to_numpy()) & \
            ((b["TIME_DT"].to_numpy()[kk] - target) <= np.timedelta64(180, "m"))
        b[f"EXIT{h}S_Q"] = pick(j["s_first"], kk, ok)
        b[f"EXIT{h}S_BAR_SPREAD"] = pick(b["SPREAD"], kk, ok)
    return b


def alignment(b, mins, csv):
    j = b.join(mins, on="TIME_DT", how="inner")
    j = j[j["SPREAD"] > 0]
    ov = b.merge(csv, on="TIME_DT", suffixes=("", "_csv"))
    return {"minutes_with_ticks": int(len(j)),
            "bar_spread_eq_tick_min": round(float((j["SPREAD"] == j["s_min"]).mean()), 4),
            "bar_open_eq_first_bid": round(float((np.abs(j["OPEN"] - j["bid_first"]) < 0.005).mean()), 4),
            "csv_overlap_minutes": int(len(ov)),
            "csv_spread_eq_mt5": round(float((ov["SPREAD"] == ov["SPREAD_csv"]).mean()), 4),
            "csv_open_eq_mt5": round(float((np.abs(ov["OPEN"] - ov["OPEN_csv"]) < 0.005).mean()), 4)}


def low_liquidity(recent, csv_dev):
    """Hours whose median ticks/minute <= 50% of the all-open-hours median, in every full year of both windows."""
    res, flags = {}, {}
    for name, f, col in (("ticks_2023_2026", recent, "T_N"), ("tickvol_2018_10_2022", csv_dev, "TICKVOL")):
        f = f[f[col] > 0]
        for y, g in f.groupby(f["TIME_DT"].dt.year):
            if name.startswith("ticks") and y not in FULL_YEARS:  # declared: every full tick year; every bar year
                continue
            base = g[col].median()
            hm = g.groupby(g["TIME_DT"].dt.hour)[col].median()
            res[f"{name}_{y}"] = {"overall_median": float(base), "hour_ratio": (hm / base).round(3).to_dict()}
            flags[f"{name}_{y}"] = set(hm.index[hm <= 0.5 * base])
            fri = g[g["TIME_DT"].dt.dayofweek == 4]
            res[f"{name}_{y}"]["friday_hour_ratio"] = (fri.groupby(fri["TIME_DT"].dt.hour)[col].median()
                                                     / base).round(3).to_dict()
    common = set.intersection(*flags.values()) if flags else set()
    rule = "ratio<=0.5 in every full year"
    if not common:
        rank = {k: set(pd.Series(v["hour_ratio"]).nsmallest(3).index) for k, v in res.items()}
        common, rule = set.intersection(*rank.values()), "fallback: lowest 3 hours in every full year"
    return {"rule": rule, "hours": sorted(int(h) for h in common), "per_year": res}


def dev_start(csv):
    c = csv[(csv["TIME_DT"] >= "2018-01-01") & (csv["TIME_DT"] < "2023-01-01")]
    m = c.groupby(c["TIME_DT"].dt.to_period("M"))["SPREAD"].apply(lambda s: float((s <= 0).mean()))
    ok = (m <= 0.01).to_numpy()
    tail_ok = np.flip(np.cumprod(np.flip(ok)))  # month and every later month pass
    first = m.index[np.argmax(tail_ok)] if tail_ok.any() else None
    return {"rule": "first month with SPREAD<=0 share <= 1% and every later month to 2022-12 too",
            "start_month": str(first), "monthly_missing_share": {str(k): round(v, 4) for k, v in m.items()}}


def bar_elevation(b, dev_mask_events, same_month=False):
    """Event t+1 bar SPREAD / median bar SPREAD of same-hour non-event minutes over the window (declared);
    same_month=True is the v1 variant (not declared, kept as sensitivity)."""
    key = lambda t: (t.dt.to_period("M").astype(str) + "_" if same_month else "") + t.dt.hour.astype(str)
    f = b[b["SPREAD"] > 0].copy()
    f["key"] = key(f["TIME_DT"])
    norm = f[~f["EVENT"]].groupby("key")["SPREAD"].median()
    e = b[dev_mask_events].copy()
    e["key"] = key(e["ENTRY_T"])
    r = e["ENTRY_BAR_SPREAD"].where(e["ENTRY_BAR_SPREAD"] > 0) / e["key"].map(norm)
    return qstats(r)


def analyze():
    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    mins = pd.read_pickle(CACHE / "minutes.pkl")
    bars = pd.read_pickle(CACHE / "bars.pkl")
    csv = pd.read_csv(CSV, sep="\t")
    csv.columns = [c.strip("<>") for c in csv.columns]
    csv["TIME_DT"] = pd.to_datetime(csv["DATE"] + " " + csv["TIME"], format="%Y.%m.%d %H:%M:%S")
    csv = csv.rename(columns={"VOL": "VOLUME"})[["TIME_DT", "OPEN", "HIGH", "LOW", "CLOSE", "TICKVOL", "SPREAD"]]
    res = {"meta": {"window": [START, END], "cache_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                                              for p in sorted(CACHE.glob("*.pkl"))},
                    "fetch": json.loads((CACHE / "fetch.json").read_text()), "csv": CSV,
                    "csv_sha256": hashlib.sha256(Path(CSV).read_bytes()).hexdigest(),
                    "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    "command": " ".join(sys.argv), "version": "v1.1",
                    "env": {"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__}}}
    res["alignment"] = al = alignment(bars, mins, csv)
    al["pass"] = all(al[k] >= 0.95 for k in ("bar_spread_eq_tick_min", "bar_open_eq_first_bid", "csv_spread_eq_mt5"))
    if not al["pass"]:
        (OUT / "result.json").write_text(json.dumps(res, indent=1, default=str))
        print("alignment FAIL", al)
        return
    b = cost_table(add_events(bars), mins)
    b = b[(b["TIME_DT"] >= START) & (b["TIME_DT"] < END)].copy()
    b["DAY"] = b["TIME_DT"].dt.normalize()
    b["HOUR"] = b["ENTRY_T"].dt.hour
    b["SESSION"] = b["HOUR"].map(session_of)
    valid = b["ENTRY_Q"].notna() & (b["ENTRY_BAR_SPREAD"] > 0)
    ev = b[b["EVENT"] & ~b["GAP"] & valid]
    near = b["TIME_DT"].map(lambda _: False)  # normal = not within 60 min after a raw spike
    rs = b.loc[b["RAW_SPIKE"], "TIME_DT"]
    near = pd.Series(np.searchsorted(rs.to_numpy(), b["TIME_DT"].to_numpy(), side="right"), index=b.index)
    last_spike = np.r_[np.datetime64("NaT"), rs.to_numpy()][near.to_numpy()]
    b["NEAR_SPIKE"] = (b["TIME_DT"].to_numpy() - last_spike) <= np.timedelta64(60, "m")
    normal = b[~b["EVENT"] & valid]  # declared: every non-event minute
    normal_excl60 = b[~b["NEAR_SPIKE"] & valid]  # v1 control (not declared), kept as sensitivity

    def block(f):
        out = {"entry_quote_pts": qstats(f["ENTRY_Q"]), "entry_bar_pts": qstats(f["ENTRY_BAR_SPREAD"]),
               "entry_ratio_per_trade": qstats(f["ENTRY_Q"] / f["ENTRY_BAR_SPREAD"]),
               "entry_cost_ratio": ratio_of_sums(f["ENTRY_Q"], f["ENTRY_BAR_SPREAD"], f["DAY"], rng),
               "entry_tickmean_over_bar": ratio_of_sums(f["ENTRY_MEAN"], f["ENTRY_BAR_SPREAD"], f["DAY"], rng),
               "entry_max_pts": qstats(f["ENTRY_MAX"])}
        for h in HORIZONS:
            ok = f[f"EXIT{h}_BAR_SPREAD"] > 0
            out[f"exit{h}_quote_pts"] = qstats(f.loc[ok, f"EXIT{h}_Q"])
            out[f"exit{h}_cost_ratio"] = ratio_of_sums(f.loc[ok, f"EXIT{h}_Q"], f.loc[ok, f"EXIT{h}_BAR_SPREAD"],
                                                       f.loc[ok, "DAY"], rng)
            ok = f[f"EXIT{h}S_BAR_SPREAD"] > 0
            out[f"exit{h}_search_quote_pts"] = qstats(f.loc[ok, f"EXIT{h}S_Q"])
            out[f"exit{h}_search_cost_ratio"] = ratio_of_sums(f.loc[ok, f"EXIT{h}S_Q"], f.loc[ok, f"EXIT{h}S_BAR_SPREAD"],
                                                              f.loc[ok, "DAY"], rng)
            out[f"exit{h}_search_ratio_per_trade"] = qstats(f.loc[ok, f"EXIT{h}S_Q"] / f.loc[ok, f"EXIT{h}S_BAR_SPREAD"])
        return out

    res["normal"] = block(normal)
    res["normal_excl_60min_after_spike_sensitivity"] = block(normal_excl60)
    how = lambda f: (f["ENTRY_T"].dt.dayofweek * 24 + f["ENTRY_T"].dt.hour)
    res["hour_of_week"] = {
        "events": {int(k): ratio_of_sums(g["ENTRY_Q"], g["ENTRY_BAR_SPREAD"], g["DAY"], rng)
                   for k, g in ev.groupby(how(ev))},
        "normal": {int(k): {"n": int(len(g)), "ratio": round(float(g["ENTRY_Q"].sum() / g["ENTRY_BAR_SPREAD"].sum()), 4)}
                   for k, g in normal.groupby(how(normal))}}
    res["events"] = block(ev)
    res["events_meta"] = {"events_incl_gap": int((b["EVENT"]).sum()), "gap_events": int((b["EVENT"] & b["GAP"]).sum()),
                          "events_no_entry_quote": int((b["EVENT"] & ~b["GAP"] & ~valid).sum())}
    ev = ev.assign(BIN=pd.cut(ev["MULT"], [3, 4, 6, np.inf], labels=["3-4", "4-6", ">=6"]))
    res["events_by_strength"] = {str(k): block(g) for k, g in ev.groupby("BIN", observed=True)}
    allb = b[valid].assign(BIN=pd.cut(b.loc[valid, "MULT"], [0, 1, 2, 3, 4, 6, np.inf]))
    res["all_bars_by_strength"] = {str(k): {"entry_cost_ratio": ratio_of_sums(g["ENTRY_Q"], g["ENTRY_BAR_SPREAD"],
                                                                              g["DAY"], rng),
                                            "entry_quote_pts": qstats(g["ENTRY_Q"])}
                                   for k, g in allb.groupby("BIN", observed=True)}
    res["events_by_session"] = {k: block(g) for k, g in ev.groupby("SESSION")}
    res["normal_by_session"] = {k: {"entry_quote_pts": qstats(g["ENTRY_Q"]),
                                    "entry_cost_ratio": ratio_of_sums(g["ENTRY_Q"], g["ENTRY_BAR_SPREAD"], g["DAY"], rng)}
                                for k, g in normal.groupby("SESSION")}
    yr = {}
    for y, g in ev.groupby(ev["TIME_DT"].dt.year):
        yr[int(y)] = {"full_year": int(y) in FULL_YEARS,
                      "entry_cost_ratio": ratio_of_sums(g["ENTRY_Q"], g["ENTRY_BAR_SPREAD"], g["DAY"], rng),
                      "entry_quote_pts": qstats(g["ENTRY_Q"])}
    res["events_by_year"] = yr

    # Low-liquidity definition (liquidity and spreads only) and dev start.
    csv_dev = csv[(csv["TIME_DT"] >= "2018-10-01") & (csv["TIME_DT"] < "2023-01-01")]
    res["low_liquidity"] = ll = low_liquidity(b, csv_dev)
    lw = ev[ev["HOUR"].isin(ll["hours"])]
    res["events_low_liquidity"] = block(lw) if len(lw) else {"n": 0}
    res["dev_start"] = ds = dev_start(csv)
    # Event counts in the H-012 dev period (no outcome read) and the cross-period bar-field comparison.
    cd = add_events(csv[csv["TIME_DT"] < "2023-01-01"])
    no_ticks = pd.DataFrame(columns=["s_first", "s_min", "s_max", "s_mean", "n", "bid_first"], dtype=float,
                            index=pd.DatetimeIndex([], name="TIME_DT"))
    cd = cost_table(cd, no_ticks)  # same exact-minute entry/exit rule; bar SPREAD only
    start = pd.Period(ds["start_month"]).start_time if ds["start_month"] != "None" else pd.Timestamp("2018-01-01")
    dmask = (cd["TIME_DT"] >= start) & cd["EVENT"] & ~cd["GAP"]
    res["dev_events"] = {"start": str(start), "all_hours": int(dmask.sum()),
                         "low_liquidity_hours": int((dmask & cd["ENTRY_T"].dt.hour.isin(ll["hours"])).sum())}
    res["transfer"] = {"dev": bar_elevation(cd, dmask), "recent": bar_elevation(b, b["EVENT"] & ~b["GAP"]),
                       "same_month_sensitivity": {"dev": bar_elevation(cd, dmask, True),
                                                  "recent": bar_elevation(b, b["EVENT"] & ~b["GAP"], True)}}
    for h in HORIZONS:
        res["dev_events"][f"low_liquidity_with_entry_and_search_exit{h}"] = int((dmask & cd["ENTRY_T"].dt.hour.isin(ll["hours"])
                                                                                & cd[f"EXIT{h}S_BAR_SPREAD"].notna()).sum())
        res["dev_events"][f"low_liquidity_with_entry_and_exit{h}"] = int((dmask & cd["ENTRY_T"].dt.hour.isin(ll["hours"])
                                                                         & cd["ENTRY_BAR_SPREAD"].notna()
                                                                         & cd[f"EXIT{h}_BAR_SPREAD"].notna()).sum())

    # Pre-declared verdicts.
    e = res["events"]["entry_cost_ratio"]
    full = {y: v for y, v in yr.items() if v["full_year"]}
    dev_r, rec_r = res["transfer"]["dev"]["mean"], res["transfer"]["recent"]["mean"]
    res["verdict"] = {
        "d020_1.21_for_spikes": "reasonable" if e["ci95"][1] <= 1.331 else "underestimates",
        "event_multiplier_base": e["ci95"][1], "event_multiplier_conservative_p90":
            res["events"]["entry_ratio_per_trade"]["p90"],
        "year_stable": all(abs(v["entry_cost_ratio"]["ratio"] / e["ratio"] - 1) <= 0.15 for v in full.values()),
        "transferable_to_2018_2022": abs(dev_r / rec_r - 1) <= 0.25,
        "dev_sample_sufficient": res["dev_events"]["low_liquidity_hours"] >= 200}
    (OUT / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("alignment", "events_meta", "verdict", "dev_events", "low_liquidity")}
                     | {"ll_per_year": None}, default=str)[:4000])


def selftest():
    # minute_agg: two minutes, a crossed quote dropped; spreads in points.
    tm = np.array([0, 10_000, 30_000, 60_000, 61_000])
    bid = np.array([100.0, 100.0, 100.0, 100.0, 100.0])
    ask = np.array([100.2, 100.3, 99.9, 100.25, 100.35])
    m = minute_agg(tm, bid, ask)
    assert m["s_first"].tolist() == [20, 25] and m["s_min"].tolist() == [20, 25] and m["n"].tolist() == [2, 2], m
    assert m["s_max"].tolist() == [30, 35]
    # add_events: spike on bar 20 uses ATR of bars 6..19 only; second spike within 60 min is not an event.
    n = 40
    t = pd.date_range("2024-01-02", periods=n, freq="1min")
    o = np.full(n, 100.0); c = o + 0.1; h = c + 0.0; lo = o - 0.0
    c[20], h[20] = 101.0, 101.0
    c[25], h[25] = 102.0, 102.0
    b = add_events(pd.DataFrame({"TIME_DT": t, "OPEN": o, "HIGH": h, "LOW": lo, "CLOSE": c}))
    assert b["EVENT"].sum() == 1 and b.loc[20, "EVENT"] and b.loc[25, "RAW_SPIKE"]
    assert abs(b.loc[20, "ATR"] - 0.1) < 1e-9  # not polluted by bar 20 itself
    # ratio_of_sums
    r = ratio_of_sums(np.array([2.0, 4.0]), np.array([1.0, 2.0]), np.array([1, 2]), np.random.default_rng(0))
    assert r["ratio"] == 2.0 and r["ci95"] == [2.0, 2.0]
    # cost_table exact minutes (Codex T-024 #1): data end and a weekend leave the cost missing.
    tt = pd.to_datetime(["2024-01-05 23:57", "2024-01-05 23:58", "2024-01-08 01:00", "2024-01-08 01:01"])
    bb = pd.DataFrame({"TIME_DT": tt, "SPREAD": [10, 11, 12, 13]})
    mm = pd.DataFrame({"s_first": [20.0, 21, 22, 23], "s_min": 0.0, "s_max": 0.0, "s_mean": 0.0, "n": 1,
                       "bid_first": 0.0}, index=pd.DatetimeIndex(tt, name="TIME_DT"))
    ct = cost_table(bb, mm)
    assert ct["ENTRY_Q"].tolist()[0] == 21 and np.isnan(ct["ENTRY_Q"].iloc[1]) and np.isnan(ct["ENTRY_Q"].iloc[3])
    assert ct["ENTRY_Q"].iloc[2] == 23 and ct[[f"EXIT{h}_Q" for h in HORIZONS]].isna().all().all()
    t3 = pd.to_datetime(["2024-01-02 23:00"]).append(pd.date_range("2024-01-02 23:01", "2024-01-02 23:58", freq="min"))
    t3 = t3.append(pd.date_range("2024-01-03 01:00", periods=5, freq="min"))
    b3 = pd.DataFrame({"TIME_DT": t3, "SPREAD": 10})
    m3 = pd.DataFrame({"s_first": 30.0, "s_min": 0.0, "s_max": 0.0, "s_mean": 0.0, "n": 1, "bid_first": 0.0},
                      index=pd.DatetimeIndex(t3, name="TIME_DT"))
    c3 = cost_table(b3, m3)
    assert np.isnan(c3.loc[0, "EXIT60_Q"]) and c3.loc[0, "EXIT60S_Q"] == 30  # 00:01 target -> 01:00 reopen
    assert np.isnan(c3["EXIT60S_Q"].iloc[-2])  # past data end
    assert np.isnan(ct["EXIT15S_Q"].iloc[0])  # Friday 23:58 entry: Monday is a weekend away
    print("selftest OK")


if __name__ == "__main__":
    {"fetch": fetch, "analyze": analyze, "selftest": selftest}[sys.argv[1]]()
