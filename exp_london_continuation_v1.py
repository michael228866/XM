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
                "min_trades": 200, "effective_start": "2014-06-13"}  # first M1 day; before it the CSV is H1


def ohlc_ok(b, w):
    o, h, l, c = b.O[w], b.H[w], b.L[w], b.C[w]
    return bool(np.isfinite([o, h, l, c]).all() and (l > 0).all() and (h >= np.maximum(o, c)).all()
                and (l <= np.minimum(o, c)).all())


def sweep_events_strict(b, spec, lo_day, hi_day):
    """H-027's events with the definition made exact (Codex E-050 review): the sweep block must close strictly
    inside the Asian range; a block touching both sides is skipped; every London 5-minute block up to the event must
    hold exactly the 5 expected minute timestamps, else the day is skipped (incomplete_london_block) because the
    block cannot be judged; a non-finite, non-positive or inconsistent OHLC bar skips the day only if it is in the
    Asian window or in a London block examined up to and including the event block (never a later bar)."""
    days, st, en = smc.day_index(b)
    out = []
    a0, a1, l0, l1 = (smc.hm(x) for x in (*spec["asia"], *spec["london"]))
    step = np.timedelta64(spec["sweep_bar_min"], "m")
    n_slots = int((l1 - l0) // step)
    for s0, e0 in zip(st, en):
        d = days[s0]
        if d < lo_day or d >= hi_day or pd.Timestamp(d).dayofweek > 4:
            continue
        d_ns = d.astype("datetime64[ns]")
        tod = b.T[s0:e0] - d_ns
        row = {"day": pd.Timestamp(d)}
        asia = np.flatnonzero((tod >= a0) & (tod < a1)) + s0
        if len(asia) < spec["min_asia_bars"]:
            out.append({**row, "skip": "asia_bars"}); continue
        lon = np.flatnonzero((tod >= l0) & (tod < l1)) + s0
        if not len(lon):
            out.append({**row, "skip": "no_london_bars"}); continue
        if not ohlc_ok(b, asia):
            out.append({**row, "skip": "ohlc_inconsistent"}); continue
        ah, al = b.H[asia].max(), b.L[asia].min()
        found = None
        for g in range(n_slots):
            t0 = d_ns + l0 + g * step
            idx = lon[(b.T[lon] >= t0) & (b.T[lon] < t0 + step)]
            expected = t0 + np.arange(spec["sweep_bar_min"]) * np.timedelta64(1, "m")
            if len(idx) != len(expected) or not np.array_equal(b.T[idx], expected):
                found = {**row, "skip": "incomplete_london_block"}; break
            if not ohlc_ok(b, idx):
                found = {**row, "skip": "ohlc_inconsistent"}; break
            hi, lo, cl = b.H[idx].max(), b.L[idx].min(), b.C[idx[-1]]
            if hi > ah and lo < al:
                found = {**row, "skip": "both_sides_one_bar"}; break
            inside = al < cl < ah
            if (hi > ah or lo < al) and inside:
                bear = hi > ah
                upto = lon[lon <= idx[-1]]
                found = {**row, "side": -1 if bear else 1, "i_sweep_end": int(idx[-1]),
                         "extreme": float(b.H[upto].max() if bear else b.L[upto].min()),
                         "target": float(al if bear else ah), "asia_high": float(ah), "asia_low": float(al)}
                break
        out.append(found or {**row, "skip": "no_sweep"})
    return out


def day_counts(events):
    f = pd.DataFrame(events)
    col = f["skip"] if "skip" in f else pd.Series(index=f.index, dtype=object)
    return {str(k): int(v) for k, v in col.fillna("event").value_counts().items()}


def asia_gaps(b, events, spec):
    """Per weekday that passed the Asian bar minimum: missing minutes and the longest gap inside [01:00, 08:00)."""
    a0, a1 = smc.hm(spec["asia"][0]), smc.hm(spec["asia"][1])
    span = int((a1 - a0) // np.timedelta64(1, "m"))
    miss, longest = [], []
    for e in events:
        if e.get("skip") == "asia_bars":
            continue
        d = np.datetime64(e["day"], "ns")
        i0, i1 = smc.first_at_or_after(b, d + a0), smc.first_at_or_after(b, d + a1)
        tt = b.T[i0:i1]
        miss.append(span - len(tt))
        if not len(tt):
            longest.append(span); continue
        one = np.timedelta64(1, "m")
        gaps = np.r_[(tt[0] - (d + a0)) // one, np.diff(tt) // one - 1, (d + a1 - tt[-1]) // one - 1]
        longest.append(int(gaps.max()))
    m, g = np.array(miss), np.array(longest)
    return {"days": int(len(m)), "missing_minutes_median": float(np.median(m)) if len(m) else None,
            "missing_minutes_p95": float(np.percentile(m, 95)) if len(m) else None,
            "days_missing_over_30": int((m > 30).sum()), "days_longest_gap_over_15": int((g > 15).sum())}


def data_checks(b, events, t, spec, lo_day, hi_day):
    """Report only (no returns): timestamps, gaps, flat and spike bars, hour-01 ranges, exit delays."""
    T = b.T
    m = (T >= np.datetime64(lo_day, "ns")) & (T < np.datetime64(hi_day, "ns"))
    TT = T[m]
    gap = np.diff(TT).astype("timedelta64[m]").astype(int)
    hour = pd.DatetimeIndex(TT).hour
    rng = (b.H - b.L)[m]
    same_day = TT[1:].astype("datetime64[D]") == TT[:-1].astype("datetime64[D]")
    med = np.median(rng[rng > 0]) if (rng > 0).any() else np.nan
    tr = t[t["status"] == "trade"] if len(t) else t
    delay = ((tr["t_exit"] - (tr["t_entry"].dt.normalize() + pd.Timedelta(hours=20))).dt.total_seconds() / 60) if len(tr) else pd.Series(dtype=float)
    return {"bars": int(m.sum()), "sorted_unique": bool((np.diff(TT) > np.timedelta64(0, "ns")).all()),
            "intraday_gaps_over_1min": int(((gap > 1) & same_day).sum()),
            "intraday_gaps_over_15min": int(((gap > 15) & same_day).sum()),
            "zero_range_bar_share": float((rng == 0).mean()), "spike_bars_over_20x_median_range": int((rng > 20 * med).sum()),
            "median_range_hour01_vs_others": [float(np.median(rng[hour == 1])) if (hour == 1).any() else None,
                                              float(np.median(rng[hour != 1]))],
            "event_day_counts": day_counts(events),
            "asia_window": asia_gaps(b, events, spec),
            "exit_delay_min_after_20": {"max": float(delay.max()) if len(delay) else None,
                                        "over_60": int((delay > 60).sum()), "next_day_exits": int((tr["nights"] > 0).sum()) if len(tr) else 0},
            "exits_after_test_end": int((tr["t_exit"] >= pd.Timestamp(spec["test_end"])).sum()) if len(tr) else 0,
            "unknown": "historical quote source, bid semantics and server time zone for 2014-2018 are not independently verified"}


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


def stats(t, n_days, spec, split, start=None, end=None):
    t = t[t["status"] == "trade"] if len(t) else t
    nd = {"early": len(pd.bdate_range(start, pd.Timestamp(split) - pd.Timedelta(days=1))) if start else None,
          "late": len(pd.bdate_range(split, pd.Timestamp(end) - pd.Timedelta(days=1))) if end else None}
    empty = lambda k: {"n": 0, "weekdays": nd[k], "trades_per_day": 0.0, "net_mean": None, "win_rate": None,
                       "pf": None, "total": 0.0, "max_dd": None}
    if not len(t):
        return {"n": 0, "trades_per_day": 0.0, "net_bp_per_day": 0.0,
                "halves_full": {"early": empty("early"), "late": empty("late")}}
    bp = t["bp"].to_numpy()
    w = week_ids(t["t_entry"])
    early = (t["t_entry"] < pd.Timestamp(split)).to_numpy()
    part = lambda x, k: ({**describe(bp[x]), "n": int(x.sum()), "weekdays": nd[k],
                          "trades_per_day": int(x.sum()) / nd[k] if nd[k] else None} if x.any() else empty(k))
    return {"n": int(len(t)), "trades_per_day": len(t) / n_days, "net_bp_per_day": float(bp.sum() / n_days),
            "halves_full": {"early": part(early, "early"), "late": part(~early, "late")},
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
    nominal_days = len(pd.bdate_range(spec["test_start"], pd.Timestamp(spec["test_end"]) - pd.Timedelta(days=1)))
    n_days = len(pd.bdate_range(spec["effective_start"], pd.Timestamp(spec["test_end"]) - pd.Timedelta(days=1)))
    ev = sweep_events_strict(b, spec, lo, hi)
    t = continuation(b, ev, spec)
    s = stats(t, n_days, spec, spec["test_split"], spec["effective_start"], spec["test_end"])
    s["per_day_denominator"] = f"effective weekdays {n_days} from {spec['effective_start']} (nominal {nominal_days})"
    s["net_bp_per_nominal_day"] = float(t.loc[t["status"] == "trade", "bp"].sum() / nominal_days) if len(t) else 0.0
    if s["n"]:  # report only: unadjusted 95% is the registered exploratory CI; Sidak over the family's trials for reference
        lvl = (1 - 0.05) ** (1 / max(int(trials), 1))
        tt = t[t["status"] == "trade"]
        s["ci_bp_sidak_family_report_only"] = {"trials": int(trials), "level": lvl, "ci": smc.boot(
            lambda i: tt["bp"].to_numpy()[i].mean(), week_ids(tt["t_entry"]), spec["bootstrap_draws"], spec["seed"], lvl)}
    s["data_checks"] = data_checks(b, ev, t, spec, np.datetime64(spec["effective_start"], "D"), hi)
    stress = {f"x{m}": stats(continuation(b, ev, spec, m), n_days, spec, spec["test_split"]) for m in spec["stress"]}
    s["stress"] = {k: {"mean_bp": v["bp"]["net_mean"] if v["n"] else None, "net_bp_per_day": v.get("net_bp_per_day")}
                   for k, v in stress.items()}
    s["outcome"] = decide(s, s["stress"]["x1.5"]["mean_bp"] or -1.0, spec)
    s["day_counts"] = day_counts(ev)
    t.to_csv(run_dir / "h030_test_days.csv", index=False)
    # descriptive only (the period that generated the idea), real SPREAD
    bars, check = smc.load_bars(spec)
    b2 = smc.Bars(bars)
    n2 = len(pd.bdate_range(spec["start"], pd.Timestamp(spec["end"]) - pd.Timedelta(days=1)))
    t2 = continuation(b2, sweep_events_strict(b2, spec, np.datetime64(spec["start"], "D"), np.datetime64(spec["end"], "D")), spec)
    t2.to_csv(run_dir / "h030_posthoc_2019_2026.csv", index=False)
    res = {"test_window": [spec["test_start"], spec["test_end"]], "weekdays": n_days,
           "no_trade": {"n": 0, "net_bp_per_day": 0.0}, "test": s,
           "posthoc_2019_2026_descriptive_not_evidence": stats(t2, n2, spec, spec["split"], spec["start"], spec["end"]),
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
            "failure_cause": {"supported": "none", "refuted": "method", "inconclusive": "method"}[outcome],
            "lessons": f"London sweep continuation on 2014-2018: {outcome}; a negative net result cannot separate information, estimated cost and data quality",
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
    # strict events: a block closing below the Asian low after piercing the high is not a sweep; incomplete block skips
    g = f.copy()
    g.loc[i, ["HIGH", "LOW", "CLOSE"]] = [103.0, 97.0, 98.0]
    assert sweep_events_strict(smc.Bars(g), spec, np.datetime64("2016-03-08"), np.datetime64("2016-03-09"))[0]["skip"] == "both_sides_one_bar"
    g = f.copy()
    g.loc[i + 4, ["HIGH", "CLOSE"]] = [101.6, 101.5]  # the block closes above the Asian high: a breakout, not a sweep
    g.loc[(tod > 604) & (tod < 700), ["OPEN", "HIGH", "LOW", "CLOSE"]] = 101.5  # and stays there (no later sweep)
    ev_g = sweep_events_strict(smc.Bars(g), spec, np.datetime64("2016-03-08"), np.datetime64("2016-03-09"))
    assert ev_g[0].get("skip") == "no_sweep", ev_g
    g = f.drop(index=i + 2).reset_index(drop=True)  # 10:02 missing -> block incomplete
    ev_g = sweep_events_strict(smc.Bars(g), spec, np.datetime64("2016-03-08"), np.datetime64("2016-03-09"))
    assert ev_g[0]["skip"] == "incomplete_london_block", ev_g
    g = f.drop(index=i + 2).reset_index(drop=True)  # 10:02 missing and 10:01 duplicated: still 5 rows, not 5 minutes
    g = pd.concat([g, g.iloc[[i + 1]]]).sort_values("TIME_DT", kind="stable").reset_index(drop=True)
    assert sweep_events_strict(smc.Bars(g), spec, np.datetime64("2016-03-08"), np.datetime64("2016-03-09"))[0]["skip"] == "incomplete_london_block"
    g = f.copy()
    j = int(np.flatnonzero(tod == 690)[0])  # 11:30, after the 10:00 event: must not cancel it
    g.loc[j, "HIGH"] = g.loc[j, "LOW"] - 1.0
    assert sweep_events_strict(smc.Bars(g), spec, np.datetime64("2016-03-08"), np.datetime64("2016-03-09"))[0].get("side") == -1
    g = f.copy()
    g.loc[i - 3, "HIGH"] = g.loc[i - 3, "LOW"] - 1.0  # 09:57, before the event: skips the day
    assert sweep_events_strict(smc.Bars(g), spec, np.datetime64("2016-03-08"), np.datetime64("2016-03-09"))[0]["skip"] == "ohlc_inconsistent"
    ev_s = sweep_events_strict(b, spec, np.datetime64("2016-03-08"), np.datetime64("2016-03-09"))
    assert day_counts(ev_s) == {"event": 1} and asia_gaps(b, ev_s, spec)["days"] == 1
    for lo_m, hi_m in ((60, 76), (200, 216), (464, 480)):  # 16 missing minutes at the start, middle, end of Asia
        g = f[~((tod >= lo_m) & (tod < hi_m))].reset_index(drop=True)
        ag = asia_gaps(smc.Bars(g), [{"day": day}], spec)
        assert ag["missing_minutes_median"] == 16 and ag["days_longest_gap_over_15"] == 1, (lo_m, ag)
    z = stats(pd.DataFrame(), 10, spec, "2016-03-09", "2016-03-01", "2016-03-15")
    assert z["halves_full"]["early"]["weekdays"] == 6 and z["halves_full"]["late"]["trades_per_day"] == 0.0
    assert ev_s[0]["side"] == -1 and ev_s[0]["i_sweep_end"] == ev[0]["i_sweep_end"]
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
