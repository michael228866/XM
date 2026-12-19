"""H-030: London sweep continuation. A post-hoc hypothesis from E-046 (H-027): after the first London 5-minute bar
that pierces the Asian range and closes back inside, trading the reversal held to 20:00 lost -6.2 bp; the
continuation side (with the pierce) may carry the move. Because the idea came from 2019-2026, that period is only
descriptive here. The test uses 2014-01-02..2018-10-31, never used to compute this rule, as an independent data
quality condition (D-016): M1 SPREAD is missing there, so the cost is a fixed 21 points (2019 median, server hours
9-20) x 1.21 + 0.085 USD/oz. Same events as H-027 (exp_smc_structure_v1.sweep_events); side = pierce direction;
entry at the next minute's open; exit at the open of the first quote at or after 20:00 (no stop, no target).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import exp_smc_structure_v1 as smc
from exp_h012_v1 import load_csv
from exp_intraday_momentum_v1 import describe, sha256, week_ids

ROOT = Path(__file__).resolve().parent
SPEC_DEFAULT = {**{k: v for k, v in smc.SPEC_DEFAULT.items() if k != "part"},
                "test_start": "2014-01-02", "test_end": "2018-11-01", "test_split": "2017-01-01",
                "est_spread_points": 21.0, "bootstrap_draws": 5000, "seed": 20261222, "ci_level": 0.95,
                "min_trades": 200}


def continuation(b, events, spec, k_mult=1.0):
    k = spec["k"] * k_mult
    rows = []
    for ev in events:
        if "side" not in ev:
            continue
        side = -ev["side"]  # H-027 traded the reversal; continuation goes with the pierce
        i = ev["i_sweep_end"] + 1
        d = np.datetime64(ev["day"], "ns")
        if i >= len(b.T) or b.T[i] - b.T[i - 1] > np.timedelta64(1, "m") or b.T[i] >= d + smc.hm(spec["london"][1]):
            rows.append({"day": ev["day"], "side": side, "status": "no_entry_bar"}); continue
        i_end = smc.first_at_or_after(b, d + smc.hm(spec["sweep_exit"]))
        if i_end >= len(b.T):
            raise ValueError("data end before timeout quote; extend input, do not backdate an exit")
        entry = b.O[i] + (b.S[i] * k if side > 0 else 0.0)
        px, ix, why = smc.bracket(b, i, side, -np.inf * side, np.inf * side, i_end, k)
        res = smc.settle(b, side, entry, px, i, ix, 1.0, spec, k)
        rows.append({"day": ev["day"], "side": side, "status": "trade", "t_entry": pd.Timestamp(b.T[i]),
                     "t_exit": pd.Timestamp(b.T[ix]), "entry": entry, "exit": px, "reason": why,
                     **{c: res[c] for c in ("usd", "bp", "nights", "swap_usd", "spread_usd", "cost_usd")}})
    return pd.DataFrame(rows)


def stats(t, n_days, spec, split):
    t = t[t["status"] == "trade"] if len(t) else t
    if not len(t):
        return {"n": 0}
    bp = t["bp"].to_numpy()
    w = week_ids(t["t_entry"])
    early = (t["t_entry"] < pd.Timestamp(split)).to_numpy()
    return {"n": int(len(t)), "trades_per_day": len(t) / n_days, "net_bp_per_day": float(bp.sum() / n_days),
            "bp": describe(bp), "ci_bp": smc.boot(lambda i: bp[i].mean(), w, spec["bootstrap_draws"], spec["seed"], spec["ci_level"]),
            "halves_bp": {"early": float(bp[early].mean()) if early.any() else None,
                          "late": float(bp[~early].mean()) if (~early).any() else None},
            "by_side_bp": {("long" if s > 0 else "short"): describe(g["bp"]) for s, g in t.groupby("side")},
            "by_year_bp": {str(y): describe(g["bp"]) for y, g in t.groupby(t["t_entry"].dt.year)},
            "mean_cost_bp": float((t["cost_usd"] / t["entry"] * 1e4).mean())}


def decide(s, stress15, spec):
    """n < 200 -> inconclusive; CI lower > 0, both halves > 0, spread x1.5 mean > 0 and long and short each > 0 ->
    supported; point mean <= 0 -> refuted; else inconclusive."""
    if s["n"] < spec["min_trades"]:
        return "inconclusive"
    halves = [v for v in s["halves_bp"].values() if v is not None]
    sides = [s["by_side_bp"].get(x, {}).get("net_mean") for x in ("long", "short")]
    if (s["ci_bp"][0] > 0 and len(halves) == 2 and min(halves) > 0 and stress15 > 0
            and all(v is not None and v > 0 for v in sides)):
        return "supported"
    if s["bp"]["net_mean"] <= 0:
        return "refuted"
    return "inconclusive"


def run(run_dir, spec, trials):
    spec = {**SPEC_DEFAULT, **spec}
    if sha256(ROOT / spec["csv"]) != spec["csv_sha256"]:
        raise SystemExit("CSV does not match its preregistered SHA-256")
    old = load_csv(ROOT / spec["csv"], pd.Timestamp(spec["test_start"]) - pd.Timedelta(days=3), pd.Timestamp("2018-11-10"))
    if (old.loc[old["TIME_DT"] < pd.Timestamp(spec["test_end"]), "SPREAD"] > 0).mean() > 0.5:
        raise SystemExit("unexpected: SPREAD present in the test window; the fixed-cost assumption was registered for a missing field")
    old = old.assign(SPREAD=spec["est_spread_points"])  # fixed estimated cost (the field is 0 before 2018-10)
    b = smc.Bars(old)
    lo, hi = np.datetime64(spec["test_start"], "D"), np.datetime64(spec["test_end"], "D")
    n_days = len(pd.bdate_range(spec["test_start"], pd.Timestamp(spec["test_end"]) - pd.Timedelta(days=1)))
    ev = smc.sweep_events(b, spec, lo, hi)
    t = continuation(b, ev, spec)
    s = stats(t, n_days, spec, spec["test_split"])
    stress = {f"x{m}": stats(continuation(b, ev, spec, m), n_days, spec, spec["test_split"]) for m in spec["stress"]}
    s["stress"] = {k: {"mean_bp": v["bp"]["net_mean"] if v["n"] else None, "net_bp_per_day": v.get("net_bp_per_day")}
                   for k, v in stress.items()}
    s["outcome"] = decide(s, s["stress"]["x1.5"]["mean_bp"] or -1.0, spec)
    s["day_counts"] = {str(k): int(v) for k, v in pd.DataFrame(ev)["skip"].fillna("event").value_counts().items()}
    t.to_csv(run_dir / "h030_test_days.csv", index=False)
    # descriptive only (the period that generated the idea), real SPREAD
    bars, check = smc.load_bars(spec)
    b2 = smc.Bars(bars)
    n2 = len(pd.bdate_range(spec["start"], pd.Timestamp(spec["end"]) - pd.Timedelta(days=1)))
    t2 = continuation(b2, smc.sweep_events(b2, spec, np.datetime64(spec["start"], "D"), np.datetime64(spec["end"], "D")), spec)
    t2.to_csv(run_dir / "h030_posthoc_2019_2026.csv", index=False)
    res = {"test_window": [spec["test_start"], spec["test_end"]], "weekdays": n_days,
           "no_trade": {"n": 0, "net_bp_per_day": 0.0}, "test": s,
           "posthoc_2019_2026_descriptive_not_evidence": stats(t2, n2, spec, spec["split"]),
           "stitch_check": check, "outcome": s["outcome"]}
    outcome = s["outcome"]
    summary = (f"H-030 {outcome}: London sweep continuation, 2014-01..2018-10 (fixed est. cost): {s['n']} trades, mean "
               f"{s['bp']['net_mean']:.2f} bp CI {[round(x, 2) for x in s['ci_bp']]}, {s['net_bp_per_day']:.2f} bp/day; "
               f"no-trade 0" if s["n"] else f"H-030 {outcome}: 0 trades")
    report = "\n".join(["# H-030 倫敦掃單後延續（事後假設，以 2014–2018 獨立檢驗）", "", summary, "",
                        "這個假設來自 E-046（H-027）的事後觀察；2019–2026 的數字只是描述，不是證據。檢驗期 2014-01-02..2018-10-31 從未用來計算這條規則，但 2018 年前的資料有已知品質問題（D-016：換日時段型態放大），點差欄位為 0，成本固定估為 21 點 × 1.21 + 0.085 USD/oz（2019 年伺服器 9–20 時中位數）。",
                        "證據等級：development（獨立資料品質條件下的檢驗；前瞻確認另行登記）。", "",
                        "```json", json.dumps(res, indent=1, default=str), "```"])
    sources = [{"path": spec["csv"], "sha256": spec["csv_sha256"], "retention_status": "local_only_not_durable (gitignored; identity by sha256)"},
               {"path": spec["raw_m1"], "sha256": spec["raw_m1_sha256"], "retention_status": "git (v2 run directory)"}]
    manifest = {"symbols": ["GOLD#"], "data_sources": [x["path"] for x in sources], "source_files": sources,
                "timezone": "MT5 server clock (UTC+2 winter / UTC+3 summer)",
                "data_start_utc": str(old["TIME_DT"].iloc[0]) + " (server clock)", "data_end_utc": str(bars["TIME_DT"].iloc[-1]) + " (server clock)",
                "train_start_utc": "not_applicable_no_training", "train_end_utc": "not_applicable_no_training",
                "train_rows": "not_applicable_no_training", "validation_start_utc": "not_applicable_no_training",
                "validation_end_utc": "not_applicable_no_training", "validation_rows": "not_applicable_no_training",
                "test_start_utc": spec["test_start"] + " (server clock)", "test_end_utc": spec["test_end"] + " (server clock)",
                "test_rows": int(s["n"]), "purge_details": "not_applicable_no_training", "embargo_details": "not_applicable_no_training",
                "raw_snapshot_retained": False,
                "reproducibility_claim": "code_and_parameters_only; every test-window and post-hoc trade in h030_test_days.csv / h030_posthoc_2019_2026.csv (git); the CSV is local only, identified by sha256",
                "stitch_check": check, "mt5_fetch": {"used": False, "not_applicable_reason": "CSV input"}}
    return {"outcome": outcome, "evidence_class": "development", "summary": summary,
            "failure_cause": {"supported": "none", "refuted": "information", "inconclusive": "method"}[outcome],
            "lessons": f"London sweep continuation on 2014-2018: {outcome}",
            "next_questions": {"supported": "freeze; confirm on forward data after the S4 v5 window",
                               "refuted": "the post-hoc continuation pattern does not hold on the independent window net of estimated cost",
                               "inconclusive": "evidence insufficient either way; no rule change from this result"}[outcome],
            "metrics": {**res, "trades_per_day": s.get("trades_per_day", 0.0),
                        "realized_win_rate": s["bp"].get("win_rate") if s["n"] else None,
                        "pf": s["bp"].get("pf") if s["n"] else None, "mean_r": "n/a (bp, no stop)",
                        "pnl": f"{s['bp']['total']:.1f} bp" if s["n"] else "0", "max_dd": f"{s['bp']['max_dd']:.1f} bp" if s["n"] else "0"},
            "report": report, "manifest_data": manifest, "model_note": "no model; one fixed rule"}


def selftest():
    spec = dict(SPEC_DEFAULT)
    day = pd.Timestamp("2016-03-08")
    t = pd.date_range(day + pd.Timedelta(hours=1), day + pd.Timedelta(hours=21), freq="1min")
    tod = (t - day) / pd.Timedelta(minutes=1)
    px = np.full(len(t), 100.0)
    asia = (tod >= 60) & (tod < 480)
    px[asia] = 100.0 + np.sin(np.arange(asia.sum()))
    f = pd.DataFrame({"TIME_DT": t, "OPEN": px, "HIGH": px + 0.05, "LOW": px - 0.05, "CLOSE": px, "SPREAD": 21.0})
    i = int(np.flatnonzero(tod == 600)[0])
    f.loc[i, ["HIGH", "CLOSE"]] = [103.0, 100.5]  # pierce the Asian high, close back inside
    f.loc[tod > 604, ["OPEN", "HIGH", "LOW", "CLOSE"]] = 100.0
    f.loc[tod >= 1200, ["OPEN", "HIGH", "LOW", "CLOSE"]] = 104.0  # 20:00 and later
    b = smc.Bars(f)
    ev = smc.sweep_events(b, spec, np.datetime64("2016-03-08"), np.datetime64("2016-03-09"))
    tr = continuation(b, ev, spec)
    r = tr.iloc[0]
    exp = 104.0 - (100.0 + 0.21 * 1.21) - 0.085
    assert r["side"] == 1 and r["reason"] == "time" and abs(r["usd"] - exp) < 1e-9, (r, exp)
    assert r["t_exit"] == day + pd.Timedelta(hours=20)
    s = {"n": 300, "bp": {"net_mean": 1.0}, "ci_bp": [0.1, 2.0], "halves_bp": {"early": 1, "late": 1},
         "by_side_bp": {"long": {"net_mean": 1.0}, "short": {"net_mean": -0.1}}}
    assert decide(s, 0.5, spec) == "inconclusive"  # only one side positive
    s["by_side_bp"]["short"]["net_mean"] = 0.2
    assert decide(s, 0.5, spec) == "supported"
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
