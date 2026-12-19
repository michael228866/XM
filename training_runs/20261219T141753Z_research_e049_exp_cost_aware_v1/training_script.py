"""H-029: a fixed cost-to-risk no-trade gate on the two SMC rules (H-027, H-028), against the ungated rules and
against no-trade.

Premise: the round-trip cost is a fixed amount of price while the stop distance (1R) varies, so cost in R units is
known before entry; if the gross (pre-cost) R does not rise with it, trades whose expected cost exceeds 0.10R lose
more net R on average, and skipping them improves net R per trade without lowering net R per day.

Ex-ante cost ratio = (spread of the decision minute x 1.21 + 0.085) / planned risk. Decision minute: the last minute
of the sweep bar (H-027, risk measured from its close) or of the FVG pattern's third bar (H-028, risk = midpoint to
stop). Gate: skip when the ratio > 0.10. H-027 trades are independent days, so gated = ungated minus the skipped
days; H-028 is re-run with the gate so a skipped order does not occupy. Development evidence only.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import exp_smc_structure_v1 as smc
from exp_intraday_momentum_v1 import week_ids

ROOT = Path(__file__).resolve().parent
SPEC_DEFAULT = {**{k: v for k, v in smc.SPEC_DEFAULT.items() if k != "part"},
                "max_cost_ratio": 0.10, "min_base": 200, "min_gated": 100, "bootstrap_draws": 5000,
                "seed": 20261221, "ci_level": 0.95}


def gross_r(t):
    return (t["usd"] + t["cost_usd"]) / t["risk"]


def pooled(frames):
    t = pd.concat([f[f["status"] == "trade"].assign(rule=name) for name, f in frames], ignore_index=True)
    return t.assign(week=week_ids(t["t_entry"]), gross_r=gross_r(t),
                    ratio=t["cost_ex_ante_usd"] / t["risk_ex_ante"])


def delta_boot(a, wa, b, wb, draws, seed, level):
    """Week-block bootstrap of mean(b) - mean(a); both strategies resampled with the same weeks."""
    weeks = np.union1d(wa, wb)
    ia = {w: np.flatnonzero(wa == w) for w in weeks}
    ib = {w: np.flatnonzero(wb == w) for w in weeks}
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(draws):
        pick = weeks[rng.integers(0, len(weeks), len(weeks))]
        xa = np.concatenate([ia[w] for w in pick])
        xb = np.concatenate([ib[w] for w in pick])
        if len(xa) and len(xb):
            vals.append(b[xb].mean() - a[xa].mean())
    q = (1 - level) / 2 * 100
    return [float(np.percentile(vals, q)), float(np.percentile(vals, 100 - q))]


def side_stats(t, n_days):
    if not len(t):
        return {"n": 0, "net_r_per_day": 0.0}
    r = t.sort_values("t_entry")["r"].to_numpy()
    eq = np.cumsum(r)
    return {"n": int(len(t)), "max_dd_r": float(min((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min(), 0.0)), "trades_per_day": len(t) / n_days,
            "coverage": t["t_entry"].dt.normalize().nunique() / n_days, "mean_r": float(r.mean()),
            "net_r_per_day": float(r.sum() / n_days), "net_bp_per_day": float(t["bp"].sum() / n_days),
            "win_rate": float((r > 0).mean()), "mean_gross_r": float(t["gross_r"].mean()),
            "mean_cost_r": float((t["cost_usd"] / t["risk"]).mean())}


def decide(base, gated, d_ci, d_day, spec):
    """1) base < 200 or gated < 100 trades -> inconclusive; 2) delta mean net R CI lower > 0, delta net R per day >= 0
    and gated net R per day > 0 (beats no-trade) -> supported; 3) delta CI upper < 0 -> refuted; 4) inconclusive."""
    if base["n"] < spec["min_base"] or gated["n"] < spec["min_gated"]:
        return "inconclusive"
    if d_ci[0] > 0 and d_day >= 0 and gated["net_r_per_day"] > 0:
        return "supported"
    if d_ci[1] < 0:
        return "refuted"
    return "inconclusive"


def run(run_dir, spec, trials):
    spec = {**SPEC_DEFAULT, **spec}
    bars, check = smc.load_bars(spec)
    b = smc.Bars(bars)
    lo, hi = np.datetime64(spec["start"], "D"), np.datetime64(spec["end"], "D")
    n_days = len(pd.bdate_range(spec["start"], pd.Timestamp(spec["end"]) - pd.Timedelta(days=1)))
    sw = smc.run_sweeps(b, smc.sweep_events(b, spec, lo, hi), spec)
    fe = smc.fvg_events(b, spec, lo, hi)
    fv = smc.run_fvg(b, fe, spec)
    fv_g = smc.run_fvg(b, fe, spec, max_cost_ratio=spec["max_cost_ratio"])
    base = pooled([("H-027", sw), ("H-028", fv)])
    sw_t = base[base["rule"] == "H-027"]
    gated = pd.concat([sw_t[sw_t["ratio"] <= spec["max_cost_ratio"]], pooled([("H-028", fv_g)])], ignore_index=True)
    a, wa, g, wg = base["r"].to_numpy(), base["week"].to_numpy(), gated["r"].to_numpy(), gated["week"].to_numpy()
    D, S, L = spec["bootstrap_draws"], spec["seed"], spec["ci_level"]
    sb, sg = side_stats(base, n_days), side_stats(gated, n_days)
    d_mean = float(g.mean() - a.mean())
    d_ci = delta_boot(a, wa, g, wg, D, S, L)
    d_day = sg["net_r_per_day"] - sb["net_r_per_day"]
    # premise: does gross R rise with the cost ratio? (Spearman, week-block CI)
    rr, gr, nr = base["ratio"].to_numpy(), base["gross_r"].to_numpy(), base["r"].to_numpy()
    sp = lambda x, y: float(pd.Series(x).rank().corr(pd.Series(y).rank()))
    uw, inv = np.unique(wa, return_inverse=True)
    groups = [np.flatnonzero(inv == k) for k in range(len(uw))]
    rng = np.random.default_rng(S)
    boots, boots_net = [], []
    for _ in range(1000):
        ix = np.concatenate([groups[p] for p in rng.integers(0, len(uw), len(uw))])
        boots.append(sp(rr[ix], gr[ix]))
        boots_net.append(sp(rr[ix], nr[ix]))
    q = np.quantile(base["ratio"], [0.25, 0.5, 0.75, 0.9])
    by_q = {str(k): side_stats(v, n_days) for k, v in base.groupby(pd.qcut(base["ratio"], 4, labels=False))}
    removed = base[(base["rule"] == "H-027") & (base["ratio"] > spec["max_cost_ratio"])]
    outcome = decide(sb, sg, d_ci, d_day, spec)
    stress = {}
    for m in spec["stress"]:  # report only: both rules and the gate re-run with spread x m (0.085 not scaled)
        sw_m = smc.run_sweeps(b, smc.sweep_events(b, spec, lo, hi), spec, m)
        bm = pooled([("H-027", sw_m), ("H-028", smc.run_fvg(b, fe, spec, m))])
        sw_mt = bm[bm["rule"] == "H-027"]
        gm = pd.concat([sw_mt[sw_mt["ratio"] <= spec["max_cost_ratio"]],
                        pooled([("H-028", smc.run_fvg(b, fe, spec, m, max_cost_ratio=spec["max_cost_ratio"]))])], ignore_index=True)
        stress[f"x{m}"] = {"base": side_stats(bm, n_days), "gated": side_stats(gm, n_days)}
    res = {"stitch_check": check, "weekdays": n_days, "max_cost_ratio": spec["max_cost_ratio"],
           "no_trade": {"n": 0, "net_r_per_day": 0.0},
           "base_pooled": sb, "gated_pooled": sg,
           "delta_mean_net_r": d_mean, "delta_ci95": d_ci, "delta_net_r_per_day": d_day,
           "by_rule": {name: {"base": side_stats(base[base["rule"] == name], n_days),
                              "gated": side_stats(gated[gated["rule"] == name], n_days)} for name in ("H-027", "H-028")},
           "by_side": {nm: {"base": side_stats(base[base["side"] == sd], n_days),
                            "gated": side_stats(gated[gated["side"] == sd], n_days)} for nm, sd in (("long", 1), ("short", -1))},
           "by_rule_side": {f"{rule}_{nm}": {"base": side_stats(base[(base["rule"] == rule) & (base["side"] == sd)], n_days),
                                             "gated": side_stats(gated[(gated["rule"] == rule) & (gated["side"] == sd)], n_days)}
                            for rule in ("H-027", "H-028") for nm, sd in (("long", 1), ("short", -1))},
           "ratio_quantiles": [float(x) for x in q], "share_above_gate": float((base["ratio"] > spec["max_cost_ratio"]).mean()),
           "spearman_ratio_gross_r": sp(rr, gr), "spearman_ratio_gross_r_ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
           "spearman_ratio_net_r": sp(rr, nr),
           "spearman_ratio_net_r_ci95": [float(np.percentile(boots_net, 2.5)), float(np.percentile(boots_net, 97.5))],
           "by_ratio_quartile": by_q,
           "h027_removed": side_stats(removed, n_days),
           "h028_gate_status": {str(k): int(v) for k, v in fv_g["status"].value_counts().items()},
           "h028_trades_only_with_gate": int(len(set(fv_g.loc[fv_g["status"] == "trade", "t"]) - set(fv.loc[fv["status"] == "trade", "t"]))),
           "spread_stress_report_only": stress, "outcome": outcome}
    base.to_csv(run_dir / "base_trades.csv", index=False)
    gated.to_csv(run_dir / "gated_trades.csv", index=False)
    summary = (f"H-029 {outcome}: cost/risk gate {spec['max_cost_ratio']}: base {sb['n']} trades mean {sb['mean_r']:.3f}R "
               f"{sb['net_r_per_day']:.3f}R/day; gated {sg['n']} mean {sg['mean_r']:.3f}R {sg['net_r_per_day']:.3f}R/day; "
               f"delta {d_mean:.3f}R CI {[round(x, 3) for x in d_ci]}; no-trade 0R/day")
    report = "\n".join(["# H-029 成本占風險比的不交易門檻（套用在 SMC 兩條規則）", "", summary, "",
                        "事前成本比 = (決策分鐘點差 × 1.21 + 0.085) ÷ 計畫風險；> 0.10 則不交易。H-027 每日最多一筆，直接剔除；H-028 加門檻重跑，未下單的不占用。",
                        "判定需要同時：平均淨 R 提高（CI 下界 > 0）、每日淨 R 不下降、門檻後每日淨 R > 0（勝過不交易）。",
                        "證據等級：development。", "", "```json", json.dumps(res, indent=1, default=str), "```"])
    sources = [{"path": spec["csv"], "sha256": spec["csv_sha256"], "retention_status": "local_only_not_durable (gitignored; identity by sha256)"},
               {"path": spec["raw_m1"], "sha256": spec["raw_m1_sha256"], "retention_status": "git (v2 run directory)"}]
    manifest = {"symbols": ["GOLD#"], "data_sources": [x["path"] for x in sources], "source_files": sources,
                "timezone": "MT5 server clock (UTC+2 winter / UTC+3 summer)",
                "data_start_utc": str(bars["TIME_DT"].iloc[0]) + " (server clock)", "data_end_utc": str(bars["TIME_DT"].iloc[-1]) + " (server clock)",
                "train_start_utc": "not_applicable_no_training", "train_end_utc": "not_applicable_no_training",
                "train_rows": "not_applicable_no_training", "validation_start_utc": "not_applicable_no_training",
                "validation_end_utc": "not_applicable_no_training", "validation_rows": "not_applicable_no_training",
                "test_start_utc": spec["start"] + " (server clock)", "test_end_utc": spec["end"] + " (server clock)",
                "test_rows": int(sb["n"]), "purge_details": "not_applicable_no_training", "embargo_details": "not_applicable_no_training",
                "raw_snapshot_retained": False,
                "reproducibility_claim": "code_and_parameters_only; every base and gated trade in base_trades.csv / gated_trades.csv (git); the CSV part of the M1 input is local only, identified by sha256",
                "stitch_check": check, "mt5_fetch": {"used": False, "not_applicable_reason": "CSV input"}}
    return {"outcome": outcome, "evidence_class": "development", "summary": summary,
            "failure_cause": {"supported": "none", "refuted": "information", "inconclusive": "method"}[outcome],
            "lessons": f"cost/risk gate on SMC rules: {outcome}",
            "next_questions": {"supported": "freeze; confirm on data after the freeze and on other strategies",
                               "refuted": "skipping high cost/risk trades lowers net R per trade on these rules",
                               "inconclusive": "evidence insufficient either way; no rule change from this result"}[outcome],
            "metrics": {**res, "trades_per_day": sg["trades_per_day"] if sg["n"] else 0.0,
                        "realized_win_rate": sg.get("win_rate"), "pf": "n/a", "mean_r": sg.get("mean_r"),
                        "pnl": f"{gated['r'].sum():.1f} R", "max_dd": "n/a"},
            "report": report, "manifest_data": manifest, "model_note": "no model; fixed cost/risk gate 0.10"}


def selftest():
    spec = dict(SPEC_DEFAULT)
    t = pd.DataFrame({"status": "trade", "t_entry": pd.to_datetime(["2024-03-04 10:00", "2024-03-05 10:00", "2024-03-12 10:00"]),
                      "usd": [1.0, -1.0, 0.5], "cost_usd": [0.2, 0.2, 0.2], "risk": [2.0, 2.0, 1.0],
                      "cost_ex_ante_usd": [0.2, 0.3, 0.2], "risk_ex_ante": [2.0, 2.0, 1.0], "r": [0.5, -0.5, 0.5], "bp": [1, -1, 1]})
    p = pooled([("H-027", t)])
    assert np.allclose(p["gross_r"], [0.6, -0.4, 0.7]) and np.allclose(p["ratio"], [0.1, 0.15, 0.2])
    ci = delta_boot(np.array([0.0, 1.0]), np.array([1, 2]), np.array([1.0, 2.0]), np.array([1, 2]), 200, 1, 0.95)
    assert abs(ci[0] - 1.0) < 1e-12 and abs(ci[1] - 1.0) < 1e-12, ci  # same weeks, constant +1 shift
    s0 = {"n": 300, "net_r_per_day": -0.1}
    assert decide(s0, {"n": 150, "net_r_per_day": 0.05}, [0.01, 0.2], 0.15, spec) == "supported"
    assert decide(s0, {"n": 150, "net_r_per_day": -0.02}, [0.01, 0.2], 0.08, spec) == "inconclusive"  # still loses
    assert decide(s0, {"n": 150, "net_r_per_day": -0.2}, [-0.2, -0.01], -0.1, spec) == "refuted"
    assert decide({"n": 100, "net_r_per_day": 0}, {"n": 150, "net_r_per_day": 1}, [1, 2], 1, spec) == "inconclusive"
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
