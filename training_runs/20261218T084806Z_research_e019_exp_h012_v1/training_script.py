"""H-012 experiment module (draft v4, H012_PREREG_DRAFT_V1.md): low-liquidity single-bar spikes (> 3 ATR) partly
revert within 60 minutes net of estimated spread cost. Dev period 2018-11-01 .. 2022-12-31, GOLD# M1 CSV.

Run only through research_run_v1.py after preregistration and reviews (the user starts it). Self-test on synthetic
bars only:  python exp_h012_v1.py selftest

Costs are ESTIMATED: historical bar SPREAD (points) x 0.01 x a multiplier calibrated on 2023-08..2026-08 ticks (T-024)
+ 0.085 per round trip. A long (after a down spike) pays the entry minute's spread, a short pays the exit minute's
(bid-priced bars). These are not the historical tick costs.
"""
import hashlib
import json
import sys

import numpy as np
import pandas as pd

from h012_cost_calibration_v1 import add_events

SPEC_DEFAULT = {
    "csv": "GOLD#_M1_201401020000_202605082357.csv", "load_start": "2018-10-31", "dev_start": "2018-11-01", "dev_end": "2023-01-01",
    "data_end": "2023-01-08", "hours": [23, 0, 1], "horizons": [15, 30, 60], "primary_horizon": 60,
    "max_exit_delay_min": 180, "gap_min": 5, "extra_cost": 0.085, "min_events": 200,
    "mult_base": {"entry": 1.54, "15": 1.63, "30": 1.98, "60": 2.06},
    "mult_conservative": {"entry": 2.06, "15": 2.11, "30": 3.22, "60": 3.88},
    "mult_d020": 1.21, "stress_s2": 1.5, "stress_s5": 2.0, "bootstrap_draws": 2000, "seed": 20261217,
    # swap (T-026 rates: symbol_info swap_long -74.84 / swap_short +17.79 points per night over close 4449.02), as a
    # constant share of the entry price; charged when the hold crosses server 00:00, x3 into Thursday (Wed night)
    "swap_long_bp": -74.84 * 0.01 / 4449.02 * 1e4, "swap_short_bp": 17.79 * 0.01 / 4449.02 * 1e4,
}


def load_csv(path, start, end):
    """Bars in [start, end) server time; start = one day before dev_start, enough for ATR(14) and the 60-minute
    event de-duplication, so nothing before it reaches the statistics."""
    f = pd.read_csv(path, sep="\t")
    f.columns = [c.strip("<>") for c in f.columns]
    f["TIME_DT"] = pd.to_datetime(f["DATE"] + " " + f["TIME"], format="%Y.%m.%d %H:%M:%S")
    f = f[(f["TIME_DT"] >= pd.Timestamp(start)) & (f["TIME_DT"] < pd.Timestamp(end))]
    return f[["TIME_DT", "OPEN", "HIGH", "LOW", "CLOSE", "SPREAD"]].reset_index(drop=True)


def build_events(bars, spec):
    """One row per usable event: direction, entry/exit prices and spreads per horizon. Uses OHLC of the spike bar
    and before for the event, the entry bar open and the exit bar open for the reversion."""
    b = add_events(bars)
    t = b["TIME_DT"].to_numpy("datetime64[ns]")
    idx = pd.Index(b["TIME_DT"])
    ev = b[b["EVENT"] & ~b["GAP"]].copy()
    ev["ENTRY_T"] = ev["TIME_DT"] + pd.Timedelta(minutes=1)
    k = idx.get_indexer(ev["ENTRY_T"])
    ev = ev[(k >= 0)].copy()
    k = k[k >= 0]
    ev["k_entry"] = k
    ev = ev[(ev["ENTRY_T"] >= spec["dev_start"]) & (ev["ENTRY_T"] < spec["dev_end"])
            & ev["ENTRY_T"].dt.hour.isin(spec["hours"])].copy()
    ev["DIR"] = -np.sign(ev["CLOSE"] - ev["OPEN"])
    ev["ENTRY_PX"] = b["OPEN"].to_numpy()[ev["k_entry"]]
    ev["ENTRY_SPREAD"] = b["SPREAD"].to_numpy(float)[ev["k_entry"]]
    for h in spec["horizons"]:
        target = (ev["ENTRY_T"] + pd.Timedelta(minutes=h)).to_numpy("datetime64[ns]")
        j = np.searchsorted(t, target)
        ok = j < len(t)
        jj = np.where(ok, j, 0)
        ok &= (t[jj] - target) <= np.timedelta64(spec["max_exit_delay_min"], "m")
        ev[f"EXIT{h}_PX"] = np.where(ok, b["OPEN"].to_numpy()[jj], np.nan)
        ev[f"EXIT{h}_SPREAD"] = np.where(ok, b["SPREAD"].to_numpy(float)[jj], np.nan)
        exit_t = pd.Series(t[jj], index=ev.index)
        nights = (exit_t.dt.normalize() - ev["ENTRY_T"].dt.normalize()).dt.days.clip(lower=0)
        triple = (exit_t.dt.dayofweek == 3) & (nights >= 1)  # the Wed->Thu rollover charges three nights
        ev[f"EXIT{h}_NIGHTS"] = np.where(ok, nights + 2 * triple, np.nan)
        ev[f"EXIT{h}_T"] = exit_t.where(ok)
    ev["DAY"] = ev["TIME_DT"].dt.normalize()  # bootstrap cluster = event (spike bar) day, as the draft says
    return ev.reset_index(drop=True)


def net(ev, h, m_entry, m_exit, extra, swap=None, swap_mult=1.0):
    """Net reversion in USD/oz. swap = (long_bp, short_bp): signed carry per night as a share of the entry price
    (negative = paid), times nights crossed (x3 into Thursday) and swap_mult."""
    gross = ev["DIR"] * (ev[f"EXIT{h}_PX"] - ev["ENTRY_PX"])
    spread = np.where(ev["DIR"] > 0, ev["ENTRY_SPREAD"] * m_entry, ev[f"EXIT{h}_SPREAD"] * m_exit)
    paid_spread = np.where(ev["DIR"] > 0, ev["ENTRY_SPREAD"], ev[f"EXIT{h}_SPREAD"])
    cost = np.where(paid_spread > 0, spread * 0.01 + extra, np.nan)  # missing spread -> excluded, counted
    carry = 0.0
    if swap is not None:
        bp = np.where(ev["DIR"] > 0, swap[0], swap[1]) * 1e-4
        carry = bp * ev["ENTRY_PX"] * ev[f"EXIT{h}_NIGHTS"].fillna(0) * swap_mult
    return gross - cost + carry, gross


def boot_ci(x, day, draws, seed):
    f = pd.DataFrame({"x": x, "d": day}).dropna()
    g = f.groupby("d")["x"].agg(["sum", "count"]).to_numpy()
    if len(g) == 0:
        return {"n": 0, "days": 0, "mean": None, "ci95": None}
    rng = np.random.default_rng(seed)
    k = rng.integers(0, len(g), size=(draws, len(g)))
    bs = g[k, 0].sum(1) / g[k, 1].sum(1)
    # full precision: decisions compare these with 0; round only for display
    return {"n": int(len(f)), "days": int(len(g)), "mean": float(f["x"].mean()),
            "ci95": [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))]}


def break_even_m(ev, h, spec):
    mb = spec["mult_base"]
    sw = (spec["swap_long_bp"], spec["swap_short_bp"])  # spread multipliers scale with m, swap stays at base
    f = lambda m: np.nanmean(net(ev, h, mb["entry"] * m, mb[str(h)] * m, spec["extra_cost"], sw)[0])
    if len(ev) == 0:
        return {"status": "not_estimable_empty_sample", "m": None}
    if f(0.0) <= 0:  # m = 0 removes the spread only; 0.085 and swap remain
        return {"status": "non_positive_at_zero_spread_multiplier", "m": None}
    if f(10.0) > 0:
        return {"status": "still_positive_at_10", "m": None}
    lo, hi = 0.0, 10.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    return {"status": "root", "m": (lo + hi) / 2}


def base_net(e, h, spec):
    mb = spec["mult_base"]
    return net(e, h, mb["entry"], mb[str(h)], spec["extra_cost"], (spec["swap_long_bp"], spec["swap_short_bp"]))[0]


def path_metrics(x, exit_times, days, years):
    """One unit (1 oz) per event, booked on its exit time (server date), base cost. days = every server date with a
    bar in the evaluation window (Saturday server minutes included) plus any later exit date; years = evaluation
    window length (dev_start..dev_end). max_dd is the
    drawdown of realized (closed-event) equity; open-position marks are not included. Events are >= 60 min apart
    and exit at the first bar at/after +60, so holds do not overlap."""
    s = pd.Series(np.asarray(x, float), index=pd.DatetimeIndex(exit_times)).dropna().sort_index()
    if s.empty:
        return {"sharpe_daily_ann": None, "max_dd_realized": None, "calmar": None, "total": None}
    eq = s.cumsum()
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq.to_numpy()])[1:]).min())
    # calendar = server dates with bars in the evaluation window, plus any later date on which an exit actually fell
    cal = pd.DatetimeIndex(days).union(pd.DatetimeIndex(s.index.normalize().unique()))
    d = s.groupby(s.index.normalize()).sum().reindex(cal, fill_value=0.0)
    assert abs(d.sum() - s.sum()) < 1e-9, "an exit fell outside the trading-day calendar"
    sd = d.std(ddof=1)
    return {"sharpe_daily_ann": float(d.mean() / sd * np.sqrt(len(d) / years)) if sd > 0 else None,
            "max_dd_realized": dd, "calmar": float(s.sum() / years / -dd) if dd < 0 else None, "total": float(s.sum()),
            "calendar_days_with_bars": int(len(d))}


def evaluate(ev, spec, drift60=None, days=None):
    h0, mb, mc = spec["primary_horizon"], spec["mult_base"], spec["mult_conservative"]
    # effective sample (fixed before any result): an exit AND a positive paid spread at EVERY horizon, so all
    # scenarios and horizons use the same rows
    has_exit = np.ones(len(ev), bool)
    has_cost = np.ones(len(ev), bool)
    for h in spec["horizons"]:
        has_exit &= ev[f"EXIT{h}_PX"].notna().to_numpy()
        paid = np.where(ev["DIR"] > 0, ev["ENTRY_SPREAD"], ev[f"EXIT{h}_SPREAD"])
        has_cost &= np.isfinite(paid) & (paid > 0)
    e = ev[has_exit & has_cost].reset_index(drop=True)
    res = {"events_low_liquidity": int(len(ev)), "events_with_exit_all_horizons": int(has_exit.sum()),
           "events_exit_without_cost": int((has_exit & ~has_cost).sum()), "effective_events": int(len(e))}
    res["underpowered"] = res["effective_events"] < spec["min_events"]
    if len(e) == 0:
        res.update(outcome="inconclusive", cost_dependent=None, signs_by_cost=None, note="empty effective sample")
        return res
    sw = (spec["swap_long_bp"], spec["swap_short_bp"])
    # (entry mult, exit mults, swap pair, swap multiplier); conservative: swap paid x2 on longs, no short credit
    scen = {"base": (mb["entry"], mb, sw, 1.0), "conservative": (mc["entry"], mc, (sw[0], 0.0), 2.0),
            "S1_d020": (spec["mult_d020"], {str(h): spec["mult_d020"] for h in spec["horizons"]}, sw, 1.0),
            "S2_base_x1.5": (mb["entry"] * spec["stress_s2"], {str(h): mb[str(h)] * spec["stress_s2"] for h in spec["horizons"]}, sw, 1.0),
            "S4_base_no_swap": (mb["entry"], mb, None, 1.0),
            "S5_base_x2": (mb["entry"] * spec["stress_s5"], {str(h): mb[str(h)] * spec["stress_s5"] for h in spec["horizons"]}, sw, 1.0)}
    table = {}
    for name, (me, mx, swp, sm) in scen.items():
        table[name] = {}
        for h in spec["horizons"]:
            n_, g_ = net(e, h, me, mx[str(h)], spec["extra_cost"], swp, sm)
            table[name][str(h)] = boot_ci(n_, e["DAY"], spec["bootstrap_draws"], spec["seed"])
            table[name][str(h)]["missing_cost"] = int(np.isnan(n_).sum() - np.isnan(g_).sum())
    gross = {str(h): boot_ci(e["DIR"] * (e[f"EXIT{h}_PX"] - e["ENTRY_PX"]), e["DAY"], spec["bootstrap_draws"], spec["seed"])
             for h in spec["horizons"]}
    atr = {str(h): boot_ci(base_net(e, h, spec) / e["ATR"], e["DAY"],
                           spec["bootstrap_draws"], spec["seed"]) for h in spec["horizons"]}
    res.update({"net": table, "gross": gross, "net_base_in_atr": atr, "break_even_m": break_even_m(e, h0, spec),
                "by_direction_base": {d: boot_ci(base_net(e[e["DIR"] == s], h0, spec),
                                                 e.loc[e["DIR"] == s, "DAY"], spec["bootstrap_draws"], spec["seed"])
                                      for d, s in (("long_after_down", 1), ("short_after_up", -1))},
                "by_year_base": {int(y): boot_ci(base_net(g, h0, spec), g["DAY"],
                                                 spec["bootstrap_draws"], spec["seed"])
                                 for y, g in e.groupby(e["ENTRY_T"].dt.year)}})
    if days is None:  # selftest: calendar from the events themselves
        days = pd.DatetimeIndex(sorted(set(e["ENTRY_T"].dt.normalize()) | set(e[f"EXIT{h0}_T"].dt.normalize())))
    years = (pd.Timestamp(spec["dev_end"]) - pd.Timestamp(spec["dev_start"])).days / 365.25
    res["path_base"] = path_metrics(base_net(e, h0, spec), e[f"EXIT{h0}_T"], days, years)
    res["swap_nights_share"] = float((e[f"EXIT{h0}_NIGHTS"] > 0).mean()) if len(e) else None
    if drift60 is not None:  # control: unconditional 60-min drift of low-liquidity minutes, signed by DIR
        g0 = e["DIR"] * (e[f"EXIT{h0}_PX"] - e["ENTRY_PX"] - drift60)
        res["directional_benchmark"] = {"drift60_usd": float(drift60),
                                        "gross_drift_adjusted": boot_ci(g0, e["DAY"], spec["bootstrap_draws"], spec["seed"])}
    b, c = table["base"][str(h0)], table["conservative"][str(h0)]
    if res["underpowered"]:
        outcome = "inconclusive"  # ledger outcome; underpowered is reported as a flag and quality condition
    elif b["mean"] <= 0:
        outcome = "refuted"
    elif b["ci95"][0] > 0 and c["mean"] > 0:
        outcome = "supported"
    else:
        outcome = "inconclusive"
    signs = {k: (table[k][str(h0)]["mean"] or 0.0) > 0 for k in table}
    res["outcome"] = outcome
    res["cost_dependent"] = len(set(signs.values())) > 1
    res["signs_by_cost"] = signs
    return res


def drift_control(bars, ev, spec):
    """Mean open-to-open return from t+1 to the first bar at/after t+1+h0 (<= max delay) over all non-gap,
    non-event minutes whose entry minute is in the low-liquidity hours of the dev window."""
    b = add_events(bars)
    t = b["TIME_DT"].to_numpy("datetime64[ns]")
    o = b["OPEN"].to_numpy(float)
    entry_t = b["TIME_DT"] + pd.Timedelta(minutes=1)
    k = pd.Index(b["TIME_DT"]).get_indexer(entry_t)
    m = ((k >= 0) & ~b["EVENT"].to_numpy() & ~b["GAP"].to_numpy() & entry_t.dt.hour.isin(spec["hours"]).to_numpy()
         & (entry_t >= spec["dev_start"]).to_numpy() & (entry_t < spec["dev_end"]).to_numpy())
    kk = k[m]
    target = (entry_t[m] + pd.Timedelta(minutes=spec["primary_horizon"])).to_numpy("datetime64[ns]")
    j = np.searchsorted(t, target)
    ok = j < len(t)
    jj = np.where(ok, j, 0)
    ok &= (t[jj] - target) <= np.timedelta64(spec["max_exit_delay_min"], "m")
    return float(np.mean(o[jj[ok]] - o[kk[ok]]))


def run(run_dir, spec, trials):
    spec = {**SPEC_DEFAULT, **spec}
    bars = load_csv(spec["csv"], spec["load_start"], spec["data_end"])
    ev = build_events(bars, spec)
    in_eval = (bars["TIME_DT"] >= spec["dev_start"]) & (bars["TIME_DT"] < spec["dev_end"])
    days = pd.DatetimeIndex(sorted(bars.loc[in_eval, "TIME_DT"].dt.normalize().unique()))  # evaluation window only
    res = evaluate(ev, spec, drift_control(bars, ev, spec), days)
    h0 = str(spec["primary_horizon"])
    if "net" not in res:  # empty effective sample
        res["net"] = {k: {h0: {"mean": None, "ci95": None}} for k in ("base", "conservative", "S1_d020", "S2_base_x1.5")}
        res["break_even_m"] = {"status": "not_estimable_empty_sample", "m": None}
    b = res["net"]["base"][h0]
    r4 = lambda x: None if x is None else round(x, 4)
    summary = (f"H-012 {res['outcome']}{' (underpowered)' if res['underpowered'] else ''}: {res['effective_events']} "
               f"events (low-liquidity 23/0/1, 2018-11..2022), 60-min mean net reversion with ESTIMATED cost base "
               f"{r4(b['mean'])} (CI {[r4(x) for x in b['ci95'] or []]}), conservative {r4(res['net']['conservative'][h0]['mean'])}, "
               f"D-020 1.21 {r4(res['net']['S1_d020'][h0]['mean'])}, base x1.5 {r4(res['net']['S2_base_x1.5'][h0]['mean'])}; "
               f"break-even multiplier scale {res['break_even_m']}; cost_dependent {res['cost_dependent']}")
    report = "\n".join(["# H-012 low-liquidity spike reversion", "", summary, "",
                        "Costs are estimated (recent tick multipliers x historical bar SPREAD), not historical tick costs.",
                        "Evidence class: development (2018-2022 prices were inspected by other studies).", "",
                        "```json", json.dumps(res, indent=1, default=str), "```"])
    sha = hashlib.sha256(open(spec["csv"], "rb").read()).hexdigest()
    # server time is UTC+2 in winter / UTC+3 in summer (EET/EEST); every boundary used here (Oct 31, Nov 1, Jan 1,
    # Jan 8) and the data start/end fall in winter, so *_utc = server - 2 h. Server-time values are kept alongside.
    to_utc = lambda s: (pd.Timestamp(s) - pd.Timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = {"symbols": ["GOLD#"], "data_sources": [spec["csv"]], "source_files": [{"path": spec["csv"], "sha256": sha, "retention_status": "local_only_not_durable (gitignored; identity by sha256)"}],
                "timezone": "bars in MT5 server time (UTC+2 winter / UTC+3 summer); *_utc fields converted with UTC+2 "
                            "(all boundaries are in winter); *_server fields keep server time",
                "data_start_utc": to_utc(bars["TIME_DT"].iloc[0]), "data_end_utc": to_utc(bars["TIME_DT"].iloc[-1]),
                "data_start_server": str(bars["TIME_DT"].iloc[0]), "data_end_server": str(bars["TIME_DT"].iloc[-1]),
                "other_inputs": {"spread_multipliers": "T-024 v1.1, ticks 2023-08-07..2026-08 (after the evaluation window)",
                                 "swap_rates": "T-026 symbol_info snapshot 2026-12-17 (swap_long -74.84, swap_short 17.79 points, ref close 4449.02); "
                                               "O-016 found swap_mode=DISABLED on the demo account at that time, so base swap is an assumption and S4 is the no-swap case"},
                "ranges": {"source_file": "2014-01-02 .. 2026-05-08 (file name); only the loaded range is read",
                           "loaded": [str(bars["TIME_DT"].iloc[0]), str(bars["TIME_DT"].iloc[-1]), int(len(bars))],
                           "warmup_before_eval": [str(bars["TIME_DT"].iloc[0]), spec["dev_start"], int((bars["TIME_DT"] < spec["dev_start"]).sum())],
                           "event_entry_eval": [spec["dev_start"], spec["dev_end"], int(in_eval.sum())],
                           "exit_tail_after_eval": [spec["dev_end"], spec["data_end"], int((bars["TIME_DT"] >= spec["dev_end"]).sum())],
                           "warmup_use": "ATR(14) and spike detection need prior bars only; no outcome before dev_start is read"},
                "train_start_utc": "not_applicable_no_training", "train_end_utc": "not_applicable_no_training",
                "train_rows": "not_applicable_no_training", "validation_start_utc": "not_applicable_no_training",
                "validation_end_utc": "not_applicable_no_training", "validation_rows": "not_applicable_no_training",
                "test_start_utc": to_utc(spec["dev_start"]), "test_end_utc": to_utc(spec["dev_end"]), "test_rows": int(in_eval.sum()),
                "test_start_server": spec["dev_start"], "test_end_server": spec["dev_end"],
                "purge_details": "not_applicable_no_training", "embargo_details": "not_applicable_no_training",
                "raw_snapshot_retained": False,
                "raw_snapshot_note": "NOT durably retained: local file only (gitignored GOLD#_*.csv in the repo folder); identity by sha256; a durable copy needs the user (pending)",
                "reproducibility_claim": "reproducible only while the CSV with this sha256 is kept",
                "mt5_fetch": {"used": False, "not_applicable_reason": "CSV input"}}
    return {"outcome": res["outcome"], "evidence_class": "development", "summary": summary,
            "failure_cause": "none" if res["outcome"] == "supported" else "information",
            "lessons": f"low-liquidity spike reversion net of estimated cost: {res['outcome']}",
            "next_questions": "freeze the rule and record a new forward start" if res["outcome"] == "supported"
                              else "spike reversion at low liquidity does not cover estimated cost",
            "metrics": {**res, "mean_r": "n/a"}, "report": report, "manifest_data": manifest,
            "model_note": "no model; fixed event rule"}


def selftest():
    n = 300
    t = pd.date_range("2019-03-05 22:00", periods=n, freq="min")
    o = np.full(n, 1300.0); c = o + 0.01; hi = o + 0.05; lo = o - 0.05
    sp = np.full(n, 20.0)
    i = 70  # 23:10 entry minute 23:11 -> low liquidity
    c[i], lo[i] = 1297.0, 1296.9  # down spike
    o[i + 1:] = 1297.0; c[i + 1:] = 1297.0; hi[i + 1:] = 1297.05; lo[i + 1:] = 1296.95
    o[i + 1 + 60:] = 1298.0; c[i + 1 + 60:] = 1298.0; hi[i + 1 + 60:] = 1298.05; lo[i + 1 + 60:] = 1297.95
    bars = pd.DataFrame({"TIME_DT": t, "OPEN": o, "HIGH": hi, "LOW": lo, "CLOSE": c, "SPREAD": sp})
    spec = {**SPEC_DEFAULT, "dev_start": "2019-01-01", "dev_end": "2020-01-01", "min_events": 1, "bootstrap_draws": 10}
    ev = build_events(bars, spec)
    assert len(ev) == 1 and ev.loc[0, "DIR"] == 1 and ev.loc[0, "ENTRY_PX"] == 1297.0, ev
    assert ev.loc[0, "EXIT60_PX"] == 1298.0
    n60, g60 = net(ev, 60, 1.54, 2.06, 0.085)
    assert abs(g60[0] - 1.0) < 1e-9 and abs(n60[0] - (1.0 - (20 * 1.54 * 0.01 + 0.085))) < 1e-9  # long pays entry
    ev2 = ev.copy(); ev2["DIR"] = -1
    n60s, _ = net(ev2, 60, 1.54, 2.06, 0.085)
    assert abs(n60s[0] - (-1.0 - (20 * 2.06 * 0.01 + 0.085))) < 1e-9  # short pays exit spread
    r = evaluate(ev, spec)
    assert r["outcome"] in ("supported", "inconclusive") and r["effective_events"] == 1
    # swap: a long crossing server midnight pays one night; into Thursday three nights; shorts are credited
    sw = (-2.0, 1.0)
    one = ev.copy(); one["EXIT60_NIGHTS"] = 1.0
    nl, _ = net(one, 60, 1.54, 2.06, 0.085, sw)
    assert abs(nl[0] - (n60[0] - 2.0e-4 * 1297.0)) < 1e-9
    one["DIR"] = -1
    ns, _ = net(one, 60, 1.54, 2.06, 0.085, sw)
    assert abs(ns[0] - (n60s[0] + 1.0e-4 * 1297.0)) < 1e-9
    assert ev.loc[0, "EXIT60_NIGHTS"] == 1  # 23:11 entry, exit 00:11 next day (Wednesday)
    wed = bars.copy(); wed["TIME_DT"] = wed["TIME_DT"] + pd.Timedelta(days=1)  # Wed 23:11 -> Thu 00:11
    assert build_events(wed, spec).loc[0, "EXIT60_NIGHTS"] == 3
    assert build_events(wed, spec).loc[0, "EXIT15_NIGHTS"] == 0  # 23:26 exit, same day
    # decisions use full precision: a tiny positive mean is not "refuted"
    tiny = pd.DataFrame({"DIR": [1.0] * 4, "ENTRY_PX": [100.0] * 4, "EXIT60_PX": [100.0 + 0.085 + 20 * 0.01 + 4e-5] * 4,
                         "ENTRY_SPREAD": [20.0] * 4, "EXIT60_SPREAD": [20.0] * 4, "ATR": [1.0] * 4,
                         "TIME_DT": pd.to_datetime(["2019-01-01", "2019-01-02", "2019-01-03", "2019-01-04"]),
                         "ENTRY_T": pd.to_datetime(["2019-01-01", "2019-01-02", "2019-01-03", "2019-01-04"])})
    tiny["DAY"] = tiny["TIME_DT"]
    tiny["EXIT60_NIGHTS"], tiny["EXIT60_T"] = 0.0, tiny["TIME_DT"] + pd.Timedelta(minutes=61)
    for h in (15, 30):
        tiny[f"EXIT{h}_PX"], tiny[f"EXIT{h}_SPREAD"], tiny[f"EXIT{h}_NIGHTS"] = tiny["EXIT60_PX"], tiny["EXIT60_SPREAD"], 0.0
        tiny[f"EXIT{h}_T"] = tiny["TIME_DT"] + pd.Timedelta(minutes=h + 1)
    sp1 = {**spec, "mult_base": {"entry": 1.0, "15": 1.0, "30": 1.0, "60": 1.0}}
    rt = evaluate(tiny, sp1)
    assert 0 < rt["net"]["base"]["60"]["mean"] < 1e-4 and rt["outcome"] != "refuted", rt["net"]["base"]["60"]
    # missing paid spread drops the event from the effective sample for every scenario
    t2 = tiny.copy(); t2.loc[0, "ENTRY_SPREAD"] = 0.0
    r2 = evaluate(t2, sp1)
    assert r2["effective_events"] == 3 and r2["events_exit_without_cost"] == 1
    assert all(r2["net"][s]["60"]["n"] == 3 for s in r2["net"])
    # underpowered is a flag; the ledger outcome stays legal
    r3 = evaluate(tiny, {**sp1, "min_events": 200})
    assert r3["underpowered"] and r3["outcome"] == "inconclusive"
    # break-even: root / non-positive at zero cost / still positive at 10
    assert rt["break_even_m"]["status"] == "root"
    neg = tiny.copy(); neg["EXIT60_PX"] = 99.0
    assert evaluate(neg, sp1)["break_even_m"]["status"] == "non_positive_at_zero_spread_multiplier"
    # same effective rows at every horizon: a missing +15 exit drops the event everywhere
    t3 = tiny.copy(); t3.loc[1, "EXIT15_PX"] = np.nan
    r5 = evaluate(t3, sp1)
    assert r5["effective_events"] == 3 and all(r5["net"][s][h]["n"] == 3 for s in r5["net"] for h in ("15", "30", "60"))
    # empty effective sample: no statistics, no spurious break-even root, no warnings
    r6 = evaluate(tiny.iloc[0:0], sp1)
    assert r6["effective_events"] == 0 and r6["outcome"] == "inconclusive" and "net" not in r6
    assert break_even_m(tiny.iloc[0:0], 60, sp1)["status"] == "not_estimable_empty_sample"
    # path metrics: Saturday exits are kept and P&L is booked on the exit date
    ex = pd.to_datetime(["2019-01-04 23:30", "2019-01-05 00:30", "2019-01-07 00:10"])  # Fri, Sat, Mon
    pm = path_metrics([10.0, -100.0, 20.0], ex, pd.to_datetime(["2019-01-04", "2019-01-05", "2019-01-07"]), 1.0)
    assert pm["total"] == -70.0 and pm["sharpe_daily_ann"] < 0 and pm["max_dd_realized"] == -100.0
    # an exit after the evaluation window is added to the calendar; empty tail days are not
    pm2 = path_metrics([10.0, -100.0, 20.0], ex, pd.to_datetime(["2019-01-04", "2019-01-05"]), 1.0)
    assert pm2["calendar_days_with_bars"] == 3 and pm2["total"] == -70.0
    big = tiny.copy(); big["EXIT60_PX"] = 200.0
    assert evaluate(big, sp1)["break_even_m"]["status"] == "still_positive_at_10"
    # bootstrap cluster is the event day (spike bar), not the entry day: 23:59 event, 00:00 entry
    assert (ev["DAY"] == ev["TIME_DT"].dt.normalize()).all()
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
