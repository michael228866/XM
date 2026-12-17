"""T-026: timing value of daily trend states for a GOLD# long (pre-declared in AGENT_TASKS.md, commit d7de570).

Rules decided at the prior close, held the next day: S1 252-day return > 0, S2 close > SMA200, S3 63-day return > 0
(long/flat). Controls: ALWAYS_LONG, CONST_EQUAL_EXPOSURE (constant = the rule's mean exposure in the window), and
month-block SHUFFLED positions. Costs/swap as E-007 (exp_vol_managed_v2). Dev data only (D1 2014 .. 2026-09-01).
  python daily_trend_state_v1.py <out_dir>      |      python daily_trend_state_v1.py selftest
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import research_eval_v1 as ev
from exp_vol_managed_v2 import month_shuffle, net_returns, sharpe_diff_ci

END = datetime(2026, 9, 1, tzinfo=timezone.utc)
WINDOWS = {"2015_2019": ("2015-01-01", "2020-01-01"), "2020_2023": ("2020-01-01", "2024-01-01"),
           "2024_2026_08": ("2024-01-01", "2026-09-01"), "all": ("2015-01-01", "2026-09-01")}
SEED, DRAWS, SPREAD_POINTS = 20261217, 500, 30


def rules(close):
    """Position for day t, known at the close of t-1."""
    raw = {"S1_252d": close.pct_change(252) > 0, "S2_sma200": close > close.rolling(200).mean(),
           "S3_63d": close.pct_change(63) > 0}
    return {k: v.astype(float).where(close.shift(252 if k == "S1_252d" else 200 if k == "S2_sma200" else 63).notna())
            .shift(1) for k, v in raw.items()}


def evaluate(f, pos, cost_mult, swap_mult, rng, shuffle=True):
    spread = SPREAD_POINTS * 0.01 / f["CLOSE"] * cost_mult
    carry = f["carry"] * swap_mult
    w = pos.reset_index(drop=True)
    rule = net_returns(f["ret"], carry, w, spread)
    eq = net_returns(f["ret"], carry, np.full(len(f), w.mean()), spread)
    out = {"RULE": ev.daily_stats(rule, f["TIME_DT"]), "CONST_EQUAL_EXPOSURE": ev.daily_stats(eq, f["TIME_DT"]),
           "ALWAYS_LONG": ev.daily_stats(net_returns(f["ret"], carry, np.ones(len(f)), spread), f["TIME_DT"]),
           "exposure": round(float(w.mean()), 3), "switches": int(w.diff().abs().sum())}
    out["sharpe_diff"] = round(out["RULE"]["sharpe"] - out["CONST_EQUAL_EXPOSURE"]["sharpe"], 3)
    if shuffle:
        months = f["TIME_DT"].dt.to_period("M").reset_index(drop=True)
        sh = np.array([ev.daily_stats(net_returns(f["ret"], carry, month_shuffle(w, months, rng), spread),
                                      f["TIME_DT"])["sharpe"] for _ in range(DRAWS)])
        out["shuffled_share_ge"] = round(float(np.mean(sh >= out["RULE"]["sharpe"])), 4)
        out["shuffled_median"] = round(float(np.median(sh)), 3)
    return out, rule, eq


def main(out_dir):
    import MetaTrader5 as mt5
    assert mt5.initialize(path=r"D:\XM2\terminal64.exe"), mt5.last_error()
    try:
        info = mt5.symbol_info("GOLD#")
        d1 = pd.DataFrame(mt5.copy_rates_range("GOLD#", mt5.TIMEFRAME_D1, datetime(2014, 1, 1, tzinfo=timezone.utc), END))
    finally:
        mt5.shutdown()
    snap = Path(out_dir) / "d1_input.csv"  # v1.1 (Codex T-026 #4): keep the exact input
    snap.parent.mkdir(parents=True, exist_ok=True)
    d1.to_csv(snap, index=False)
    d1["TIME_DT"] = pd.to_datetime(d1["time"], unit="s")
    d1 = d1[d1["TIME_DT"] < END.replace(tzinfo=None)].rename(columns={"close": "CLOSE"}).reset_index(drop=True)
    nights = np.where(d1["TIME_DT"].dt.dayofweek == 3, 3, 1)
    base = pd.DataFrame({"TIME_DT": d1["TIME_DT"], "CLOSE": d1["CLOSE"], "ret": d1["CLOSE"].pct_change(),
                         "carry": info.swap_long * info.point / d1["CLOSE"].iloc[-1] * nights})
    pos = rules(d1["CLOSE"])
    rng = np.random.default_rng(SEED)
    res = {"meta": {"bars": len(d1), "first": str(d1["TIME_DT"].iloc[0]), "last": str(d1["TIME_DT"].iloc[-1]),
                    "swap_long_points": info.swap_long, "swap_short_points": info.swap_short,
                    "carry_per_night_frac": float(base["carry"].iloc[0] / nights[0]),
                    "swap_reference": "symbol_info at run time / last D1 close in window (as E-007: one constant rate)",
                    "swap_reference_close": float(d1["CLOSE"].iloc[-1]), "run_utc": datetime.now(timezone.utc).isoformat(),
                    "input_sha256": __import__("hashlib").sha256(snap.read_bytes()).hexdigest(),
                    "script_sha256": __import__("hashlib").sha256(Path(__file__).read_bytes()).hexdigest(),
                    "env": {"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__,
                            "MetaTrader5": mt5.__version__}, "version": "v1.1"}, "rules": {}}
    for name, p in pos.items():
        r = res["rules"][name] = {}
        for win, (a, b) in WINDOWS.items():
            m = (base["TIME_DT"] >= a) & (base["TIME_DT"] < b) & p.notna() & base["ret"].notna()
            f, pp = base[m].reset_index(drop=True), p[m]
            r[win] = {}
            for c in (1.0, 2.0, 3.0):
                r[win][f"cost x{c}"], rule_ret, eq_ret = evaluate(f, pp, c, 1.0, rng, shuffle=(c == 1.0))
                if c == 1.0 and win == "all":
                    r[win]["sharpe_diff_ci"] = sharpe_diff_ci(rule_ret, eq_ret, f["TIME_DT"], seed=SEED)
            for s in (0.5, 2.0):
                r[win][f"swap x{s}"] = evaluate(f, pp, 1.0, s, rng, shuffle=False)[0]
            # descriptive: next-day raw return by state, and long/short variant
            ret = f["ret"].to_numpy()
            on = pp.to_numpy() == 1
            r[win]["next_day_bp"] = {"long_state": round(float(ret[on].mean() * 1e4), 2),
                                     "flat_state": round(float(ret[~on].mean() * 1e4), 2) if (~on).any() else None,
                                     "days_long": int(on.sum()), "days_flat": int((~on).sum())}
            ls = pd.Series(np.where(on, 1.0, -1.0))
            short_carry = (info.swap_short * info.point / d1["CLOSE"].iloc[-1]
                           * np.where(f["TIME_DT"].dt.dayofweek == 3, 3, 1))  # swap credited/charged to a short
            ls_ret = (ls * f["ret"] + pd.Series(np.where(on, f["carry"], short_carry))
                      - SPREAD_POINTS * 0.01 / f["CLOSE"] * ls.diff().abs().fillna(1.0))
            r[win]["long_short_descriptive"] = ev.daily_stats(ls_ret, f["TIME_DT"])
        a = r["all"]["cost x1.0"]
        segs = [r[w]["cost x1.0"]["sharpe_diff"] for w in ("2015_2019", "2020_2023", "2024_2026_08")]
        if a["sharpe_diff"] <= 0:
            v = "no timing value"
        elif (all(x > 0 for x in segs) and r["all"]["sharpe_diff_ci"][0] > 0 and a["shuffled_share_ge"] <= 0.05 / 3
              and r["all"]["cost x3.0"]["sharpe_diff"] > 0):
            v = "timing has value (dev evidence)"
        else:
            v = "inconclusive"
        r["verdict"] = v
        print(name, v, "diff all", a["sharpe_diff"], r["all"]["sharpe_diff_ci"], "segs", segs, "shuffled",
              a["shuffled_share_ge"], "exp", a["exposure"], flush=True)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


def selftest():
    close = pd.Series(np.r_[np.linspace(100, 200, 300), np.linspace(200, 100, 300)])
    p = rules(close)
    assert p["S1_252d"].iloc[:253].isna().all() and p["S1_252d"].iloc[253] == 1.0  # needs 252 bars + 1-day lag
    # position at t uses close up to t-1 only: changing close[t] must not change pos[t]
    c2 = close.copy(); c2.iloc[400] = 10_000
    for k in p:
        assert p[k].iloc[400] == rules(c2)[k].iloc[400], k
    assert p["S3_63d"].iloc[-1] == 0.0
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else main(sys.argv[1])
