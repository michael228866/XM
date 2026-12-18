"""T-038 (diagnostic, pre-declared in AGENT_TASKS.md before computation): does the entry-time liquidity state
(spread in ATR units) predict the R BEFORE costs? barrier S episodes (T-033 test segment, standalone) and gemini T-009
strict replay trades. Development data only (before 2026-09-01).

    python -B liq_gross_edge_v1.py <out_dir>
    python -B liq_gross_edge_v1.py --selftest
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import sizing_risk_ablation_v1 as sra

ROOT = Path(__file__).resolve().parent
SEED = 20261218


def within_hour_rank(x, hour):
    """Percentile rank of x inside its entry hour (controls for the session pattern of spreads)."""
    return pd.Series(x).groupby(np.asarray(hour)).rank(pct=True).to_numpy()


def analyse(x, gross_r, net_r, hour, week, rng):
    q = pd.qcut(pd.Series(x).rank(method="first"), 5, labels=False)
    tab = pd.DataFrame({"q": q, "x": x, "g": gross_r, "n": net_r}).groupby("q").agg(
        n=("g", "size"), x_med=("x", "median"), gross_R=("g", "mean"), net_R=("n", "mean")).round(4)
    rho = sra.spearman_ci(x, gross_r, week, rng)
    verdict = ("liquidity_poor_lower_gross" if rho["ci95"][1] < 0 else
               "liquidity_poor_higher_gross" if rho["ci95"][0] > 0 else "inconclusive")
    return {"n": int(len(x)), "primary_rho_gross": rho, "verdict": verdict,
            "rho_net": sra.spearman_ci(x, net_r, week, rng),
            "rho_gross_within_hour": sra.spearman_ci(within_hour_rank(x, hour), gross_r, week, rng),
            "quintiles": tab.reset_index().to_dict("records")}


def barrier(rng):
    P, df, probs, a = sra.load()
    idx = np.flatnonzero(a["base"] & ~a["base_prev"])
    sa = sra.standalone(a, P, idx)
    sa = sa[sa["why"] != "data_end"]
    i = sa["i"].to_numpy()
    raw_spread = df["SPREAD"].to_numpy(float)[i]
    x = raw_spread / (sa["atr"].to_numpy() / 0.01)
    t = pd.DatetimeIndex(df["TIME_DT"].to_numpy()[i])
    wk = t.to_period("W-SUN").astype(str)
    res = analyse(x, (sa["gross"] / sa["stop_cost"]).to_numpy(), sa["R"].to_numpy(), sa["hour"].to_numpy(), wk, rng)
    # post-hoc (Codex r1): the declared y divides by stop_cost, which contains the spread -> mechanical coupling.
    # Price move per SL distance has no spread in it.
    sl = np.maximum(sa["atr"].to_numpy() * P["sl_atr"], P["min_sl_price"])
    res["posthoc_rho_price_move_per_sl"] = sra.spearman_ci(x, sa["gross"].to_numpy() / 100.0 / sl, wk, rng)
    q = pd.PeriodIndex(t, freq="Q").astype(str) != "2026Q1"
    res["posthoc_rho_declared_y_excluding_2026Q1"] = sra.spearman_ci(
        x[q], (sa["gross"] / sa["stop_cost"]).to_numpy()[q], wk[q], rng)
    res["weeks"] = int(len(set(wk)))
    res["window"] = [str(df["TIME_DT"].iloc[0]), str(df["TIME_DT"].iloc[-1])]
    return res


def gemini(rng):
    import gemini as g
    t = pd.read_csv(ROOT / "forward_reports/20261217_130439_t009_replay_v1_strict/trades.csv", parse_dates=["bar_time"])
    t = t[np.isfinite(t["r"]) & (t["bar_time"] < pd.Timestamp("2026-09-01", tz="UTC"))]  # declared window (v0 omitted this)
    atr = t["sl_distance"] / g.SL_ATR_MULT  # sl = max(ATR x 1.6, 0.6); rows at the floor flagged below
    floor = (t["sl_distance"] <= g.MIN_SL_PRICE + 1e-9)
    x = (t["spread_points"] / (atr / 0.01)).to_numpy()
    gross = (t["r"] + (t["spread_points"] * 0.01 + 0.085) / t["sl_distance"]).to_numpy()
    res = analyse(x, gross, t["r"].to_numpy(), t["bar_time"].dt.hour.to_numpy(),
                  t["bar_time"].dt.tz_localize(None).dt.to_period("W-SUN").astype(str), rng)
    res["window"] = [str(t["bar_time"].min()), str(t["bar_time"].max())]
    res["sl_at_floor"] = int(floor.sum())
    # correction (Codex r1): T-009 is the v1 replay: SL = 2.0 x ATR, no extra 0.085 cost, fixed 45-point spread gate
    atr_v1 = t["sl_distance"] / 2.0
    x_v1 = (t["spread_points"] / (atr_v1 / 0.01)).to_numpy()
    gross_v1 = (t["r"] + t["spread_points"] * 0.01 / t["sl_distance"]).to_numpy()
    wk = t["bar_time"].dt.tz_localize(None).dt.to_period("W-SUN").astype(str)
    res["corrected_v1_params"] = analyse(x_v1, gross_v1, t["r"].to_numpy(), t["bar_time"].dt.hour.to_numpy(), wk, rng)
    res["weeks"] = int(wk.nunique())
    res["caveat"] = ("TP/SL are placed from the ASK entry and exits are on the bid, so a win needs a bid move of tp + "
                     "spread: 'gross R' is mechanically coupled to x and cannot be read as a price-behaviour signal; "
                     "the declared formula also added a 0.085 cost T-009 never had and used today's SL multiple 1.6 "
                     "instead of v1's 2.0 (see corrected_v1_params)")
    return res


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    res = {"task": "T-038", "note": "development data, diagnostic; x = spread points / (ATR/0.01); y = R before costs",
           "barrier": barrier(rng), "gemini": gemini(rng)}
    import drl_trading_v2
    res["provenance"] = {
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "seed": SEED, "boot": sra.BOOT,
        "inputs_sha256": {str(f.name): hashlib.sha256(f.read_bytes()).hexdigest() for f in
                          [ROOT / "forward_reports/20261217_130439_t009_replay_v1_strict/trades.csv",
                           *sorted(Path(drl_trading_v2.DATA_DIR).glob("GOLD#_*.csv"))] if "snapshot" not in f.name},
        "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__,
        "code_sha256": {m: hashlib.sha256((ROOT / m).read_bytes()).hexdigest() for m in
                        ("sizing_risk_ablation_v1.py", "barrier_meta_overlay.py", "barrier_final_train.py",
                         "barrier_classifier_strategy.py", "drl_trading_v2.py", "gold_barrier_final_xgb.json")},
        "barrier_params": {k: v for k, v in __import__("barrier_final_train").FINAL_PARAMS.items()},
        "extra_cost_points": sra.EXTRA, "cost_mult": sra.COST_MULT}
    v = {res[s]["verdict"] for s in ("barrier", "gemini")}
    res["cross_system"] = next(iter(v)) if len(v) == 1 and "inconclusive" not in v else "not_consistent_or_inconclusive"
    (out / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


def selftest():
    rng = np.random.default_rng(1)
    n = 600
    x = rng.uniform(0, 1, n)
    wk = np.repeat(np.arange(60), 10).astype(str)
    hour = rng.integers(0, 24, n)
    r = analyse(x, -x + rng.normal(0, .3, n), -x - .1, hour, wk, rng)
    assert r["verdict"] == "liquidity_poor_lower_gross", r["primary_rho_gross"]
    r = analyse(x, rng.normal(0, 1, n), rng.normal(0, 1, n), hour, wk, rng)
    assert r["verdict"] == "inconclusive", r["primary_rho_gross"]
    assert abs(within_hour_rank(np.array([3., 1, 2, 5]), np.array([0, 0, 1, 1])) - [1, .5, .5, 1]).max() < 1e-12
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1])
