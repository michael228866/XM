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
    "csv": "GOLD#_M1_201401020000_202605082357.csv", "dev_start": "2018-11-01", "dev_end": "2023-01-01",
    "data_end": "2023-01-08", "hours": [23, 0, 1], "horizons": [15, 30, 60], "primary_horizon": 60,
    "max_exit_delay_min": 180, "gap_min": 5, "extra_cost": 0.085, "min_events": 200,
    "mult_base": {"entry": 1.54, "15": 1.63, "30": 1.98, "60": 2.06},
    "mult_conservative": {"entry": 2.06, "15": 2.11, "30": 3.22, "60": 3.88},
    "mult_d020": 1.21, "stress_s2": 1.5, "bootstrap_draws": 2000, "seed": 20261217,
}


def load_csv(path, end):
    f = pd.read_csv(path, sep="\t")
    f.columns = [c.strip("<>") for c in f.columns]
    f["TIME_DT"] = pd.to_datetime(f["DATE"] + " " + f["TIME"], format="%Y.%m.%d %H:%M:%S")
    f = f[f["TIME_DT"] < pd.Timestamp(end)]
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
    ev["DAY"] = ev["ENTRY_T"].dt.normalize()
    return ev.reset_index(drop=True)


def net(ev, h, m_entry, m_exit, extra):
    gross = ev["DIR"] * (ev[f"EXIT{h}_PX"] - ev["ENTRY_PX"])
    spread = np.where(ev["DIR"] > 0, ev["ENTRY_SPREAD"] * m_entry, ev[f"EXIT{h}_SPREAD"] * m_exit)
    paid_spread = np.where(ev["DIR"] > 0, ev["ENTRY_SPREAD"], ev[f"EXIT{h}_SPREAD"])
    cost = np.where(paid_spread > 0, spread * 0.01 + extra, np.nan)  # missing spread -> excluded, counted
    return gross - cost, gross


def boot_ci(x, day, draws, seed):
    f = pd.DataFrame({"x": x, "d": day}).dropna()
    g = f.groupby("d")["x"].agg(["sum", "count"]).to_numpy()
    rng = np.random.default_rng(seed)
    k = rng.integers(0, len(g), size=(draws, len(g)))
    bs = g[k, 0].sum(1) / g[k, 1].sum(1)
    return {"n": int(len(f)), "days": int(len(g)), "mean": round(float(f["x"].mean()), 4),
            "ci95": [round(float(np.quantile(bs, .025)), 4), round(float(np.quantile(bs, .975)), 4)]}


def break_even_m(ev, h, spec):
    mb = spec["mult_base"]
    f = lambda m: np.nanmean(net(ev, h, mb["entry"] * m, mb[str(h)] * m, spec["extra_cost"])[0])
    if f(0.0) <= 0:
        return 0.0
    if f(10.0) > 0:
        return 10.0
    lo, hi = 0.0, 10.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    return round((lo + hi) / 2, 4)


def evaluate(ev, spec):
    h0, mb, mc = spec["primary_horizon"], spec["mult_base"], spec["mult_conservative"]
    valid = ev[f"EXIT{h0}_PX"].notna()
    e = ev[valid].reset_index(drop=True)
    res = {"events_low_liquidity": int(len(ev)), "effective_events": int(len(e))}
    scen = {"base": (mb["entry"], mb), "conservative": (mc["entry"], mc),
            "S1_d020": (spec["mult_d020"], {str(h): spec["mult_d020"] for h in spec["horizons"]}),
            "S2_base_x1.5": (mb["entry"] * spec["stress_s2"], {str(h): mb[str(h)] * spec["stress_s2"] for h in spec["horizons"]})}
    table = {}
    for name, (me, mx) in scen.items():
        table[name] = {}
        for h in spec["horizons"]:
            n_, g_ = net(e, h, me, mx[str(h)], spec["extra_cost"])
            table[name][str(h)] = boot_ci(n_, e["DAY"], spec["bootstrap_draws"], spec["seed"])
            table[name][str(h)]["missing_cost"] = int(np.isnan(n_).sum() - np.isnan(g_).sum())
    gross = {str(h): boot_ci(e["DIR"] * (e[f"EXIT{h}_PX"] - e["ENTRY_PX"]), e["DAY"], spec["bootstrap_draws"], spec["seed"])
             for h in spec["horizons"]}
    atr = {str(h): boot_ci(net(e, h, mb["entry"], mb[str(h)], spec["extra_cost"])[0] / e["ATR"], e["DAY"],
                           spec["bootstrap_draws"], spec["seed"]) for h in spec["horizons"]}
    res.update({"net": table, "gross": gross, "net_base_in_atr": atr, "break_even_m": break_even_m(e, h0, spec),
                "by_direction_base": {d: boot_ci(net(e[e["DIR"] == s], h0, mb["entry"], mb[str(h0)], spec["extra_cost"])[0],
                                                 e.loc[e["DIR"] == s, "DAY"], spec["bootstrap_draws"], spec["seed"])
                                      for d, s in (("long_after_down", 1), ("short_after_up", -1))},
                "by_year_base": {int(y): boot_ci(net(g, h0, mb["entry"], mb[str(h0)], spec["extra_cost"])[0], g["DAY"],
                                                 spec["bootstrap_draws"], spec["seed"])
                                 for y, g in e.groupby(e["ENTRY_T"].dt.year)}})
    b, c = table["base"][str(h0)], table["conservative"][str(h0)]
    if res["effective_events"] < spec["min_events"]:
        outcome = "underpowered"
    elif b["mean"] <= 0:
        outcome = "refuted"
    elif b["ci95"][0] > 0 and c["mean"] > 0:
        outcome = "supported"
    else:
        outcome = "inconclusive"
    signs = {k: table[k][str(h0)]["mean"] > 0 for k in table}
    res["outcome"] = outcome
    res["cost_dependent"] = len(set(signs.values())) > 1
    res["signs_by_cost"] = signs
    return res


def run(run_dir, spec, trials):
    spec = {**SPEC_DEFAULT, **spec}
    bars = load_csv(spec["csv"], spec["data_end"])
    ev = build_events(bars, spec)
    res = evaluate(ev, spec)
    h0 = str(spec["primary_horizon"])
    b = res["net"]["base"][h0]
    summary = (f"H-012 {res['outcome']}: {res['effective_events']} events (low-liquidity 23/0/1, 2018-11..2022), "
               f"60-min mean net reversion with ESTIMATED cost base {b['mean']} (CI {b['ci95']}), conservative "
               f"{res['net']['conservative'][h0]['mean']}, D-020 1.21 {res['net']['S1_d020'][h0]['mean']}, "
               f"base x1.5 {res['net']['S2_base_x1.5'][h0]['mean']}; break-even multiplier scale {res['break_even_m']}; "
               f"cost_dependent {res['cost_dependent']}")
    report = "\n".join(["# H-012 low-liquidity spike reversion", "", summary, "",
                        "Costs are estimated (recent tick multipliers x historical bar SPREAD), not historical tick costs.",
                        "Evidence class: development (2018-2022 prices were inspected by other studies).", "",
                        "```json", json.dumps(res, indent=1, default=str), "```"])
    sha = hashlib.sha256(open(spec["csv"], "rb").read()).hexdigest()
    manifest = {"symbols": ["GOLD#"], "data_sources": [spec["csv"]], "source_files": [{"path": spec["csv"], "sha256": sha}],
                "timezone": "MT5 server time", "data_start_utc": spec["dev_start"], "data_end_utc": spec["data_end"],
                "train_start_utc": "not_applicable_no_training", "train_end_utc": "not_applicable_no_training",
                "train_rows": "not_applicable_no_training", "validation_start_utc": "not_applicable_no_training",
                "validation_end_utc": "not_applicable_no_training", "validation_rows": "not_applicable_no_training",
                "test_start_utc": spec["dev_start"], "test_end_utc": spec["dev_end"], "test_rows": int(len(bars)),
                "purge_details": "not_applicable_no_training", "embargo_details": "not_applicable_no_training",
                "raw_snapshot_retained": True, "reproducibility_claim": "CSV file with sha256",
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
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
