"""H-016 forward confirmation of the E-007 volatility-managed gold long (same rule, same costs, no change).

Window [2026-12-21, 2027-12-21) server dates: starts at the S4 protection floor so that no day in it had been read
when this was registered (GOLD# prices up to 2026-12-15 were read in E-039). run() refuses to execute before the
window has ended, so no partial result can be looked at. Rule (E-007, reviewed): EWMA(0.94) daily volatility,
weight = expanding median sigma (>= 60 days, all history from 2014) / sigma, capped at 2, decided at the prior close;
CONST_EQUAL_EXPOSURE holds the window's mean weight. Costs: spread 8e-5 x |weight change| (x1, x2, x3), long swap as a
constant rate of today's swap_long / last price per night (Thursday x3), swap x0.5 reported.
Decision (H-016 falsifier): Sharpe(MANAGED) - Sharpe(CONST_EQUAL_EXPOSURE) <= 0 at cost x1 -> refuted;
> 0 with month-bootstrap 95% CI lower bound > 0 and > 0 at cost x3 -> supported; otherwise inconclusive.
Report only (never part of the decision): the same difference inside two regimes fixed now -
trend = prior close above its 200-day simple average, other = the rest.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import research_eval_v1 as ev
from exp_vol_managed_v2 import managed_weights, net_returns, sharpe_diff_ci, window_eval

WINDOW = ("2026-12-21", "2027-12-21")


def regimes(close: pd.Series) -> pd.Series:
    """True = trend regime, known at the prior close (no look-ahead)."""
    return (close > close.rolling(200).mean()).shift(1).fillna(False).astype(bool)


def build_frame(d1: pd.DataFrame, swap_long_point: float, spec) -> pd.DataFrame:
    nights = np.where(d1["TIME_DT"].dt.dayofweek == 3, 3, 1)
    return pd.DataFrame({"TIME_DT": d1["TIME_DT"], "ret": d1["CLOSE"].pct_change(),
                         "carry": swap_long_point / d1["CLOSE"].iloc[-1] * nights,
                         "w": managed_weights(d1["CLOSE"], spec["lambda"], spec["cap"]),
                         "trend": regimes(d1["CLOSE"])}).dropna(subset=["ret", "w"])


def evaluate(frame: pd.DataFrame, spec) -> dict:
    f = frame[(frame["TIME_DT"] >= WINDOW[0]) & (frame["TIME_DT"] < WINDOW[1])].reset_index(drop=True)
    table = {}
    for m in spec["cost_multipliers"]:
        table[f"cost x{m}"], managed, eq = window_eval(f, spec, m, 1.0)
        if m == 1.0:
            ci = sharpe_diff_ci(managed, eq, f["TIME_DT"])
            base_m, base_e = managed, eq
    table["swap x0.5"] = window_eval(f, spec, 1.0, 0.5)[0]
    by_regime = {}
    for name, mask in (("trend", f["trend"]), ("other", ~f["trend"])):
        if mask.sum() >= 20:
            a, b = base_m[mask.to_numpy()], base_e[mask.to_numpy()]
            sa, sb = ev.daily_stats(a, f["TIME_DT"][mask]), ev.daily_stats(b, f["TIME_DT"][mask])
            by_regime[name] = {"days": int(mask.sum()), "sharpe_managed": sa["sharpe"], "sharpe_const": sb["sharpe"],
                               "sharpe_diff": round(sa["sharpe"] - sb["sharpe"], 3)}
        else:
            by_regime[name] = {"days": int(mask.sum()), "note": "fewer than 20 days"}
    d1x, d3x = table["cost x1.0"]["sharpe_diff"], table[f"cost x{float(max(spec['cost_multipliers']))}"]["sharpe_diff"]
    outcome = "refuted" if d1x <= 0 else ("supported" if ci[0] > 0 and d3x > 0 else "inconclusive")
    return {"outcome": outcome, "days": int(len(f)), "sharpe_diff": d1x, "ci95": ci, "sharpe_diff_cost_x3": d3x,
            "table": table, "by_regime_report_only": by_regime}


def run(run_dir, spec, trials):
    if datetime.now(timezone.utc) < datetime(2027, 12, 22, tzinfo=timezone.utc):
        raise SystemExit("H-016 window ends 2027-12-21: refusing to read or evaluate it earlier")
    import MetaTrader5 as mt5
    from research_run_v1 import mt5_manifest_data
    start, end = datetime(2014, 1, 1, tzinfo=timezone.utc), datetime(2027, 12, 22, tzinfo=timezone.utc)
    if not mt5.initialize(path=spec.get("terminal", r"D:\XM2\terminal64.exe")):
        raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        info = mt5.symbol_info("GOLD#")
        d1 = pd.DataFrame(mt5.copy_rates_range("GOLD#", mt5.TIMEFRAME_D1, start, end))
        manifest_data = mt5_manifest_data(mt5, ["GOLD#"], start, end, len(d1), [list(WINDOW)],
                                          "MT5 history can be revised by the broker")
    finally:
        mt5.shutdown()
    d1["TIME_DT"] = pd.to_datetime(d1["time"], unit="s")
    d1 = d1.rename(columns={"close": "CLOSE"})
    d1 = d1[d1["TIME_DT"] < WINDOW[1]].reset_index(drop=True)
    res = evaluate(build_frame(d1, info.swap_long * info.point, spec), spec)
    summary = (f"H-016 {res['outcome']}: Sharpe MANAGED - CONST_EQUAL_EXPOSURE {res['sharpe_diff']} (CI {res['ci95']}), "
               f"cost x3 {res['sharpe_diff_cost_x3']}, {res['days']} days {WINDOW[0]}..{WINDOW[1]}")
    return {"outcome": res["outcome"], "evidence_class": "confirmatory", "summary": summary,
            "failure_cause": "none" if res["outcome"] == "supported" else "information",
            "lessons": f"forward check of E-007 rule: {res['outcome']}",
            "next_questions": "sizing layer candidate" if res["outcome"] == "supported" else "no sizing change",
            "metrics": {**res, "mean_r": "n/a"}, "report": f"# H-016 forward\n\n{summary}\n",
            "manifest_data": manifest_data, "model_note": "no model; fixed EWMA volatility rule (E-007)"}


def selftest():
    spec = {"lambda": 0.94, "cap": 2.0, "spread_frac": 8e-5, "cost_multipliers": [1.0, 2.0, 3.0], "shuffle_draws": 20}
    rng = np.random.default_rng(1)
    t = pd.bdate_range("2014-01-02", "2027-12-31")
    vol = np.where((t.year % 2) == 0, 0.006, 0.015)
    close = pd.Series(1200 * np.exp(np.cumsum(rng.normal(0.0002, vol))), index=range(len(t)))
    d1 = pd.DataFrame({"TIME_DT": t, "CLOSE": close})
    r = regimes(close)
    assert not r.iloc[:200].any() and r.iloc[201] == bool(close.iloc[200] > close.iloc[1:201].mean())  # prior-close only
    res = evaluate(build_frame(d1[d1["TIME_DT"] < WINDOW[1]], -5.0, spec), spec)
    assert res["outcome"] in ("supported", "refuted", "inconclusive") and 240 <= res["days"] <= 262, res["days"]
    assert set(res["by_regime_report_only"]) == {"trend", "other"}
    try:
        run(None, spec, 1)
        raise AssertionError("ran before the window ended")
    except SystemExit as exc:
        assert "refusing" in str(exc)
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
