"""T-029 (diagnostic): barrier signal alpha ladder and lifecycle. Pre-declared in AGENT_TASKS.md (commit ae09e81).

Events have no position, cooldown or risk guards. Entry = event bar close. Fixed-horizon returns h minutes ahead
(first bar at/after t+h, missing if > 180 min late). Barrier exits replay simulate_barrier's rules event by event.
  python alpha_ladder_v1.py <out_dir>   |   python alpha_ladder_v1.py selftest
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

HORIZONS = (5, 15, 30, 60, 120, 180, 240, 480, 1440)
SEED, BOOT, COST_MULT, EXTRA = 20261217, 2000, 1.204, 5.0
SESSIONS = {"rollover_23_01": (23, 0, 1), "asia_02_09": tuple(range(2, 10)), "london_10_15": tuple(range(10, 16)),
            "new_york_16_20": tuple(range(16, 21)), "late_21_22": (21, 22)}


def forward_returns(times, close, h):
    target = times + np.timedelta64(h, "m")
    k = np.searchsorted(times, target)
    ok = k < len(times)
    kk = np.where(ok, k, 0)
    ok &= (times[kk] - target) <= np.timedelta64(180, "m")
    return np.where(ok, close[kk] - close, np.nan)


def barrier_exits(idx, o, h, l, c, atr, p):
    """Gross exit - entry for long entries at close[idx], simulate_barrier rules: per bar after entry, open beyond
    stop -> stop at open; open beyond take -> take at open; low <= stop -> stop; high >= take -> take; at max_hold
    bars exit at close; past data end exit at the last close. Returns (gross, reason)."""
    n, m = len(c), int(p["max_hold"])
    entry = c[idx]
    tp = np.maximum(atr[idx] * p["tp_atr"], p["min_tp_price"])
    sl = np.maximum(atr[idx] * p["sl_atr"], p["min_sl_price"])
    take, stop = entry + tp, entry - sl
    gross, reason = np.full(len(idx), np.nan), np.full(len(idx), "", dtype=object)
    for a in range(0, len(idx), 4000):
        ii = idx[a:a + 4000]
        win = ii[:, None] + np.arange(1, m + 1)[None, :]
        inside = win < n
        w = np.where(inside, win, n - 1)
        O, H, L, C = o[w], h[w], l[w], c[w]
        st, tk = stop[a:a + 4000, None], take[a:a + 4000, None]
        gs = (O <= st) & inside
        gt = ~gs & (O >= tk) & inside
        s = ~gs & ~gt & (L <= st) & inside
        t = ~gs & ~gt & ~s & (H >= tk) & inside
        to = np.zeros_like(gs); to[:, m - 1] = True
        to &= inside
        any_ = gs | gt | s | t | to
        first = np.where(any_.any(1), any_.argmax(1), -1)
        r = np.arange(len(ii))
        f = np.clip(first, 0, m - 1)
        px = np.select([gs[r, f], gt[r, f], s[r, f], t[r, f]], [O[r, f], O[r, f], st[:, 0], tk[:, 0]], C[r, f])
        why = np.select([gs[r, f] | s[r, f], gt[r, f] | t[r, f]], ["sl", "tp"], "timeout").astype(object)
        end = first < 0  # data ended before any exit: simulator closes at the last price
        px = np.where(end, c[-1], px)
        why[end] = "data_end"
        gross[a:a + 4000] = px - entry[a:a + 4000]
        reason[a:a + 4000] = why
    return gross, reason


def episodes(flag):
    prev = np.r_[False, flag[:-1]]
    return flag & ~prev


def mean_ci(x, day, rng):
    f = pd.DataFrame({"x": x, "d": day}).dropna()
    if len(f) < 3:
        return {"n": int(len(f))}
    g = f.groupby("d")["x"].agg(["sum", "count"]).to_numpy()
    k = rng.integers(0, len(g), size=(BOOT, len(g)))
    bs = g[k, 0].sum(1) / g[k, 1].sum(1)
    return {"n": int(len(f)), "days": int(len(g)), "mean": round(float(f["x"].mean()), 4),
            "ci95": [round(float(np.quantile(bs, .025)), 4), round(float(np.quantile(bs, .975)), 4)]}


def diff_ci(a, da, b, db, rng):
    """Mean(a) - mean(b), both resampled by the same day clusters."""
    fa, fb = pd.DataFrame({"x": a, "d": da}).dropna(), pd.DataFrame({"x": b, "d": db}).dropna()
    days = np.union1d(fa["d"].unique(), fb["d"].unique())
    ga = fa.groupby("d")["x"].agg(["sum", "count"]).reindex(days, fill_value=0).to_numpy()
    gb = fb.groupby("d")["x"].agg(["sum", "count"]).reindex(days, fill_value=0).to_numpy()
    k = rng.integers(0, len(days), size=(BOOT, len(days)))
    bs = ga[k, 0].sum(1) / np.maximum(ga[k, 1].sum(1), 1) - gb[k, 0].sum(1) / np.maximum(gb[k, 1].sum(1), 1)
    return {"diff": round(float(fa["x"].mean() - fb["x"].mean()), 4),
            "ci95": [round(float(np.quantile(bs, .025)), 4), round(float(np.quantile(bs, .975)), 4)]}


def pf(x):
    x = x[~np.isnan(x)]
    return round(float(x[x > 0].sum() / -x[x < 0].sum()), 4) if (x < 0).any() else None


def main(out_dir):
    from barrier_final_train import FINAL_PARAMS as P
    from barrier_meta_overlay import load_final_model, split_overlay_data
    from barrier_week_shift_v1 import week_shift
    _, features, _, _, overlay_train, df = split_overlay_data()
    probs = load_final_model().predict_proba(df[features]).astype("float32")
    rng = np.random.default_rng(SEED)
    times = df["TIME_DT"].to_numpy("datetime64[ns]")
    o, h, l, c, atr = (df[k].to_numpy(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE", "ATR"))
    hour, wd, rsi = df["TIME_DT"].dt.hour.to_numpy(), df["TIME_DT"].dt.dayofweek.to_numpy(), df["M1_RSI"].to_numpy(float)
    day = df["TIME_DT"].dt.normalize().to_numpy()
    filt = np.isin(hour, P["allowed_entry_hours"]) & np.isin(wd, P["allowed_entry_weekdays"]) & np.isfinite(atr) & (atr > 0)
    for lo, hi in P["excluded_rsi_ranges"]:
        filt &= ~((rsi >= lo) & (rsi <= hi))
    thr = P["threshold"]
    buy_sig = lambda pr: filt & (pr[:, 1] >= thr) & (pr[:, 1] >= pr[:, 2])
    S = episodes(buy_sig(probs))
    X = episodes(filt & (probs[:, 2] >= thr) & (probs[:, 2] > probs[:, 1]))
    P0 = filt
    fr = {hh: forward_returns(times, c, hh) for hh in HORIZONS}
    cost = (df["SPREAD"].to_numpy(float) * COST_MULT + EXTRA) * 0.01
    res = {"counts": {"P0_bars": int(P0.sum()), "S_episodes": int(S.sum()), "X_episodes": int(X.sum())}}

    # D2/D4/D6 lifecycle (price and ATR units)
    life = {}
    for hh in HORIZONS:
        r = fr[hh]
        life[hh] = {"P0": mean_ci(r[P0], day[P0], rng), "S": mean_ci(r[S], day[S], rng),
                    "S_minus_P0": diff_ci(r[S], day[S], r[P0], day[P0], rng),
                    "X_minus_P0": diff_ci(r[X], day[X], r[P0], day[P0], rng),
                    "S_minus_P0_atr": diff_ci((r / atr)[S], day[S], (r / atr)[P0], day[P0], rng),
                    "increment_over_cost": None}
        life[hh]["increment_over_cost"] = round(life[hh]["S_minus_P0"]["diff"] / float(np.mean(cost[S])), 3)
    res["lifecycle"] = {str(k): v for k, v in life.items()}
    res["mean_cost_S"] = round(float(np.mean(cost[S])), 4)

    # Ladder
    iS, iP = np.flatnonzero(S), np.flatnonzero(P0)
    gS, whyS = barrier_exits(iS, o, h, l, c, atr, P)
    gP, whyP = barrier_exits(iP, o, h, l, c, atr, P)
    netS = gS - cost[iS]
    res["ladder"] = {"L0_P0_fixed180": life[180]["P0"], "L1_S_fixed180": life[180]["S"],
                     "L2_S_barrier_gross": mean_ci(gS, day[iS], rng), "L2p_P0_barrier_gross": mean_ci(gP, day[iP], rng),
                     "L3_S_barrier_net": mean_ci(netS, day[iS], rng),
                     "L3_event_pf": pf(netS), "L2_event_pf_gross": pf(gS), "L2p_event_pf_gross": pf(gP),
                     "S_exit_reasons": pd.Series(whyS).value_counts().to_dict(),
                     "P0_exit_reasons": pd.Series(whyP).value_counts().to_dict()}
    t028 = Path("forward_reports/20261217_t028_horizon_scale/result.json")
    res["ladder"]["L4_simulator"] = json.loads(t028.read_text())["K1"] if t028.exists() else None
    # D3 exit structure: paired barrier - fixed 180 on the same events
    res["D3_exit_minus_fixed180"] = {"S": mean_ci(gS - fr[180][iS], day[iS], rng),
                                     "P0": mean_ci(gP - fr[180][iP], day[iP], rng)}
    res["D1_increment_fixed180"] = life[180]["S_minus_P0"]
    res["interaction"] = {"selection_under_fixed180": life[180]["S_minus_P0"],
                          "selection_under_barrier": diff_ci(gS, day[iS], gP, day[iP], rng)}
    # D1 rank vs 93 whole-week shifts (fixed 180 and barrier gross means)
    tt = pd.DatetimeIndex(df["TIME_DT"])
    start = tt[0].normalize() - pd.Timedelta(days=tt[0].dayofweek)
    weeks = int((tt[-1] - start) // pd.Timedelta(days=7)) + 1
    gP_full = np.full(len(df), np.nan); gP_full[iP] = gP
    null = []
    for k in range(1, weeks):
        Sk = episodes(buy_sig(week_shift(tt, probs, k, start, weeks)))
        null.append({hh: float(np.nanmean(fr[hh][Sk])) for hh in HORIZONS} | {"barrier": float(np.nanmean(gP_full[Sk])),
                                                                              "n": int(Sk.sum())})
    nf = pd.DataFrame(null)
    obs = {hh: float(np.nanmean(fr[hh][S])) for hh in HORIZONS} | {"barrier": float(np.nanmean(gS))}
    res["null_rank"] = {str(k): {"observed": round(v, 4), "null_p50": round(float(nf[k].median()), 4),
                                 "p_one_sided": round(float((1 + (nf[k] >= v).sum()) / (1 + len(nf))), 4)}
                        for k, v in obs.items()}
    res["null_episodes"] = {"p05": float(nf["n"].quantile(.05)), "p50": float(nf["n"].median()), "p95": float(nf["n"].quantile(.95))}
    # D7 states
    q = np.nanquantile(overlay_train["ATR"].to_numpy(float), [1 / 3, 2 / 3])
    tert = np.digitize(atr, q)
    sess = np.array([next((k for k, v in SESSIONS.items() if hh in v), "other") for hh in hour])
    states = {}
    for name, lab in (("session", sess), ("atr_tercile", tert)):
        for v in np.unique(lab[P0]):
            mP, mS = P0 & (lab == v), S & (lab == v)
            sel = np.isin(iS, np.flatnonzero(mS))
            states[f"{name}={v}"] = {"S_n": int(mS.sum()),
                                     "S_minus_P0_fixed180": diff_ci(fr[180][mS], day[mS], fr[180][mP], day[mP], rng),
                                     "L3_net": mean_ci(netS[sel], day[iS][sel], rng)}
    res["states"] = states
    res["atr_tercile_cuts_from_overlay_train"] = [round(float(x), 4) for x in q]
    # Alpha-vanishing step (pre-declared mechanical rule)
    steps = [("L1", res["ladder"]["L1_S_fixed180"]["ci95"][0]), ("L2", res["ladder"]["L2_S_barrier_gross"]["ci95"][0]),
             ("L3", res["ladder"]["L3_S_barrier_net"]["ci95"][0])]
    first = next((s for s, lo in steps if lo <= 0), None)
    res["vanishing_step"] = ("signal increment insufficient (L1)" if first == "L1" else first or
                             "none of L1-L3; compare L4 simulator")
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("counts", "ladder", "D3_exit_minus_fixed180", "interaction", "vanishing_step",
                                          "mean_cost_S")}, indent=1, default=str))


def selftest():
    from barrier_classifier_strategy import evaluate
    from barrier_final_train import FINAL_PARAMS
    p = {**FINAL_PARAMS, "risk_per_trade": None, "allowed_entry_hours": None, "allowed_entry_weekdays": None,
         "excluded_rsi_ranges": [], "extra_cost_points": 0.0, "rolling_guard_window": None, "max_daily_loss_pct": None,
         "loss_streak_threshold": None, "loss_streak_pause_threshold": None, "drawdown_guard_start_pct": None}
    rng = np.random.default_rng(1)
    for case in range(40):
        n = 400
        c = 2000 + np.cumsum(rng.normal(0, 1.2, n))
        o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.8, n)
        h = np.maximum(o, c) + rng.random(n) * 1.5
        l = np.minimum(o, c) - rng.random(n) * 1.5
        atr = np.full(n, 2.0 + case * 0.05)
        i = 10 + case
        probs = np.zeros((n, 3), dtype="float32"); probs[:, 0] = 1.0
        probs[i] = [0.0, 1.0, 0.0]
        s = evaluate(p, c, atr, probs, hours=np.zeros(n, np.int16), weekdays=np.zeros(n, np.int8),
                     dates=np.zeros(n, dtype=object), rsi_values=np.full(n, 50.0), entry_risk_mult=None,
                     highs=h, lows=l, opens=o, spread_points_values=np.full(n, 1e-6))
        g, why = barrier_exits(np.array([i]), o, h, l, c, atr, p)
        sim_gross = (s["balance"] - p["initial_balance"]) / 100.0
        assert abs(sim_gross - g[0]) < 1e-6, (case, sim_gross, g[0], why)
    t = np.array(["2024-01-05T23:00", "2024-01-05T23:10", "2024-01-08T01:00"], dtype="datetime64[ns]")
    r = forward_returns(t, np.array([1.0, 2.0, 5.0]), 5)
    assert r[0] == 1.0 and np.isnan(r[1]) and np.isnan(r[2])  # 23:10+5 -> Monday is > 180 min late
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else main(sys.argv[1])
