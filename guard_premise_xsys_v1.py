"""T-034 (diagnostic): does a low rolling PF (last 30 closed trades, >= 18, PF < 1.15 -- the RG rule shared by the
barrier simulator and gemini.py) predict a worse next trade? Barrier T-033 guard-free fixed-lot path + gemini T-009
and T-010 trades; plus the start-date sensitivity of the T-033 guard result. Pre-declared in AGENT_TASKS.md (2fcae6a).
  python guard_premise_xsys_v1.py <out_dir>   |   python guard_premise_xsys_v1.py selftest
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from gemini_sizing_weight_v1 import SETS
from sizing_risk_ablation_v1 import (BOOT, GUARDS, INIT, RISK, SEED, daily_series, load, sharpe, sim, standalone,
                                     week_boot_sharpe_diff)

WINDOW, MIN_TRADES, PF_MIN, MULT = 30, 18, 1.15, 0.5


def rg_flags(entry_t, exit_t, pnl):
    """Flag for each trade: PF of the last WINDOW trades closed before its entry (>= MIN_TRADES) is < PF_MIN.
    Trades are given in entry order."""
    entry_t, exit_t, pnl = np.asarray(entry_t), np.asarray(exit_t), np.asarray(pnl, float)
    order = np.argsort(exit_t, kind="stable")
    ex_sorted, pnl_sorted = exit_t[order], pnl[order]
    flags, pfs = np.zeros(len(pnl), bool), np.full(len(pnl), np.nan)
    for i, t0 in enumerate(entry_t):
        k = np.searchsorted(ex_sorted, t0, side="right")  # closed at or before entry
        if k < MIN_TRADES:
            continue
        r = pnl_sorted[max(0, k - WINDOW):k]
        gl = -r[r < 0].sum()
        pf = r[r > 0].sum() / gl if gl > 0 else np.inf
        pfs[i], flags[i] = pf, pf < PF_MIN
    return flags, pfs


def runs(flag):
    f = np.asarray(flag, int)
    return int(((f[1:] == 1) & (f[:-1] == 0)).sum() + (f[0] == 1)) if len(f) else 0


def diff_ci(x, flag, week, rng):
    """mean(x | flag) - mean(x | not flag), week clusters resampled jointly."""
    f = pd.DataFrame({"x": x, "f": flag, "w": week})
    g = f.groupby("w").apply(lambda d: pd.Series({"s1": d.loc[d.f, "x"].sum(), "n1": d.f.sum(),
                                                   "s0": d.loc[~d.f, "x"].sum(), "n0": (~d.f).sum()}),
                             include_groups=False).to_numpy(float)
    k = rng.integers(0, len(g), size=(BOOT, len(g)))
    s = g[k].sum(1)
    bs = s[:, 0] / np.maximum(s[:, 1], 1) - s[:, 2] / np.maximum(s[:, 3], 1)
    d0 = f.loc[f.f, "x"].mean() - f.loc[~f.f, "x"].mean()
    return {"diff": round(float(d0), 4), "ci95": [round(float(np.quantile(bs, .025)), 4), round(float(np.quantile(bs, .975)), 4)],
            "n_flag": int(f.f.sum()), "n_not": int((~f.f).sum()), "weeks": int(len(g))}


def gemini_frames():
    out = {}
    for name, (path, lo, hi, _extra) in SETS.items():
        t = pd.read_csv(path, parse_dates=["bar_time", "exit_time"])
        if lo:
            t = t[(t["bar_time"] >= pd.Timestamp(lo, tz="UTC")) & (t["bar_time"] < pd.Timestamp(hi, tz="UTC"))]
        t = t.dropna(subset=["r"]).sort_values("bar_time").reset_index(drop=True)
        out[name] = pd.DataFrame({"entry": t["bar_time"].dt.tz_convert(None), "exit": t["exit_time"].dt.tz_convert(None),
                                  "pnl": t["r"], "R": t["r"]})
    return out


def main(out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    P, df, probs, a = load()
    times = pd.DatetimeIndex(df["TIME_DT"]).tz_localize(None) if df["TIME_DT"].dt.tz is not None else pd.DatetimeIndex(df["TIME_DT"])
    tn = times.to_numpy()
    S_idx = np.flatnonzero(a["base"] & ~a["base_prev"])
    unit_lot = INIT * RISK / float(np.median(standalone(a, P, S_idx)["stop_cost"]))
    g0 = pd.DataFrame(sim(a, P, "LOT", set(), unit_lot=unit_lot)["trades"])
    systems = {"barrier": pd.DataFrame({"entry": tn[g0["entry_i"]], "exit": tn[g0["exit_i"]], "pnl": g0["unit"],
                                        "R": g0["unit"] / g0["stop_cost"]})}
    systems.update(gemini_frames())

    res, pooled = {"systems": {}}, []
    for name, s in systems.items():
        flag, pfs = rg_flags(s["entry"], s["exit"], s["pnl"])
        s = s.assign(flag=flag, week=name + ":" + pd.DatetimeIndex(s["entry"]).to_period("W-SUN").astype(str))
        s["day"] = pd.DatetimeIndex(s["exit"]).normalize()
        days = pd.bdate_range(s["day"].min(), s["day"].max())
        w = np.where(s["flag"], MULT, 1.0)
        d_plain = s.groupby("day")["R"].sum().reindex(days, fill_value=0.0)
        d_rg = (s["R"] * w).groupby(s["day"]).sum().reindex(days, fill_value=0.0)
        res["systems"][name] = {"trades": int(len(s)), "flagged": int(flag.sum()), "flag_runs": runs(flag),
                                "eligible": int(np.isfinite(pfs).sum()),
                                "R_flag_minus_not": diff_ci(s["R"].to_numpy(), flag, s["week"].to_numpy(), rng),
                                "sharpe_plain": round(sharpe(d_plain), 3), "sharpe_rg_weights": round(sharpe(d_rg), 3),
                                "rg_minus_plain_sharpe": week_boot_sharpe_diff(d_rg, d_plain, rng),
                                "descriptive_only": runs(flag) < 5}
        pooled.append(s[["R", "flag", "week"]])
        print(name, json.dumps(res["systems"][name]), flush=True)
    pdf = pd.concat(pooled, ignore_index=True)
    prim = diff_ci(pdf["R"].to_numpy(), pdf["flag"].to_numpy(), pdf["week"].to_numpy(), rng)
    prim["verdict"] = ("supported" if prim["diff"] < 0 and prim["ci95"][1] < 0 else
                       "reversed" if prim["diff"] >= 0 and prim["ci95"][0] > 0 else "inconclusive")
    res["primary_pooled"] = prim
    print("primary", json.dumps(prim), flush=True)

    # start-date sensitivity (barrier, T-033 guard result)
    starts = pd.date_range("2024-08-01", "2026-02-01", freq="MS")
    sens = []
    for st in starts:
        i0 = int(np.searchsorted(tn, np.datetime64(st)))
        b = {k: v[i0:] for k, v in a.items()}
        tt = times[i0:]
        days_all = pd.DatetimeIndex(np.unique(tt.normalize()))
        r = {lab: daily_series(sim(b, P, "PCT", on), tt, days_all, INIT)[0]
             for lab, on in (("none", set()), ("all", set(GUARDS)), ("RG", {"RG"}))}
        row = {"start": str(st.date()), "days": int(len(days_all)), "sharpe_none": round(sharpe(r["none"]), 3),
               "all_minus_none": round(sharpe(r["all"]) - sharpe(r["none"]), 3),
               "rg_minus_none": round(sharpe(r["RG"]) - sharpe(r["none"]), 3)}
        sens.append(row)
        print(row, flush=True)
    sd = pd.DataFrame(sens)
    res["start_date_sensitivity"] = {"rows": sens, "share_all_lt_0": round(float((sd["all_minus_none"] < 0).mean()), 3),
                                     "share_rg_lt_0": round(float((sd["rg_minus_none"] < 0).mean()), 3),
                                     "all_minus_none_quantiles": [round(float(x), 3) for x in sd["all_minus_none"].quantile([0, .25, .5, .75, 1])],
                                     "rg_minus_none_quantiles": [round(float(x), 3) for x in sd["rg_minus_none"].quantile([0, .25, .5, .75, 1])]}
    share = res["start_date_sensitivity"]["share_all_lt_0"]
    res["interpretation"] = {"premise": prim["verdict"],
                             "T033_B_not_start_artifact": bool(prim["verdict"] != "supported" and share >= 0.70)}
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res["interpretation"]), res["start_date_sensitivity"]["share_all_lt_0"])


def selftest():
    # rolling flag uses only trades closed at or before entry; PF < 1.15 over the last 30 with >= 18
    n = 40
    entry = pd.date_range("2025-01-01", periods=n, freq="h").to_numpy()
    exit_ = entry + np.timedelta64(30, "m")
    pnl = np.r_[-np.ones(20), np.ones(20) * 3]
    f, pf = rg_flags(entry, exit_, pnl)
    assert not f[:18].any() and np.isnan(pf[:18]).all()  # < 18 closed trades
    assert f[18] and f[19] and pf[18] == 0.0  # 18 losses closed
    # trade 30: last 30 closed = trades 0..29 -> 10 wins x3 / 20 losses = 1.5 -> not flagged
    assert not f[30] and abs(pf[30] - 1.5) < 1e-12
    # an overlapping trade still open at entry is not counted
    exit2 = exit_.copy(); exit2[17] = entry[18] + np.timedelta64(1, "m")
    f2, pf2 = rg_flags(entry, exit2, pnl)
    assert np.isnan(pf2[18])
    assert runs(np.array([0, 1, 1, 0, 1, 0, 0, 1])) == 3
    rng = np.random.default_rng(0)
    d = diff_ci(np.r_[np.zeros(10), np.ones(10)], np.r_[np.ones(10, bool), np.zeros(10, bool)], np.repeat(np.arange(5), 4), rng)
    assert d["diff"] == -1.0
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else main(sys.argv[1])
