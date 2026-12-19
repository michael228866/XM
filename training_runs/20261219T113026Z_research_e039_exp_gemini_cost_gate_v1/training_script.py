"""Experiment module for H-007 (cost side) and H-013 (tradeability) on the gemini M1 strategy. spec["part"] picks:

  "H007"  cheapest-hours restriction (primary) and a wait-for-spread entry (report only), each re-simulated with
          gemini's position rules; the change in mean R is split into cost, trade-set, missed-trade and path parts.
  "H013"  (1) can a past-only logistic model predict whether the next 60 minutes' range exceeds k x cost (AUC, M1
          2019+, monthly walk-forward)? (2) on gemini replay trades, is R lower when the model says "not worth
          trading", and what does skipping those entries do to coverage, trades and net R per day?

Not trading is a policy with net 0 and is reported next to every policy. Times are the MT5 server clock.
Cost (bars are bid; a long sells at bid, so a round trip pays one spread, at entry):
  H007  the spread of the first tick quote inside the entry minute (Q, MT5 ticks, every weekday of the window)
        + 0.085 USD/oz; gemini's spread limit sees Q + 0.085.
  H013  D-022 (binding): entry cost = C95, the E-015 rule unchanged (95th percentile of first-quote spreads over
        sampled tick days -- every 2nd trading day from 2023-08-07 -- in [d - 90 days, d), rollover hours 23/0/1
        apart, >= 20 tick days and >= 200 minutes per cell, else no bound); an entry whose live quote Q is above C95
        is skipped (spikes_covered = false); no extra. The volatility label uses the same C95 at t.
  regression check: Q and cost replaced by the bar SPREAD field, extra 0 -> must equal shadow_replay_v1.execute.

Run only through research_run_v1.py after preregistration and review. Self-test on synthetic data only:
    python -B exp_gemini_cost_gate_v1.py selftest
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
NS_MIN = 60 * 10**9
SPEC_DEFAULT = {
    "part": "H007",
    "replay_start": "2026-06-01", "replay_end": "2026-12-12", "history_start": "2026-02-01",
    "exit_margin_days": 4, "read_until": "2026-12-17", "protection_floor": "2026-12-21",
    "extra_cost": 0.085, "h013_extra_cost": 0.0, "stress": [1.5, 2.0],
    "swap_long_bp": 74.84 * 0.01 / 4449.02 * 1e4,  # T-026/T-044: a long pays ~1.682 bp of price per server night
    "tick_start": "2023-08-07", "tick_every_nth_day": 2, "adaptive_days": 90, "min_trailing_tick_days": 20,
    "quantile": 0.95, "min_cell_minutes": 200, "rollover_hours": [23, 0, 1],
    "cheap_lookback_days": 90, "wait_minutes": 3,
    # H-013
    "csv": "GOLD#_M1_201401020000_202605082357.csv",
    "csv_sha256": "6cd87c0c4518bc8e2ae090cef0a750fc90711e31b9d838cf9a27337cb58c49eb", "csv_until": "2024-01-10",
    "raw_m1": "training_runs/20261218T085516Z_gold_long_train_v2/raw_bars/M1.csv.gz",
    "raw_m1_sha256": "d6872c8987881f8833bc4b360479fa31e08d06f92de6fcc0668b2b5ab52b7e3e", "raw_from": "2024-01-10",
    "stitch_max_open_diff": 0.01, "m1_start": "2019-01-01", "m1_read_until": "2026-12-16",
    "horizon_min": 60, "label_k": 20.0, "min_window_bars": 55, "step_min": 15, "purge_min": 120,
    "first_eval": "2025-01", "last_eval": "2026-12", "eval_end": "2026-12-12", "C": 1.0, "p_cut": 0.5,
    "auc_cut": 0.55, "effect_r": 0.05,
    "h1_m1_open_tol": 0.05, "h1_m1_max_mismatch_share": 0.01,
    "min_trades": 100, "min_group": 30, "bootstrap_draws": 2000, "seed": 20261220, "trials_declared": 1,
}


# ---------------------------------------------------------------- execution (gemini rules, any entry policy)

def ns(times):
    """Epoch ns of a datetime Series/array (tz-aware -> UTC instant; MT5 may deliver second resolution; NaT -> min)."""
    v = pd.to_datetime(pd.Series(times)).reset_index(drop=True)
    if v.dt.tz is not None:
        v = v.dt.tz_convert("UTC").dt.tz_localize(None)
    return v.to_numpy("datetime64[ns]").astype("int64")


def exits_for(m1, cands, entry_bar, mult, extra, limit_fn, sl_mult, tp_mult, min_sl, min_tp, simulate_exit,
              cost_col, gate_col, cap_col=None, swap_bp=0.0):
    """Per candidate: entry at entry_bar[j] (-1 = no fill). Charge = m1[cost_col] x 0.01 x mult + extra (points ->
    USD/oz); the live quote m1[gate_col] (x mult, + extra) must pass gemini's spread limit and, with cap_col, must not
    exceed m1[cap_col]. Exit via simulate_exit on the next 400 bars (always past the 90-min deadline).
    A position held over a server rollover pays swap_bp of the entry price per night (Wednesday->Thursday x3,
    nights() of exp_intraday_momentum_v1), counted in r and cost_r.
    Returns a DataFrame aligned with cands, with the skip reason of every non-trade."""
    from exp_intraday_momentum_v1 import nights
    out = []
    cost, live = m1[cost_col].to_numpy(float), m1[gate_col].to_numpy(float)
    cap = m1[cap_col].to_numpy(float) if cap_col else None
    for j, row in enumerate(cands.itertuples(index=False)):
        e = int(entry_bar[j])
        rec = {"filled": e >= 0, "ok": False, "entry_time": pd.NaT, "spread_points": np.nan, "exit_time": pd.NaT,
               "exit_reason": "", "r": np.nan, "cost_r": np.nan, "timeout": False, "skip": "" if e >= 0 else "no_fill",
               "nights": 0}
        if e >= 0:
            sl = max(row.atr * sl_mult, min_sl)
            tp = max(row.atr * tp_mult, min_tp)
            charge = cost[e] * 0.01 * mult + extra
            rec.update(entry_time=m1["TIME_DT"].iloc[e], spread_points=live[e])
            if not np.isfinite(live[e]):
                rec["skip"] = "no_quote"
            elif not np.isfinite(charge):
                rec["skip"] = "no_bound"
            elif cap is not None and live[e] > cap[e]:
                rec["skip"] = "quote_above_bound"
            elif live[e] * mult + extra / 0.01 > limit_fn(tp):
                rec["skip"] = "spread_limit"
            else:
                entry = float(m1["OPEN"].iloc[e]) + charge
                t = simulate_exit(m1.iloc[e:e + 400], entry, sl, tp)
                if t["exit_reason"] == "data_end":
                    raise SystemExit("a filled candidate has no resolved exit: extend the exit margin")
                naive = lambda x: pd.Series([pd.Timestamp(x).tz_localize(None) if pd.Timestamp(x).tzinfo else pd.Timestamp(x)])
                n = int(nights(naive(m1["TIME_DT"].iloc[e]), naive(t["exit_time"]))[0])
                swap = n * swap_bp * 1e-4 * entry
                rec.update(ok=True, exit_time=t["exit_time"], exit_reason=t["exit_reason"], r=t["r"] - swap / sl,
                           cost_r=(charge + swap) / sl, timeout=t["exit_reason"] == "timeout", nights=n)
        out.append(rec)
    return pd.DataFrame(out)


def occupy(decision, block_until, ex, cooldown_min):
    """gemini's one-position rules over candidates in time order: skip while a position (or a pending wait) is open
    (the exit minute stays occupied unless the exit was a timeout), skip within the loss cooldown. decision[j]: ns;
    block_until[j]: ns a non-filled candidate blocks to (its wait window), or decision[j] when it blocks nothing."""
    busy, inclusive, last_loss, taken = None, True, None, []
    exit_ns = ns(ex["exit_time"])
    for j in range(len(decision)):
        d = decision[j]
        if busy is not None and (d <= busy if inclusive else d < busy):
            continue
        if last_loss is not None and d - last_loss < cooldown_min * NS_MIN:
            continue
        if not ex["ok"].iloc[j]:
            if block_until[j] > d:
                busy, inclusive = block_until[j], False
            continue
        taken.append(j)
        busy, inclusive = exit_ns[j], not ex["timeout"].iloc[j]
        last_loss = busy if ex["r"].iloc[j] < 0 else None
    return np.array(taken, int)


def wait_entry(m1, decision, thr, wait, col="Q"):
    """First bar opening in [d, d + wait minutes) -- d = decision[j] (ns), the minute after the signal bar -- whose first
    quote spread <= thr (the threshold known at decision); -1 if none. Elapsed time, not bar count: a gap (close,
    weekend), also one starting at d itself, ends the wait."""
    out = np.full(len(decision), -1)
    sp = m1[col].to_numpy(float)
    T = ns(m1["TIME_DT"])
    for j, d in enumerate(decision):
        e = int(np.searchsorted(T, d))
        while e < len(m1) and T[e] < d + wait * NS_MIN:
            if sp[e] <= thr[j]:
                out[j] = e
                break
            e += 1
    return out


def stress_runs(gemini, m1, c, entry_bar, block, spec, sr, days):
    """Each spread multiplier re-simulated in full: its own exits and its own taken trades."""
    out = {}
    for m in spec["stress"]:
        ex, tk = policy(gemini, m1, c, entry_bar, block, spec, sr, m)
        out[f"x{m}"] = summarize(ex["r"].to_numpy()[tk], days, ex["cost_r"].to_numpy()[tk])
    return out


def hour_medians(m1, month_starts, lookback_days, hours, col="Q"):
    """For each month start: median first-quote spread per server hour over weekday bars in [start - lookback, start).
    An allowed hour without bars in the lookback (server 00:00 has none in summer, when it is the daily break) is
    simply absent: it is not called cheap, and the wait threshold falls back to the median of the hour medians."""
    t, sp = m1["TIME_DT"], m1[col]
    res = {}
    for ms in month_starts:
        w = (t >= ms - pd.Timedelta(days=lookback_days)) & (t < ms) & (t.dt.dayofweek < 5) & sp.notna()
        med = sp[w].groupby(t[w].dt.hour).median()
        if not len(set(hours) & set(med.index)):
            raise SystemExit(f"hour medians for {ms}: no allowed hour has bars in the lookback")
        res[ms] = med
    return res


def cheap_hours(med, hours):
    """Allowed hours whose trailing median spread is at or below the median of those hours' medians."""
    m = med.loc[sorted(set(hours) & set(med.index))]
    return set(m.index[m <= m.median()])


# ---------------------------------------------------------------- tick quotes and the E-015 C95 bound

def quote_minutes(ticks, point):
    """First valid quote spread (points, rounded like E-015's minute_table) per minute of server-clock ticks."""
    tk = ticks[(ticks["bid"] > 0) & (ticks["ask"] > ticks["bid"])]
    d = pd.DataFrame({"m": (tk["time_msc"].to_numpy() // 60000) * 60, "sp": np.rint((tk["ask"] - tk["bid"]) / point)})
    g = d.groupby("m", sort=True)["sp"].first()
    return pd.DataFrame({"TIME_DT": pd.to_datetime(g.index.to_numpy(), unit="s"), "Q": g.to_numpy(float)})


def fetch_quotes(mt5, days, sampled, point):
    """Ticks for each day [d, d+1) (UTC-tagged server-clock values, as E-015), reduced to minute first quotes."""
    from datetime import timezone
    parts = []
    for d in days:
        a = pd.Timestamp(d).to_pydatetime().replace(tzinfo=timezone.utc)
        t = mt5.copy_ticks_range("GOLD#", a, a + pd.Timedelta(days=1).to_pytimedelta(), mt5.COPY_TICKS_ALL)
        if t is None or not len(t):
            continue
        q = quote_minutes(pd.DataFrame(t)[["time_msc", "bid", "ask"]], point)
        q = q[q["TIME_DT"].dt.normalize() == pd.Timestamp(d)]
        parts.append(q.assign(sampled=pd.Timestamp(d) in sampled))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["TIME_DT", "Q", "sampled"])


def c95_table(quotes, days, spec):
    """E-015 C95 for each day d from sampled tick days in [d - adaptive_days, d) only: 95th percentile of the first
    quote spread, rollover hours apart; NaN when fewer than min_trailing_tick_days days or min_cell_minutes minutes."""
    s = quotes[quotes["sampled"]].sort_values("TIME_DT")
    day = s["TIME_DT"].dt.normalize().to_numpy("datetime64[ns]")
    roll = s["TIME_DT"].dt.hour.isin(spec["rollover_hours"]).to_numpy()
    q = s["Q"].to_numpy(float)
    rows = {}
    for d in days:
        d = pd.Timestamp(d)
        a, b = np.searchsorted(day, np.datetime64(d - pd.Timedelta(days=spec["adaptive_days"]))), np.searchsorted(day, np.datetime64(d))
        if len(np.unique(day[a:b])) < spec["min_trailing_tick_days"]:
            rows[d] = (np.nan, np.nan)
            continue
        qq = lambda v: float(np.quantile(v, spec["quantile"])) if len(v) >= spec["min_cell_minutes"] else np.nan
        rows[d] = (qq(q[a:b][roll[a:b]]), qq(q[a:b][~roll[a:b]]))
    return pd.DataFrame.from_dict(rows, orient="index", columns=["C95_roll", "C95_non"])


def attach(m1, quotes=None, c95=None, rollover_hours=(23, 0, 1)):
    """Adds Q (first quote of the bar's minute, exact match) and C95 (that day's bound for the bar's hour class)."""
    t = m1["TIME_DT"].dt.tz_localize(None) if m1["TIME_DT"].dt.tz is not None else m1["TIME_DT"]
    m1 = m1.copy()
    if quotes is not None:
        m1["Q"] = t.map(pd.Series(quotes["Q"].to_numpy(), index=quotes["TIME_DT"])).to_numpy(float)
    if c95 is not None:
        b = c95.reindex(t.dt.normalize())
        m1["C95"] = np.where(t.dt.hour.isin(rollover_hours), b["C95_roll"].to_numpy(), b["C95_non"].to_numpy())
    return m1


def sampled_days(m1_file, spec):
    """E-015's tick sample: trading days (days with M1 bars) from tick_start, every tick_every_nth_day-th one."""
    days = sorted(d for d in m1_file["TIME_DT"].dt.normalize().unique() if d >= pd.Timestamp(spec["tick_start"]))
    return [pd.Timestamp(d) for d in days[::spec["tick_every_nth_day"]]]


# ---------------------------------------------------------------- statistics

def summarize(r, days, cost_r=None):
    r = np.asarray(r, float)
    wins, losses = r[r > 0], -r[r < 0]
    eq = np.cumsum(r)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min()) if len(r) else 0.0
    be = losses.mean() / (losses.mean() + wins.mean()) if len(wins) and len(losses) else None
    wr = float((r > 0).mean()) if len(r) else None
    return {"n": int(len(r)), "trades_per_day": len(r) / days, "mean_r": float(r.mean()) if len(r) else None,
            "net_r_per_day": float(r.sum() / days), "total_r": float(r.sum()), "win_rate": wr,
            "pf": float(wins.sum() / losses.sum()) if len(losses) else None,
            "avg_win_r": float(wins.mean()) if len(wins) else None, "avg_loss_r": float(-losses.mean()) if len(losses) else None,
            "break_even_wr": be, "edge_vs_break_even": (wr - be) if be is not None else None, "max_dd_r": min(dd, 0.0),
            "mean_cost_r": float(np.mean(cost_r)) if cost_r is not None and len(r) else None}


def week_of(times):
    iso = pd.DatetimeIndex(times).isocalendar()
    return (iso["year"] * 100 + iso["week"]).to_numpy()


def boot(stat, weeks_list, draws, seed):
    """Week-block bootstrap over the union of weeks; stat(picked week array) -> value. Returns 95% CI."""
    uw = np.unique(np.concatenate(weeks_list))
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(draws):
        v = stat(rng.choice(uw, len(uw)))
        if v is not None and np.isfinite(v):
            vals.append(v)
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))] if vals else [None, None]


def weekly_sums(weeks, r):
    s = pd.DataFrame({"w": weeks, "r": r}).groupby("w")["r"].agg(["sum", "count"])
    return s


def delta_stats(wa, ra, wb, rb, days, draws, seed):
    """A minus B: mean R difference and net R per day difference, week-block CIs (weeks resampled jointly)."""
    sa, sb = weekly_sums(wa, ra), weekly_sums(wb, rb)
    def pick(s, w):
        g = s.reindex(w).fillna(0.0)
        return g["sum"].sum(), g["count"].sum()
    def dmean(w):
        a, na = pick(sa, w)
        b, nb = pick(sb, w)
        return a / na - b / nb if na and nb else None
    def dday(w):
        return (pick(sa, w)[0] - pick(sb, w)[0]) / days
    ra, rb = np.asarray(ra, float), np.asarray(rb, float)
    point = float(ra.mean() - rb.mean()) if len(ra) and len(rb) else None
    return {"delta_mean_r": point, "ci95": boot(dmean, [wa, wb], draws, seed),
            "delta_net_r_per_day": float((ra.sum() - rb.sum()) / days), "ci95_per_day": boot(dday, [wa, wb], draws, seed + 1)}


def group_diff(w, r, low, draws, seed):
    """Fixed trade set: mean R of the low group minus the others, week-block CI."""
    r, low = np.asarray(r, float), np.asarray(low, bool)
    d = pd.DataFrame({"w": w, "r": r, "low": low})
    agg = d.groupby(["w", "low"])["r"].agg(["sum", "count"]).unstack("low", fill_value=0)
    def stat(ws):
        g = agg.reindex(ws).fillna(0.0)
        s1, n1 = g[("sum", True)].sum() if ("sum", True) in g else 0, g[("count", True)].sum() if ("count", True) in g else 0
        s0, n0 = g[("sum", False)].sum() if ("sum", False) in g else 0, g[("count", False)].sum() if ("count", False) in g else 0
        return s1 / n1 - s0 / n0 if n1 and n0 else None
    point = float(r[low].mean() - r[~low].mean()) if low.any() and (~low).any() else None
    return {"diff": point, "n_low": int(low.sum()), "n_other": int((~low).sum()), "ci95": boot(stat, [d["w"].to_numpy()], draws, seed)}


def auc(y, p):
    """Rank AUC (ties averaged); None without both classes."""
    y, p = np.asarray(y, bool), np.asarray(p, float)
    n1, n0 = int(y.sum()), int((~y).sum())
    if not n1 or not n0:
        return None
    ranks = pd.Series(p).rank(method="average").to_numpy()
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


# ---------------------------------------------------------------- H-013 volatility model

def vol_features(m1, times):
    """Features at decision times (bar opens): only bars opening strictly before t. rv_N = RMS of 1-bar log CLOSE
    returns over the last N bars; prev spread = SPREAD of the last bar before t; hour of t (one-hot)."""
    T = m1["TIME_DT"].to_numpy("datetime64[ns]")
    lc = np.log(m1["CLOSE"].to_numpy(float))
    r2 = np.concatenate([[np.nan], np.diff(lc)]) ** 2
    c = np.concatenate([[0.0], np.nancumsum(np.nan_to_num(r2, nan=0.0))])
    pos = np.searchsorted(T, np.asarray(times, "datetime64[ns]"))  # bars before t are [0, pos)
    f = pd.DataFrame(index=range(len(times)))
    for n in (30, 240, 1440):
        lo = pos - n
        ok = lo >= 1
        v = np.where(ok, (c[np.maximum(pos, 1)] - c[np.maximum(lo, 1)]) / n, np.nan)
        f[f"log_rv_{n}"] = np.log(np.sqrt(np.maximum(v, 1e-18)))
        f.loc[~ok, f"log_rv_{n}"] = np.nan
    sp = m1["SPREAD"].to_numpy(float)
    f["log_spread_prev"] = np.where(pos >= 1, np.log1p(sp[np.maximum(pos - 1, 0)]), np.nan)
    hrs = pd.DatetimeIndex(times).hour
    for h in range(1, 24):
        f[f"h{h}"] = (hrs == h).astype(float)
    return f


def vol_labels(m1, times, spec):
    """Y = range of bars opening in [t, t+h) > label_k x cost(t); cost(t) = C95 of the bar at exactly t x 0.01
    (D-022 entry bound). No label when the bar at t is missing, it has no bound, or the window holds fewer than
    min_window_bars bars."""
    T = m1["TIME_DT"].to_numpy("datetime64[ns]")
    t = np.asarray(times, "datetime64[ns]")
    a = np.searchsorted(T, t)
    b = np.searchsorted(T, t + np.timedelta64(spec["horizon_min"], "m"))
    at_t = (a < len(T)) & (T[np.minimum(a, len(T) - 1)] == t)
    hi, lo, sp = m1["HIGH"].to_numpy(float), m1["LOW"].to_numpy(float), m1["C95"].to_numpy(float)
    rng = np.full(len(t), np.nan)
    for j in np.flatnonzero(at_t & (b - a >= spec["min_window_bars"])):
        rng[j] = hi[a[j]:b[j]].max() - lo[a[j]:b[j]].min()
    cost = np.where(at_t, sp[np.minimum(a, len(T) - 1)] * 0.01, np.nan)
    y = np.where(np.isfinite(rng) & np.isfinite(cost), (rng > spec["label_k"] * cost).astype(float), np.nan)
    return y, rng, cost


def walk_forward(frame, feats, spec, extra_times=None, extra_feats=None):
    """Monthly expanding logistic fits; train rows: label window ends <= month start - purge. Returns predictions for
    frame rows in evaluation months and, if given, for extra rows (gemini decision times) by their month."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    months = pd.period_range(spec["first_eval"], spec["last_eval"], freq="M")
    end = frame["t"] + pd.Timedelta(minutes=spec["horizon_min"])
    p = pd.Series(np.nan, index=frame.index)
    pe = None if extra_times is None else pd.Series(np.nan, index=range(len(extra_times)))
    fits = []
    for m in months:
        ms = m.to_timestamp()
        tr = (end <= ms - pd.Timedelta(minutes=spec["purge_min"])) & frame["y"].notna() & frame[feats].notna().all(axis=1)
        te = (frame["t"] >= ms) & (frame["t"] < (m + 1).to_timestamp()) & frame[feats].notna().all(axis=1)
        sc = StandardScaler().fit(frame.loc[tr, feats])
        mdl = LogisticRegression(C=spec["C"], max_iter=2000).fit(sc.transform(frame.loc[tr, feats]), frame.loc[tr, "y"])
        if te.any():
            p[te] = mdl.predict_proba(sc.transform(frame.loc[te, feats]))[:, 1]
        if pe is not None:
            sel = (extra_times >= ms) & (extra_times < (m + 1).to_timestamp())
            ok = np.asarray(sel) & extra_feats[feats].notna().all(axis=1).to_numpy()
            if ok.any():
                pe[ok] = mdl.predict_proba(sc.transform(extra_feats.loc[ok, feats]))[:, 1]
        fits.append({"month": str(m), "train_rows": int(tr.sum()), "train_base_rate": float(frame.loc[tr, "y"].mean()),
                     "eval_rows": int(te.sum()), "coef": dict(zip(feats, map(float, mdl.coef_[0]))),
                     "intercept": float(mdl.intercept_[0])})
    return p, pe, fits


# ---------------------------------------------------------------- data

def check_window(spec):
    for a, b in (("replay_end", "read_until"), ("read_until", "protection_floor"), ("m1_read_until", "protection_floor")):
        if not pd.Timestamp(spec[a]) < pd.Timestamp(spec[b]):
            raise SystemExit(f"window guard: {a} {spec[a]} must be before {b} {spec[b]}")
    if pd.Timestamp(spec["replay_end"]) + pd.Timedelta(days=spec["exit_margin_days"]) > pd.Timestamp(spec["read_until"]):
        raise SystemExit("window guard: replay end + exit margin passes read_until")


def load_replay(spec, run_dir, tick_days, sampled):
    """gemini's frames and the tick quotes of tick_days from MT5 (read-only); frames scored with the archived model
    through shadow_replay_v1."""
    import MetaTrader5 as mt5
    import xgboost as xgb
    import gemini
    import shadow_replay_v1 as sr
    check_window(spec)
    start, end = pd.Timestamp(spec["replay_start"], tz="UTC"), pd.Timestamp(spec["replay_end"], tz="UTC")
    if not mt5.initialize(path=os.environ.get("XM_TERMINAL_PATH", r"D:\XM2\terminal64.exe")):
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        frames = sr.load_frames(pd.Timestamp(spec["history_start"], tz="UTC"), end, spec["exit_margin_days"])
        info = mt5.terminal_info()
        acct = mt5.account_info()
        terminal = {"path": info.path, "company": info.company, "build": info.build, "name": info.name} if info else {}
        terminal["server"] = acct.server if acct else None
        terminal["retrieved_at_utc"] = pd.Timestamp.now(tz="UTC").isoformat()
        if max(tick_days) + pd.Timedelta(days=1) > pd.Timestamp(spec["read_until"]):
            raise SystemExit("window guard: a tick day reaches read_until")
        mt5.symbol_select("GOLD#", True)
        point = mt5.symbol_info("GOLD#").point
        quotes = fetch_quotes(mt5, tick_days, set(sampled), point)
        terminal["fetch_finished_utc"] = pd.Timestamp.now(tz="UTC").isoformat()
        terminal["returned_rows"] = {k: int(len(v)) for k, v in frames.items()}
    finally:
        mt5.shutdown()
    lim = pd.Timestamp(spec["read_until"], tz="UTC")
    for name in frames:
        frames[name] = frames[name][frames[name]["TIME_DT"] < lim].reset_index(drop=True)
    model = xgb.XGBClassifier()
    model.load_model(ROOT / gemini.MODEL_FILE)
    model.set_params(device="cpu")
    scored = sr.score_bars(frames, model, start, end)
    signal = sr.entry_signal(scored)
    m1 = frames["M1"]
    m1.to_csv(run_dir / "replay_m1.csv.gz", index=False)
    scored.assign(signal=signal).to_csv(run_dir / "scored.csv.gz", index=False)
    quotes.to_csv(run_dir / "quotes.csv.gz", index=False)
    terminal = {**(terminal or {}), "point": point, "tick_days_requested": len(tick_days),
                "tick_days_with_quotes": int(quotes["TIME_DT"].dt.normalize().nunique()) if len(quotes) else 0,
                "quote_minutes": int(len(quotes))}
    return gemini, sr, m1, scored, signal, terminal, quotes


def base_exits(gemini, sr, m1, cands, entry_bar, mult, extra, cost_col, gate_col, cap_col=None, swap_bp=0.0):
    return exits_for(m1, cands, entry_bar, mult, extra, gemini.get_spread_limit_points, gemini.SL_ATR_MULT,
                     gemini.TP_ATR_MULT, gemini.MIN_SL_PRICE, gemini.MIN_TP_PRICE, sr.simulate_exit,
                     cost_col, gate_col, cap_col, swap_bp)


def regression_check(gemini, sr, m1, scored, signal):
    """Own executor with k = 1, extra = 0 must take exactly the trades (bar_time and r) of shadow_replay_v1.execute
    with the exit minute occupied (the semantics T-005/T-009 reviewed)."""
    ref = sr.execute(m1, scored, signal, 0.0, exit_occupies_bar=True)
    c = scored[signal].reset_index(drop=True)
    ex = base_exits(gemini, sr, m1, c, c["i"].to_numpy() + 1, 1.0, 0.0, "SPREAD", "SPREAD")
    dec = ns(c["bar_time"] + pd.Timedelta(minutes=1))
    own = occupy(dec, dec, ex, gemini.LOSS_COOLDOWN_MINUTES)
    same = (len(own) == len(ref) and np.array_equal(ns(c["bar_time"].iloc[own]), ns(ref["bar_time"]))
            and np.allclose(ex["r"].to_numpy()[own], ref["r"].to_numpy()))
    if not same:
        raise SystemExit("own executor does not reproduce shadow_replay_v1.execute on the gemini signal: abort")
    return {"trades": int(len(ref)), "reproduced": True}


def days_in(spec):
    return len(pd.bdate_range(spec["replay_start"], pd.Timestamp(spec["replay_end"]) - pd.Timedelta(days=1)))


def cost_cols(spec):
    """(cost column, live-quote column, cap column, extra USD/oz) of the part's cost model."""
    return ("Q", "Q", None, spec["extra_cost"]) if spec["part"] == "H007" else ("C95", "Q", "C95", spec["h013_extra_cost"])


def policy(gemini, m1, cands, entry_bar, block_until, spec, sr, mult=1.0):
    cc, gc, cap, extra = cost_cols(spec)
    ex = base_exits(gemini, sr, m1, cands, entry_bar, mult, extra, cc, gc, cap, spec["swap_long_bp"])
    dec = ns(cands["bar_time"] + pd.Timedelta(minutes=1))
    taken = occupy(dec, block_until, ex, gemini.LOSS_COOLDOWN_MINUTES)
    return ex, taken


# ---------------------------------------------------------------- run

def run(run_dir, spec, trials):
    spec = {**SPEC_DEFAULT, **spec}
    run_dir = Path(run_dir)
    check_window(spec)
    last = pd.Timestamp(spec["replay_end"]) + pd.Timedelta(days=spec["exit_margin_days"] - 1)
    if spec["part"] == "H007":
        mf = stitch_check = None
        samp = []
        tick_days = list(pd.bdate_range(pd.Timestamp(spec["replay_start"]) - pd.Timedelta(days=spec["cheap_lookback_days"] + 3), last))
    else:
        mf, stitch_check = load_m1(spec)
        samp = sampled_days(mf, spec)
        tick_days = sorted(set(samp) | set(pd.bdate_range(spec["replay_start"], last)))
    gemini, sr, m1, scored, signal, terminal, quotes = load_replay(spec, run_dir, tick_days, samp)
    reg = regression_check(gemini, sr, m1, scored, signal)
    print(f"regression check: {reg}")
    m1 = attach(m1, quotes)
    if spec["part"] == "H013":
        need = sorted(set(mf["TIME_DT"].dt.normalize().unique()) | set(m1["TIME_DT"].dt.tz_localize(None).dt.normalize().unique()))
        need = [d for d in need if d >= pd.Timestamp(spec["tick_start"])]
        c95 = c95_table(quotes, need, spec)
        c95.to_csv(run_dir / "c95_by_day.csv")
        m1 = attach(m1, c95=c95, rollover_hours=spec["rollover_hours"])
        mf = attach(mf, c95=c95, rollover_hours=spec["rollover_hours"])
    c = scored[signal].reset_index(drop=True)
    days = days_in(spec)
    D, S = spec["bootstrap_draws"], spec["seed"]
    dec = ns(c["bar_time"] + pd.Timedelta(minutes=1))
    # market entry at the decision minute only: when the bar after the signal opens later (daily break, weekend),
    # live gemini's order would meet a closed market -> no entry (skip "no_fill"); counted below
    nxt0 = c["i"].to_numpy() + 1
    T1 = ns(m1["TIME_DT"])
    gap = T1[np.minimum(nxt0, len(m1) - 1)] != dec
    nxt = np.where(gap, -1, nxt0)
    ex0, t0 = policy(gemini, m1, c, nxt, dec, spec, sr)
    r0, w0 = ex0["r"].to_numpy()[t0], week_of(c["bar_time"].iloc[t0])
    base = {**summarize(r0, days, ex0["cost_r"].to_numpy()[t0]), "coverage": 1.0}
    stress0 = stress_runs(gemini, m1, c, nxt, dec, spec, sr, days)
    trades = c.iloc[t0][["bar_time", "replay_buy_prob", "rsi", "atr"]].assign(
        policy="baseline", **{k: ex0[k].to_numpy()[t0] for k in ("entry_time", "spread_points", "exit_time", "exit_reason", "r", "cost_r")})
    res = {"regression_check": reg, "days": days, "candidates": int(len(c)), "no_trade": {"n": 0, "net_r_per_day": 0.0},
           "baseline": base, "baseline_stress": stress0, "terminal": terminal,
           "baseline_skips": {k: int(v) for k, v in ex0["skip"].value_counts().items()},
           "baseline_overnight_trades": int((ex0["nights"].to_numpy()[t0] > 0).sum()),
           "signal_entry_minutes_without_quote": int(np.isnan(m1["Q"].to_numpy()[nxt[nxt >= 0]]).sum()),
           "signals_with_gap_at_decision_minute": int(gap.sum())}
    if spec["part"] == "H007":
        outcome, res, more = part_h007(gemini, sr, m1, c, spec, days, ex0, t0, r0, w0, dec, nxt, res, D, S)
    else:
        outcome, res, more = part_h013(gemini, sr, m1, c, spec, days, ex0, t0, r0, w0, dec, nxt, res, D, S, run_dir,
                                       mf, stitch_check)
    pd.concat([trades] + more, ignore_index=True).to_csv(run_dir / "trades.csv", index=False)
    return finish(outcome, res, spec, days, m1, scored, run_dir)


def part_h007(gemini, sr, m1, c, spec, days, ex0, t0, r0, w0, dec, nxt, res, D, S):
    # entries happen in an allowed signal hour or, for a signal at :59, in the next hour: rank all those hours
    hours = sorted(set(gemini.ALLOWED_ENTRY_HOURS) | {(h + 1) % 24 for h in gemini.ALLOWED_ENTRY_HOURS})
    # hour and month of the entry minute (bar i+1's open = the decision time), not of the signal bar
    et = c["bar_time"] + pd.Timedelta(minutes=1)
    months = sorted({pd.Timestamp(ts.year, ts.month, 1, tz="UTC") for ts in et})
    meds = hour_medians(m1, months, spec["cheap_lookback_days"], range(24))
    cheap = {ms: cheap_hours(meds[ms], hours) for ms in months}
    mstart = [pd.Timestamp(ts.year, ts.month, 1, tz="UTC") for ts in et]
    in_cheap = np.array([h in cheap[m] for h, m in zip(et.dt.hour, mstart)])
    # P1: cheapest hours, full re-simulation (market entry, same fills as baseline where traded)
    keep = np.flatnonzero(in_cheap)
    c1 = c.iloc[keep].reset_index(drop=True)
    ex1, t1l = policy(gemini, m1, c1, nxt[keep], dec[keep], spec, sr)
    t1 = keep[t1l]
    r1 = ex1["r"].to_numpy()[t1l]
    w1 = week_of(c["bar_time"].iloc[t1])
    p1 = {**summarize(r1, days, ex1["cost_r"].to_numpy()[t1l]), "coverage": len(t1) / max(len(t0), 1)}
    d1 = delta_stats(w1, r1, w0, r0, days, D, S)
    # decomposition against the baseline trade set
    b_cheap = in_cheap[t0]
    kept_r, kept_cost = r0[b_cheap], ex0["cost_r"].to_numpy()[t0][b_cheap]
    cost0 = ex0["cost_r"].to_numpy()[t0]
    sel = float(kept_r.mean() - r0.mean()) if b_cheap.any() else None
    dcost = float(kept_cost.mean() - cost0.mean()) if b_cheap.any() else None
    added = np.setdiff1d(t1, t0)
    decomp = {"baseline_trades": int(len(t0)), "baseline_in_cheap_hours": int(b_cheap.sum()),
              "removed_trades": int((~b_cheap).sum()), "removed_total_r": float(r0[~b_cheap].sum()),
              "removed_mean_r": float(r0[~b_cheap].mean()) if (~b_cheap).any() else None,
              "missed_opportunity_r_per_day": float(r0[~b_cheap].sum() / days),
              "trade_set_effect_mean_r": sel, "of_which_cost_reduction_r": (-dcost if dcost is not None else None),
              "of_which_gross_outcome_r": (sel + dcost if sel is not None else None),
              "path_effect_mean_r": float(r1.mean() - kept_r.mean()) if len(r1) and b_cheap.any() else None,
              "added_trades_after_freed_position": int(len(added)),
              "added_total_r": float(ex1["r"].to_numpy()[np.searchsorted(keep, added)].sum()) if len(added) else 0.0,
              "fill_probability_change": "none: market entries at the same bar as the baseline"}
    stress1 = stress_runs(gemini, m1, c1, nxt[keep], dec[keep], spec, sr, days)
    # P2 (report only): wait up to wait_minutes for SPREAD <= trailing hour median, else no fill
    fallback = {m: float(meds[m].loc[sorted(set(hours) & set(meds[m].index))].median()) for m in months}
    thr = np.array([meds[m].get(h, fallback[m]) for h, m in zip(et.dt.hour, mstart)], float)
    e2 = wait_entry(m1, dec, thr, spec["wait_minutes"])
    # a pending wait occupies until it ends: the found minute (entered or rejected there) or the end of the wait
    T1 = ns(m1["TIME_DT"])
    block = np.where(e2 < 0, dec + spec["wait_minutes"] * NS_MIN, T1[np.maximum(e2, 0)])
    ex2, t2 = policy(gemini, m1, c, e2, block, spec, sr)
    r2 = ex2["r"].to_numpy()[t2]
    w2 = week_of(c["bar_time"].iloc[t2])
    filled = ex2["filled"].to_numpy()
    both = np.intersect1d(t0, t2)
    p2 = {**summarize(r2, days, ex2["cost_r"].to_numpy()[t2]), "coverage": len(t2) / max(len(t0), 1),
          "delta_vs_baseline": delta_stats(w2, r2, w0, r0, days, D, S + 10),
          "fill_rate_on_signals": float(filled.mean()),
          "signals_quote_found": int(filled.sum()), "signals_passed_limits": int(ex2["ok"].sum()),
          "signals_entered": int(len(t2)), "skip_reasons": {k: int(v) for k, v in ex2["skip"].value_counts().items()},
          "baseline_trades_quote_not_found": int((~filled[t0]).sum()),
          "baseline_trades_quote_not_found_total_r": float(r0[~filled[t0]].sum()),
          "baseline_trades_not_entered": int(len(np.setdiff1d(t0, t2))),
          "baseline_trades_not_entered_total_r": float(r0[np.isin(t0, t2, invert=True)].sum()),
          "new_trades_not_in_baseline": int(len(np.setdiff1d(t2, t0))),
          "same_signal_trades": int(len(both)),
          "same_signal_cost_change_r": float((ex2["cost_r"].to_numpy()[both] - ex0["cost_r"].to_numpy()[both]).mean()) if len(both) else None,
          "same_signal_r_change": float((ex2["r"].to_numpy()[both] - ex0["r"].to_numpy()[both]).mean()) if len(both) else None,
          "mean_wait_minutes_when_filled": float(((T1[e2[filled]] - dec[filled]) / NS_MIN).mean()) if filled.any() else None,
          "stress": stress_runs(gemini, m1, c, e2, block, spec, sr, days)}
    outcome = decide_h007(len(t0), len(t1), d1, spec)
    res.update({"P1_cheapest_hours": {**p1, "delta_vs_baseline": d1, "decomposition": decomp, "stress": stress1,
                                      "cheap_hours_by_month": {str(k.date()): sorted(v) for k, v in cheap.items()},
                                      "hours_without_bars_by_month": {str(k.date()): sorted(set(hours) - set(meds[k].index)) for k in months}},
                "P2_wait_for_spread_report_only": p2, "outcome": outcome})
    more = [c.iloc[t1][["bar_time", "replay_buy_prob", "rsi", "atr"]].assign(policy="P1_cheapest_hours",
                **{k: ex1[k].to_numpy()[t1l] for k in ("entry_time", "spread_points", "exit_time", "exit_reason", "r", "cost_r")}),
            c.iloc[t2][["bar_time", "replay_buy_prob", "rsi", "atr"]].assign(policy="P2_wait_for_spread",
                **{k: ex2[k].to_numpy()[t2] for k in ("entry_time", "spread_points", "exit_time", "exit_reason", "r", "cost_r")})]
    return outcome, res, more


def decide_h007(n0, n1, d1, spec):
    if n0 < spec["min_trades"] or n1 < spec["min_group"]:
        return "inconclusive"
    lo, hi = d1["ci95"]
    if d1["delta_mean_r"] > 0.03 and lo is not None and lo > 0 and d1["delta_net_r_per_day"] >= 0:
        return "supported"
    if hi is not None and hi < 0.03:
        return "refuted"
    return "inconclusive"


def load_m1(spec):
    from exp_h012_v1 import load_csv
    from exp_intraday_momentum_v1 import load_raw, sha256, stitch
    if sha256(ROOT / spec["csv"]) != spec["csv_sha256"]:
        raise SystemExit("CSV does not match its preregistered SHA-256")
    a = load_csv(ROOT / spec["csv"], pd.Timestamp(spec["m1_start"]) - pd.Timedelta(days=3),
                 pd.Timestamp(spec["csv_until"]) + pd.Timedelta(days=20))
    b = load_raw(ROOT / spec["raw_m1"], spec["raw_from"], spec["m1_read_until"], spec["raw_m1_sha256"])
    return stitch(a, b, spec["raw_from"], spec["stitch_max_open_diff"])


def source_check(m1_file, m1_mt5, spec):
    """The replay's MT5 M1 and the stitched file must agree on OPEN at the same minutes (both server clock)."""
    a = m1_mt5.assign(TIME_DT=m1_mt5["TIME_DT"].dt.tz_localize(None))[["TIME_DT", "OPEN"]]
    both = a.merge(m1_file[["TIME_DT", "OPEN"]], on="TIME_DT", suffixes=("_mt5", "_file"))
    diff = (both["OPEN_mt5"] - both["OPEN_file"]).abs()
    out = {"pairs": int(len(both)), "max_abs_diff": float(diff.max()) if len(both) else None,
           "share_over_tol": float((diff > spec["h1_m1_open_tol"]).mean()) if len(both) else None}
    if not len(both) or out["share_over_tol"] > spec["h1_m1_max_mismatch_share"]:
        raise SystemExit(f"MT5 M1 and file M1 disagree: {out}")
    return out


def part_h013(gemini, sr, m1, c, spec, days, ex0, t0, r0, w0, dec, nxt, res, D, S, run_dir, mf, stitch_check):
    src = source_check(mf, m1, spec)
    T0 = mf["TIME_DT"]
    first = pd.Timestamp(spec["tick_start"])  # labels need C95, which exists only from the tick sample on
    grid = T0[(T0 >= first) & (T0 < pd.Timestamp(spec["eval_end"])) & (T0.dt.dayofweek < 5)
              & (T0.dt.minute % spec["step_min"] == 0)].reset_index(drop=True)
    f = vol_features(mf, grid)
    feats = list(f.columns)
    y, rng, cost = vol_labels(mf, grid, spec)
    frame = pd.concat([pd.DataFrame({"t": grid, "y": y, "range": rng, "cost": cost}), f], axis=1)
    gt = (c["bar_time"] + pd.Timedelta(minutes=1)).dt.tz_localize(None).reset_index(drop=True)
    gf = vol_features(mf, gt)
    p, pg, fits = walk_forward(frame, feats, spec, pd.DatetimeIndex(gt), gf)
    ev = p.notna() & frame["y"].notna()
    yv, pv = frame.loc[ev, "y"].to_numpy(bool), p[ev].to_numpy()
    wv = week_of(frame.loc[ev, "t"])
    A = auc(yv, pv)
    order = pd.DataFrame({"w": wv, "y": yv, "p": pv})
    groups = {w: g for w, g in order.groupby("w")}
    def auc_stat(ws):
        g = pd.concat([groups[w] for w in ws])
        return auc(g["y"], g["p"])
    A_ci = boot(auc_stat, [wv], min(D, 1000), S)
    rv30 = frame.loc[ev, "log_rv_30"].to_numpy()
    vol_res = {"rows_on_grid": int(len(frame)), "labelled": int(frame["y"].notna().sum()), "eval_rows": int(ev.sum()),
               "eval_base_rate": float(yv.mean()), "auc": A, "auc_ci95_week_block_1000": A_ci,
               "auc_rv30_only_no_fit": auc(yv, rv30), "brier": float(np.mean((pv - yv) ** 2)),
               "base_rate_by_year": {str(k): float(v) for k, v in frame.groupby(frame["t"].dt.year)["y"].mean().items()},
               "auc_by_month": {str(k): auc(g["y"].astype(bool), p[g.index]) for k, g in frame[ev].groupby(frame.loc[ev, "t"].dt.to_period("M"))},
               "share_pred_below_cut": float((pv < spec["p_cut"]).mean()), "stitch_check": stitch_check,
               "label_rows_without_bound": int((np.isnan(frame["cost"]) ).sum()),
               "mt5_vs_file_m1": src, "fits": fits}
    frame.loc[ev, ["t", "y", "range", "cost"]].assign(p=p[ev]).to_csv(run_dir / "vol_eval.csv.gz", index=False)
    # trading clause on gemini: fixed set and re-simulated skip
    pg = pg.to_numpy()
    low0 = pg[t0] < spec["p_cut"]
    fixed = group_diff(w0, r0, low0, D, S + 20) if np.isfinite(pg[t0]).all() else {"error": "missing predictions"}
    keep = np.flatnonzero(pg >= spec["p_cut"])
    c2 = c.iloc[keep].reset_index(drop=True)
    ex2, t2l = policy(gemini, m1, c2, nxt[keep], dec[keep], spec, sr)
    t2 = keep[t2l]
    r2 = ex2["r"].to_numpy()[t2l]
    w2 = week_of(c["bar_time"].iloc[t2])
    gate = {**summarize(r2, days, ex2["cost_r"].to_numpy()[t2l]), "coverage": len(t2) / max(len(t0), 1),
            "delta_vs_baseline": delta_stats(w2, r2, w0, r0, days, D, S + 30),
            "signals_skipped_by_gate": int(len(c) - len(keep)),
            "baseline_trades_skipped": int(low0.sum()), "baseline_trades_skipped_total_r": float(r0[low0].sum())}
    by_q = {}
    if len(t0) >= 20:
        q = pd.qcut(pg[t0], 4, labels=False, duplicates="drop")
        by_q = {str(int(k)): summarize(r0[q == k], days) for k in np.unique(q)}
    outcome = decide_h013(ev.sum(), A, fixed, len(t0), spec)
    res.update({"volatility_model": vol_res, "gemini_fixed_set_low_minus_other": fixed,
                "gemini_skip_low_tradeability": gate, "gemini_by_pred_quartile": by_q, "outcome": outcome})
    more = [c.iloc[t2][["bar_time", "replay_buy_prob", "rsi", "atr"]].assign(policy="skip_low_tradeability", p_pred=pg[t2],
                **{k: ex2[k].to_numpy()[t2l] for k in ("entry_time", "spread_points", "exit_time", "exit_reason", "r", "cost_r")})]
    return outcome, res, more


def decide_h013(n_eval, A, fixed, n_trades, spec):
    if n_eval < 1000 or A is None:
        return "inconclusive"
    if A <= spec["auc_cut"]:
        return "refuted"
    if n_trades < spec["min_trades"] or fixed.get("n_low", 0) < spec["min_group"] or fixed.get("n_other", 0) < spec["min_group"]:
        return "inconclusive"
    lo, hi = fixed["ci95"]
    if fixed["diff"] <= -spec["effect_r"] and hi is not None and hi < 0:
        return "supported"
    if lo is not None and lo > -spec["effect_r"]:
        return "refuted"
    return "inconclusive"


def finish(outcome, res, spec, days, m1, scored, run_dir):
    part = spec["part"]
    if part == "H007":
        d = res["P1_cheapest_hours"]["delta_vs_baseline"]
        summary = (f"H-007 {outcome}: gemini replay {spec['replay_start']}..{spec['replay_end']}, baseline "
                   f"{res['baseline']['n']} trades mean {res['baseline']['mean_r']:.3f}R, {res['baseline']['net_r_per_day']:.3f}R/day; "
                   f"cheapest hours {res['P1_cheapest_hours']['n']} trades mean {res['P1_cheapest_hours']['mean_r']:.3f}R; "
                   f"delta mean {d['delta_mean_r']:.3f}R CI {[round(x, 3) for x in d['ci95']]}, delta per day {d['delta_net_r_per_day']:.3f}R")
    else:
        v, fx = res["volatility_model"], res["gemini_fixed_set_low_minus_other"]
        g = res["gemini_skip_low_tradeability"]
        summary = (f"H-013 {outcome}: AUC {v['auc']:.3f} CI {[round(x, 3) for x in v['auc_ci95_week_block_1000']]} on "
                   f"{v['eval_rows']} rows (base rate {v['eval_base_rate']:.2f}); gemini low-minus-other "
                   f"{fx.get('diff')} (n_low {fx.get('n_low')}); skip gate {g['n']} trades {g['net_r_per_day']:.3f}R/day vs "
                   f"baseline {res['baseline']['net_r_per_day']:.3f}R/day")
    report = "\n".join([f"# {'H-007 成本面（gemini 最便宜時段）' if part == 'H007' else 'H-013 可交易性預測與 gemini 不交易決策'}", "", summary, "",
                        ("成本（H-007）：bid bar；多單付進場分鐘第一筆 tick 報價的點差 + 0.085 USD/oz（點差上限也看它），以 bid 出場；一筆來回一次點差。" if part == "H007" else
                         "成本（H-013，依 D-022）：進場成本 = E-015 的 C95（每隔一個交易日抽樣的 tick 日、前 90 天、換日時段分開的 95 百分位）；進場分鐘第一筆報價高於 C95 時略過該筆（spikes_covered=false）；以 bid 出場；不另加附加成本。可交易性標籤也用同一個 C95。")
                        + "gemini 的部位規則（一次一單、出場分鐘占用、虧損冷卻 15 分鐘、點差上限）由自有執行器重現；以 bar SPREAD、附加 0 時逐筆等於 shadow_replay_v1.execute（regression_check）。"
                        "不模擬每日虧損上限與最小手數。不交易的基準：0 筆、每日淨 0 R。",
                        "證據等級：development。gemini 模型以 2026-06-01 前資料擬合；2026-06..12 的回放已被看過（O-003、T-005），不是新的樣本外證據。",
                        "", "```json", json.dumps(res, indent=1, default=str), "```"])
    b = res["baseline"]
    import hashlib
    sources = [{"path": "replay_m1.csv.gz (MT5 GOLD# M1 as fetched, in the run)",
                "sha256": hashlib.sha256((run_dir / "replay_m1.csv.gz").read_bytes()).hexdigest(),
                "retention_status": "git (run directory)"}]
    if part == "H013":
        sources += [{"path": spec["csv"], "sha256": spec["csv_sha256"], "retention_status": "local_only_not_durable (gitignored; identity by sha256)"},
                    {"path": spec["raw_m1"], "sha256": spec["raw_m1_sha256"], "retention_status": "git (v2 run directory)"}]
    manifest = {"symbols": ["GOLD#"], "data_sources": [s["path"] for s in sources], "source_files": sources,
                "timezone": "MT5 server clock (UTC+2 winter / UTC+3 summer); MT5 times carry a UTC tag on server-clock values",
                "data_start_utc": str(m1["TIME_DT"].iloc[0]) + " (server clock)", "data_end_utc": str(m1["TIME_DT"].iloc[-1]) + " (server clock)",
                "train_start_utc": spec["tick_start"] + " (first day with a C95 bound, about 2023-09)" if part == "H013" else "not_applicable_no_training",
                "train_end_utc": "expanding to each evaluation month start minus purge" if part == "H013" else "not_applicable_no_training",
                "train_rows": "per month in metrics fits" if part == "H013" else "not_applicable_no_training",
                "validation_start_utc": "not_applicable", "validation_end_utc": "not_applicable", "validation_rows": "not_applicable",
                "test_start_utc": spec["replay_start"] + " (server clock)", "test_end_utc": spec["replay_end"] + " (server clock)",
                "test_rows": int(b["n"]), "purge_details": f"{spec['purge_min']} min after label window end" if part == "H013" else "not_applicable",
                "embargo_details": "not_applicable", "raw_snapshot_retained": True,
                "raw_snapshot_note": "replay_m1.csv.gz (MT5 M1 used by the replay), scored.csv.gz (every scored bar and signal), quotes.csv.gz (first tick quote spread per minute of every fetched day, sampled flag), c95_by_day.csv (H-013), trades.csv (every policy's trades)",
                "reproducibility_claim": "M1 bars, scored bars and tick quotes retained in the run; statistics recomputable from them with this code",
                "mt5_fetch": {"used": True, "terminal": res.get("terminal"), "history_start": spec["history_start"],
                              "terminal_path": (res.get("terminal") or {}).get("path"),
                              "terminal_info": {k: (res.get("terminal") or {}).get(k) for k in ("name", "build", "company")},
                              "broker_info": {k: (res.get("terminal") or {}).get(k) for k in ("server", "company")},
                              "fetch_start_utc": spec["history_start"] + " (server clock)",
                              "fetch_end_utc": str(pd.Timestamp(spec["replay_end"]) + pd.Timedelta(days=spec["exit_margin_days"])) + " (server clock)",
                              "retrieved_at_utc": (res.get("terminal") or {}).get("retrieved_at_utc"),
                              "returned_rows": (res.get("terminal") or {}).get("returned_rows"),
                              "read_until": spec["read_until"]}}
    return {"outcome": outcome, "evidence_class": "development", "summary": summary,
            "failure_cause": {"supported": "none", "refuted": "information", "inconclusive": "method"}[outcome],
            "lessons": f"{part}: {outcome}",
            "next_questions": {"supported": "freeze the rule; confirm only on data after the freeze",
                               "refuted": "this fixed rule did not change gemini's net result as stated; no rule change from it",
                               "inconclusive": "evidence insufficient either way (few trades); no rule change from this result"}[outcome],
            "metrics": {**res, "trades_per_day": b["trades_per_day"], "realized_win_rate": b["win_rate"], "pf": b["pf"],
                        "mean_r": b["mean_r"], "pnl": f"{b['total_r']:.2f} R", "max_dd": f"{b['max_dd_r']:.2f} R"},
            "report": report, "manifest_data": manifest,
            "model_note": ("logistic regression per month (sklearn, C=1, standardized); features log rv_30/240/1440, log1p prev spread, "
                           "23 hour dummies; label range[t,t+60) > 20 x C95(t) x 0.01" if part == "H013" else "no model trained; archived gemini model scored")}


# ---------------------------------------------------------------- selftest (synthetic only)

def selftest():
    # executor: occupancy, cooldown, timeout frees the exit minute, non-filled wait blocks its window
    base = pd.Timestamp("2026-06-01 01:00")
    ex = pd.DataFrame({"ok": [True, True, True, False, True], "timeout": [False, False, True, False, False],
                       "r": [-1.0, 0.5, 0.2, np.nan, 0.3],
                       "exit_time": [base + pd.Timedelta(minutes=m) for m in (5, 7, 40, 0, 80)]})
    dec = np.array([(base + pd.Timedelta(minutes=m)).value for m in (1, 5, 21, 41, 43)])
    block = dec.copy()
    tk = occupy(dec, block, ex, 15)
    assert tk.tolist() == [0, 2, 4], tk          # #1 inside exit minute; #2 after cooldown; #3 no fill; #4 next
    block2 = block.copy(); block2[3] = dec[3] + 3 * NS_MIN
    assert occupy(dec, block2, ex, 15).tolist() == [0, 2], "a pending wait blocks the next 3 minutes"
    ex.loc[2, "timeout"] = False
    dec2 = dec.copy(); dec2[3] = (base + pd.Timedelta(minutes=40)).value
    ex2 = ex.copy(); ex2.loc[3, "ok"] = True; ex2.loc[3, "r"] = 0.1; ex2.loc[3, "exit_time"] = base + pd.Timedelta(minutes=50)
    assert 3 not in occupy(dec2, dec2, ex2, 15).tolist(), "exit minute occupied when not a timeout"
    ex2.loc[2, "timeout"] = True
    assert 3 in occupy(dec2, dec2, ex2, 15).tolist(), "a timeout frees its exit minute"
    # exits_for: cost and spread limit
    t = pd.date_range("2026-06-01 01:00", periods=10, freq="1min")
    m1 = pd.DataFrame({"TIME_DT": t, "OPEN": 100.0, "HIGH": 100.2, "LOW": 99.9, "CLOSE": 100.0, "SPREAD": 20.0,
                       "Q": 24.0, "C95": 30.0})
    m1.loc[3, ["HIGH"]] = 103.0
    cands = pd.DataFrame({"atr": [1.0, 1.0]})
    fake_exit = lambda bars, entry, sl, tp: {"exit_time": bars["TIME_DT"].iloc[1], "exit_reason": "tp", "exit_price": entry + tp, "r": tp / sl}
    X = lambda c, eb, mult, extra, *cols: exits_for(m1, c, np.array(eb), mult, extra, lambda tp: 45.0, 1.6, 1.3, 0.6, 1.5, fake_exit, *cols)
    e = X(cands, [1, -1], 1.0, 0.085, "Q", "Q")
    assert e["ok"].tolist() == [True, False] and e["skip"].tolist() == ["", "no_fill"]
    assert abs(e["cost_r"][0] - (24 * 0.01 + 0.085) / 1.6) < 1e-12, "H-007 charges the first quote + extra"
    assert not X(cands.iloc[:1], [1], 1.0, 0.5, "Q", "Q")["ok"][0], "the spread limit sees quote + extra"
    e = X(cands.iloc[:1], [1], 1.0, 0.0, "C95", "Q", "C95")
    assert e["ok"][0] and abs(e["cost_r"][0] - 0.30 / 1.6) < 1e-12, "H-013 charges C95"
    over = lambda bars, entry, sl, tp: {"exit_time": pd.Timestamp("2026-06-04 00:30"), "exit_reason": "tp", "exit_price": entry + tp, "r": tp / sl}
    m1w = m1.assign(TIME_DT=pd.date_range("2026-06-03 23:50", periods=10, freq="1min"))  # Wednesday -> Thursday
    ew = exits_for(m1w, cands.iloc[:1], np.array([1]), 1.0, 0.0, lambda tp: 45.0, 1.6, 1.3, 0.6, 1.5, over, "C95", "Q", "C95", 2.0)
    sw = 3 * 2.0 * 1e-4 * (100.0 + 0.30)
    assert ew["nights"][0] == 3 and abs(ew["r"][0] - (1.5 / 1.6 - sw / 1.6)) < 1e-12 and abs(ew["cost_r"][0] - (0.30 + sw) / 1.6) < 1e-12
    m1.loc[1, "Q"] = 31.0
    assert X(cands.iloc[:1], [1], 1.0, 0.0, "C95", "Q", "C95")["skip"][0] == "quote_above_bound"
    m1.loc[1, "Q"] = np.nan
    assert X(cands.iloc[:1], [1], 1.0, 0.0, "C95", "Q", "C95")["skip"][0] == "no_quote"
    m1.loc[1, ["Q", "C95"]] = [24.0, np.nan]
    assert X(cands.iloc[:1], [1], 1.0, 0.0, "C95", "Q", "C95")["skip"][0] == "no_bound"
    m1.loc[1, "C95"] = 30.0
    # quotes, C95 and attach
    tk = pd.DataFrame({"time_msc": [0, 10_000, 61_000, 62_000, 125_000], "bid": [1.0, 1.0, 1.0, 0.0, 1.0],
                       "ask": [1.2, 1.1, 1.3, 1.5, 1.0]})
    qm = quote_minutes(tk, 0.01)
    assert qm["Q"].tolist() == [20.0, 30.0] and len(qm) == 2, "first valid quote per minute; crossed/zero dropped"
    days = pd.bdate_range("2024-01-01", periods=40)
    rows = [pd.DataFrame({"TIME_DT": d + pd.to_timedelta(np.arange(0, 1440, 4), "m"), "Q": float(i % 7 + 10)}) for i, d in enumerate(days)]
    qq = pd.concat(rows, ignore_index=True)
    qq["sampled"] = qq["TIME_DT"].dt.normalize().isin(days[::2])
    spc = dict(SPEC_DEFAULT, min_trailing_tick_days=20, min_cell_minutes=200)
    tab = c95_table(qq, [days[30], days[39] + pd.Timedelta(days=1)], spc)
    assert np.isnan(tab.iloc[0]["C95_roll"]), "only 15 sampled days before days[30]"
    w = qq[qq["sampled"] & (qq["TIME_DT"] < days[39] + pd.Timedelta(days=1))]
    w = w[w["TIME_DT"] >= days[39] + pd.Timedelta(days=1) - pd.Timedelta(days=90)]
    assert abs(tab.iloc[1]["C95_non"] - np.quantile(w.loc[~w["TIME_DT"].dt.hour.isin([23, 0, 1]), "Q"], 0.95)) < 1e-12
    assert abs(tab.iloc[1]["C95_roll"] - np.quantile(w.loc[w["TIME_DT"].dt.hour.isin([23, 0, 1]), "Q"], 0.95)) < 1e-12
    qq.loc[~qq["sampled"], "Q"] = 999.0
    assert c95_table(qq, [days[39] + pd.Timedelta(days=1)], spc).iloc[0]["C95_non"] < 999, "only sampled days count"
    mb = pd.DataFrame({"TIME_DT": pd.to_datetime(["2024-01-02 00:30", "2024-01-02 10:00", "2024-01-02 10:01"]).tz_localize("UTC")})
    qa = pd.DataFrame({"TIME_DT": pd.to_datetime(["2024-01-02 00:30", "2024-01-02 10:00"]), "Q": [40.0, 18.0]})
    ca = pd.DataFrame({"C95_roll": [50.0], "C95_non": [25.0]}, index=[pd.Timestamp("2024-01-02")])
    at = attach(mb, qa, ca)
    assert at["Q"].tolist()[:2] == [40.0, 18.0] and np.isnan(at["Q"].iloc[2]) and at["C95"].tolist() == [50.0, 25.0, 25.0]
    mfx = pd.DataFrame({"TIME_DT": pd.to_datetime(["2023-08-04 00:00", "2023-08-07 00:00", "2023-08-08 00:00", "2023-08-09 00:00", "2023-08-10 05:00"])})
    assert sampled_days(mfx, SPEC_DEFAULT) == [pd.Timestamp("2023-08-07"), pd.Timestamp("2023-08-09")]
    # wait_entry and cheap hours
    m1.loc[[1, 2], "Q"] = [30.0, 15.0]
    d1 = ns(m1["TIME_DT"].iloc[[1, 1]])
    assert wait_entry(m1, d1, np.array([16.0, 10.0]), 3).tolist() == [2, -1]
    gap = m1.copy(); gap.loc[2:, "TIME_DT"] = gap.loc[2:, "TIME_DT"] + pd.Timedelta(days=3)
    assert wait_entry(gap, d1[:1], np.array([16.0]), 3).tolist() == [-1], "the wait is elapsed time, not bars"
    gap1 = m1.copy(); gap1.loc[1:, "TIME_DT"] = gap1.loc[1:, "TIME_DT"] + pd.Timedelta(days=3)
    dg = ns(pd.Series([m1["TIME_DT"].iloc[0] + pd.Timedelta(minutes=1)]))
    assert wait_entry(gap1, dg, np.array([99.0]), 3).tolist() == [-1], "a gap at the decision minute itself ends the wait"
    med = pd.Series({0: 10.0, 1: 30.0, 2: 20.0, 3: 40.0})
    assert cheap_hours(med, {0, 1, 2, 3}) == {0, 2}
    assert cheap_hours(med.drop(0), {0, 1, 2, 3}) == {1, 2}, "an hour without bars is not cheap"
    # statistics
    w = np.array([1, 1, 2, 3]); r = np.array([1.0, -1.0, 0.5, 0.5])
    d = delta_stats(w, r, w[:2], r[:2], 10, 200, 1)
    assert abs(d["delta_mean_r"] - 0.25) < 1e-12 and abs(d["delta_net_r_per_day"] - 0.1) < 1e-12
    assert auc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]) == 0.75 and auc([1, 1], [0.1, 0.2]) is None
    g = group_diff(np.array([1, 1, 2, 2]), np.array([-1.0, 1.0, -0.5, 0.5]), np.array([True, False, True, False]), 100, 1)
    assert abs(g["diff"] + 1.5) < 1e-12 and g["n_low"] == 2
    s = summarize([1.0, -0.5, -0.5], 3)
    assert s["pf"] == 1.0 and abs(s["net_r_per_day"]) < 1e-12 and abs(s["break_even_wr"] - 1 / 3) < 1e-12
    # volatility features use only earlier bars; labels need the exact bar at t and a full window
    tt = pd.date_range("2026-01-05 00:00", periods=3000, freq="1min")
    rng = np.random.default_rng(0)
    px = 100 * np.exp(np.cumsum(rng.normal(0, 1e-4, len(tt))))
    mm = pd.DataFrame({"TIME_DT": tt, "OPEN": px, "HIGH": px + 0.05, "LOW": px - 0.05, "CLOSE": px, "SPREAD": 20.0, "C95": 30.0})
    q = pd.DatetimeIndex([tt[1500], tt[1500] + pd.Timedelta(seconds=30)])
    f1 = vol_features(mm, q)
    mm2 = mm.copy(); mm2.loc[1500:, "CLOSE"] *= 1.5
    f2 = vol_features(mm2, q[:1])
    assert np.allclose(f1.iloc[:1].to_numpy(), f2.to_numpy(), equal_nan=True), "features must not see the bar at t"
    sp = dict(SPEC_DEFAULT, horizon_min=60, min_window_bars=55)
    y, rg, cost = vol_labels(mm, q, sp)
    assert np.isfinite(y[0]) and np.isnan(y[1]), "label needs the exact bar at t"
    mm3 = mm.drop(range(1510, 1520)).reset_index(drop=True)
    assert np.isnan(vol_labels(mm3, q[:1], sp)[0][0]), "window with < 55 bars has no label"
    assert abs(cost[0] - 0.30) < 1e-12
    mm4 = mm.copy(); mm4.loc[1500, "C95"] = np.nan
    assert np.isnan(vol_labels(mm4, q[:1], sp)[0][0]), "no bound, no label"
    # walk-forward: trains only on windows ended before month start - purge, predicts eval months and extra rows
    tq = pd.date_range("2024-10-01", "2025-02-28", freq="15min")
    rq = np.random.default_rng(1)
    xq = rq.normal(size=len(tq))
    fq = pd.DataFrame({"t": tq, "y": (xq + rq.normal(size=len(tq)) > 0).astype(float), "a": xq})
    fq.loc[fq["t"] >= "2025-02-20", "y"] = np.nan
    spq = dict(SPEC_DEFAULT, first_eval="2025-01", last_eval="2025-02", purge_min=120)
    et = pd.DatetimeIndex(["2025-01-15 10:00", "2025-02-10 10:00", "2025-03-05 10:00"])
    pq, peq, fitsq = walk_forward(fq, ["a"], spq, et, pd.DataFrame({"a": [1.0, -1.0, 0.0]}))
    assert pq[fq["t"] < "2025-01-01"].isna().all() and pq[fq["t"] >= "2025-01-01"].notna().all()
    assert peq.iloc[0] > 0.5 > peq.iloc[1] and np.isnan(peq.iloc[2]), peq.tolist()
    last_train = fq.loc[fq["t"] + pd.Timedelta(minutes=60) <= pd.Timestamp("2025-02-01") - pd.Timedelta(minutes=120)]
    assert fitsq[1]["train_rows"] == int(last_train["y"].notna().sum())
    assert auc(fq.loc[pq.notna() & fq["y"].notna(), "y"].astype(bool), pq[pq.notna() & fq["y"].notna()]) > 0.6
    # stress re-simulation reports its own R (not the nominal run's)
    from types import SimpleNamespace
    fg = SimpleNamespace(get_spread_limit_points=lambda tp: 1e9, SL_ATR_MULT=1.0, TP_ATR_MULT=1.0, MIN_SL_PRICE=0.0,
                         MIN_TP_PRICE=0.0, LOSS_COOLDOWN_MINUTES=15)
    fs = SimpleNamespace(simulate_exit=lambda bars, entry, sl, tp: {"exit_time": bars["TIME_DT"].iloc[1], "exit_reason": "tp",
                                                                    "exit_price": 101.0, "r": (101.0 - entry) / sl})
    ms = pd.DataFrame({"TIME_DT": pd.date_range("2026-06-02 10:00", periods=6, freq="1min"), "OPEN": 100.0, "HIGH": 100.0,
                       "LOW": 100.0, "CLOSE": 100.0, "SPREAD": 10.0, "Q": 10.0})
    cs = pd.DataFrame({"bar_time": ms["TIME_DT"].iloc[:1], "atr": [1.0]})
    spst = dict(SPEC_DEFAULT, part="H007", extra_cost=0.0, stress=[2.0], swap_long_bp=0.0)
    st = stress_runs(fg, ms, cs, np.array([1]), ns(cs["bar_time"] + pd.Timedelta(minutes=1)), spst, fs, 1)
    assert abs(st["x2.0"]["mean_r"] - (1.0 - 0.2)) < 1e-12, st   # entry 100 + 10 x 0.01 x 2
    # decisions
    sp7 = dict(SPEC_DEFAULT)
    assert decide_h007(50, 40, {"ci95": [0.1, 0.2], "delta_mean_r": 0.15, "delta_net_r_per_day": 0.1}, sp7) == "inconclusive"
    assert decide_h007(300, 100, {"ci95": [0.01, 0.2], "delta_mean_r": 0.05, "delta_net_r_per_day": 0.0}, sp7) == "supported"
    assert decide_h007(300, 100, {"ci95": [0.01, 0.2], "delta_mean_r": 0.05, "delta_net_r_per_day": -0.1}, sp7) == "inconclusive"
    assert decide_h007(300, 100, {"ci95": [-0.2, 0.02], "delta_mean_r": -0.05, "delta_net_r_per_day": -0.1}, sp7) == "refuted"
    fx = {"diff": -0.2, "ci95": [-0.4, -0.01], "n_low": 50, "n_other": 200}
    assert decide_h013(5000, 0.54, fx, 300, sp7) == "refuted"
    assert decide_h013(5000, 0.7, fx, 300, sp7) == "supported"
    assert decide_h013(5000, 0.7, {**fx, "n_low": 10}, 300, sp7) == "inconclusive"
    assert decide_h013(5000, 0.7, {**fx, "diff": 0.0, "ci95": [-0.04, 0.05]}, 300, sp7) == "refuted"
    assert decide_h013(5000, 0.7, {**fx, "diff": -0.1, "ci95": [-0.3, 0.1]}, 300, sp7) == "inconclusive"
    # window guard
    try:
        check_window(dict(SPEC_DEFAULT, read_until="2026-12-21"))
        raise AssertionError("guard must refuse read_until at the floor")
    except SystemExit:
        pass
    try:
        check_window(dict(SPEC_DEFAULT, replay_end="2026-12-15"))
        raise AssertionError("guard must refuse exit margin past read_until")
    except SystemExit:
        pass
    print("selftest OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        selftest()
    else:
        print(__doc__)
