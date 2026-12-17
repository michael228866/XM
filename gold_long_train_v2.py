"""Research retrain v2 of gemini's dedicated-long model (T-013). Training is started by the USER only (AGENTS.md).

Fixes against gold_long_recent_walk_forward.py (ledger O-027, O-030, O-029/O-032):
 1. features: no whole-row shift(1); row t holds bar t's features, known at its close = the live decision time;
 2. higher timeframes: a bar counts once open + duration <= decision time, exactly sr.ClosedBars / live MT5;
 3. execution: shadow_replay_v1.execute's live rules (ask entry at the next open, intrabar SL first, hold in
    *minutes*, exit minute held except timeout, 15-min loss cooldown, spread limit, RSI gates) instead of
    close-only, row-counted, signal-change-only evaluation;
 4. cost stress: base = bar SPREAD + BASE_ENTRY_COST (tick/bar gap, O-021); stress = base + 10 points, named so.
The label (barrier over the next HORIZON rows from bar t's close) and the search grid are kept, so differences come
from the fixes. Writes only into the run directory; never touches gold_long_recent_candidate_xgb.json.

    python -B gold_long_train_v2.py --config gold_long_train_v2_config.json --run-dir training_runs/<run_id>
"""
import argparse
import json
from itertools import product
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

import gemini
import shadow_replay_v1 as sr
from barrier_classifier_strategy import HORIZON, build_barrier_target
from drl_trading_v2 import BASE_FEATURES, add_indicators

BASE_ENTRY_COST = 0.085  # price; bar SPREAD is the minute's minimum tick spread (O-020/O-021)
STRESS_EXTRA = 0.10  # +10 points over base
RISK = 0.014  # gold_long_recent_walk_forward.make_params risk_per_trade; only to express R as PnL/DD percentages
MIN_PARITY_ROWS = {"hour_end": 20, "day_last": 5, "day_first": 5, "after_gap": 5, "week_last": 5, "week_first": 5,
                   "month_last": 3, "month_first": 3, "any": 20}
DATA_END_SLACK = pd.Timedelta(days=3)  # the last M1 bar may precede `end` by a weekend, not more
TREND_MIN_BARS = 25  # gemini.get_trend returns None below this


def m1_features(m1):
    m1 = add_indicators(m1.copy())
    diff = m1["CLOSE"].diff()
    gain = diff.where(diff > 0, 0).rolling(14).mean()
    loss = (-diff.where(diff < 0, 0)).rolling(14).mean()
    m1["M1_RSI"] = 100 - (100 / (1 + (gain / (loss + 1e-6))))
    m1["VOLA_MA"] = m1["ATR"].rolling(240).mean()
    m1["VOLA_RATIO"] = m1["ATR"] / (m1["VOLA_MA"] + 1e-6)
    return m1


def build_feature_frame_v2(m1, higher):
    """m1, higher[name]: bars with TIME_DT = open time (tz-aware UTC). Row t = what live sees at bar t's close."""
    frame = m1_features(m1.sort_values("TIME_DT").reset_index(drop=True))
    frame["DECISION_DT"] = frame["TIME_DT"] + pd.Timedelta(minutes=1)
    features = list(BASE_FEATURES)
    for name in gemini.MTF_ORDER:
        h = higher[name].sort_values("TIME_DT").reset_index(drop=True)
        close = h["CLOSE"]
        trend = pd.Series(np.where(close > close.rolling(20).mean(), 1.0, -1.0))
        trend[np.arange(len(h)) < TREND_MIN_BARS - 1] = np.nan
        col = f"{name}_TREND"
        avail = pd.DataFrame({"AVAILABLE_DT": h["TIME_DT"] + sr.bar_duration(name), col: trend})
        frame = pd.merge_asof(frame, avail.sort_values("AVAILABLE_DT"), left_on="DECISION_DT",
                              right_on="AVAILABLE_DT", direction="backward").drop(columns="AVAILABLE_DT")
        features.append(col)
    frame["BARRIER_TARGET"] = build_barrier_target(frame)  # entry = bar t's close, known at the decision
    return frame, features


def live_parity(frame, features, m1, higher, rows, tol=1e-6):
    """Precondition: for the given row positions, the frame must equal gemini's live feature path."""
    bars = sr.ClosedBars({"M1": m1, **higher})
    original = gemini.get_mt5_data
    gemini.get_mt5_data = bars
    worst, missing, compared = 0.0, 0, 0
    try:
        for r in rows:
            bars.now = frame["DECISION_DT"].iloc[r]
            pack = gemini.get_current_features()
            if pack is None:
                missing += 1
                continue
            diff = np.abs(pack[0][features].iloc[0].to_numpy(float) - frame[features].iloc[r].to_numpy(float))
            worst = max(worst, float(diff.max()) if np.isfinite(diff).all() else float("inf"))
            compared += 1
    finally:
        gemini.get_mt5_data = original
    # nothing compared is not a pass; a row live cannot score but the frame can is a mismatch too
    return {"rows": len(rows), "compared": compared, "live_missing": missing, "max_abs_diff": worst,
            "pass": compared > 0 and missing == 0 and worst <= tol}


def parity_rows(frame, features, rng, per_group=100):
    """Rows where alignment breaks first: the last and the first actual bar of each server day, week and month (where
    D1/W1/MN1 bars roll over), the hour's last minute, and right after gaps. Boundaries come from the bars themselves,
    not from clock times such as 23:59 that the broker may never print."""
    t = frame["TIME_DT"]
    ok = frame[features].notna().all(axis=1).to_numpy() & (np.arange(len(frame)) >= 400)
    gap = (t.diff() > pd.Timedelta(minutes=1)).to_numpy()
    keys = {"day": t.dt.normalize(), "week": (t - pd.to_timedelta(t.dt.weekday, unit="D")).dt.normalize(),
            "month": t.dt.year * 100 + t.dt.month}
    groups = {"hour_end": (t.dt.minute == 59).to_numpy(), "after_gap": gap}
    for name, key in keys.items():
        groups[f"{name}_last"] = (key != key.shift(-1)).to_numpy() & t.shift(-1).notna().to_numpy()
        groups[f"{name}_first"] = (key != key.shift(1)).to_numpy() & t.shift(1).notna().to_numpy()
    groups["any"] = np.ones(len(frame), bool)
    picked = {}
    for name, mask in groups.items():
        idx = np.flatnonzero(mask & ok)
        picked[name] = rng.choice(idx, min(per_group, len(idx)), replace=False) if len(idx) else np.array([], int)
    return picked


def rules(threshold, tp_atr, sl_atr, max_hold):
    return SimpleNamespace(**{**vars(gemini), "TP_ATR_MULT": tp_atr, "SL_ATR_MULT": sl_atr,
                              "MAX_HOLD_MINUTES": max_hold, "CONF_THRESHOLD": threshold})


def signal_mask(scored, threshold, hours, weekdays):
    """gemini's base entry: score, RSI floor, excluded RSI ranges, session (bar_time of the closed bar)."""
    rsi, t = scored["rsi"], scored["bar_time"]
    ok = (scored["replay_buy_prob"] >= threshold) & (rsi >= gemini.MIN_ENTRY_RSI)
    for low, high in gemini.EXCLUDED_RSI_RANGES:
        ok &= ~((rsi >= low) & (rsi <= high))
    return (ok & t.dt.hour.isin(hours) & t.dt.dayofweek.isin(weekdays)).to_numpy()


def execute(m1, scored, mask, threshold, tp_atr, sl_atr, max_hold, entry_cost, cache):
    previous = sr.gemini
    sr.gemini = rules(threshold, tp_atr, sl_atr, max_hold)
    try:
        exits = cache.setdefault((tp_atr, sl_atr, max_hold, entry_cost), {})
        return sr.execute(m1, scored, mask, entry_cost=entry_cost, exits=exits, exit_occupies_bar=True)
    finally:
        sr.gemini = previous


def summarize(trades, days):
    """trades: resolved trades only (see resolved())."""
    r = trades["r"].to_numpy(float)
    if len(r) == 0:
        return {"trades": 0, "trades_per_day": 0.0, "pnl": 0.0, "win_rate": 0.0, "profit_factor": None,
                "mean_r": None, "max_drawdown_pct": 0.0, "stopped_out": False}
    equity = 10000 * np.cumprod(1 + RISK * r)
    peak = np.maximum.accumulate(np.concatenate([[10000.0], equity]))[1:]
    loss = -r[r < 0].sum()
    wins = r[r > 0]
    be = loss / len(r[r < 0]) / (loss / len(r[r < 0]) + wins.mean()) if len(wins) and loss else None
    return {"trades": int(len(r)), "trades_per_day": round(len(r) / days, 3), "pnl": float(equity[-1] - 10000),
            "win_rate": float((r > 0).mean()), "profit_factor": float(wins.sum() / loss) if loss else None,
            "mean_r": float(r.mean()), "max_drawdown_pct": float((equity / peak - 1).min()), "stopped_out": False,
            "break_even_wr": be, "wr_edge": None if be is None else float((r > 0).mean() - be),
            "tp_exits": int((trades["exit_reason"] == "tp").sum()), "sl_exits": int((trades["exit_reason"] == "sl").sum()),
            "timeout_exits": int((trades["exit_reason"] == "timeout").sum())}


def resolved(trades):
    """Drop trades whose exit needs bars past the slice (r NaN, 'data_end'); the count is reported, never hidden."""
    ok = np.isfinite(trades["r"].to_numpy(float))
    return trades[ok], int((~ok).sum())


def is_qualified(stats, min_trades):
    """The original gate (gold_long_recent_walk_forward.is_qualified), unchanged."""
    pf = stats["profit_factor"]
    return bool(not stats["stopped_out"] and stats["trades"] >= min_trades and stats["pnl"] > 0
                and stats["win_rate"] >= 0.60 and (pf is None or pf >= 1.15) and stats["max_drawdown_pct"] >= -0.20)


def score(stats):
    """The original ranking (gold_long_recent_walk_forward.score), unchanged."""
    if not is_qualified(stats, 15):
        return -1e12 + float(stats["pnl"])
    return (stats["pnl"] + stats["trades"] * 4.0 + stats["win_rate"] * 600.0 + min(stats["profit_factor"] or 3.0, 3.0) * 100.0
            + stats["max_drawdown_pct"] * 400.0)


def feature_columns(frame):
    return list(BASE_FEATURES) + [f"{n}_TREND" for n in gemini.MTF_ORDER]


def days_between(start, end):
    days = (end - start).total_seconds() / 86400
    if days <= 0:
        raise SystemExit(f"empty or reversed period: {start} -> {end}")
    return days


def run_slice(m1, scored, mask, args, cost, days):
    done, unresolved = resolved(execute(m1, scored, mask, *args, cost, {}))
    return {**summarize(done, days), "unresolved_at_data_end": unresolved}


def scored_bars(frame, m1, probs, start, end):
    """Rows in [start, end) with a next M1 bar to enter on, as sr.execute expects (i indexes m1)."""
    pos = pd.Series(np.arange(len(m1)), index=m1["TIME_DT"])
    # live returns no features (so no decision) while any feature is missing
    sel = ((frame["TIME_DT"] >= start) & (frame["TIME_DT"] < end) & frame[feature_columns(frame)].notna().all(axis=1)).to_numpy()
    out = pd.DataFrame({"i": pos.loc[frame["TIME_DT"][sel]].to_numpy(), "bar_time": frame["TIME_DT"][sel].to_numpy(),
                        "replay_buy_prob": probs[sel], "rsi": frame["M1_RSI"][sel].to_numpy(),
                        "atr": frame["ATR"][sel].to_numpy()})
    return out[out["i"] + 1 < len(m1)].reset_index(drop=True)


def search(m1, scored, grid, days):
    """m1 must end where the slice ends, so no exit can read prices from the next period."""
    cache, rows = {}, []
    for threshold, tp_atr, sl_atr, max_hold, (profile, (hours, weekdays)) in product(
            grid["thresholds"], grid["tp_atr"], grid["sl_atr"], grid["max_hold"], grid["sessions"].items()):
        mask = signal_mask(scored, threshold, hours, weekdays)
        done, unresolved = resolved(execute(m1, scored, mask, threshold, tp_atr, sl_atr, max_hold, BASE_ENTRY_COST, cache))
        stats = summarize(done, days)
        rows.append({"threshold": threshold, "tp_atr": tp_atr, "sl_atr": sl_atr, "max_hold": max_hold,
                     "session_profile": profile, **stats, "unresolved_at_slice_end": unresolved,
                     "qualified": is_qualified(stats, 15), "score": score(stats)})
    return pd.DataFrame(rows)


def run_training(run_dir, configuration, m1=None, higher=None):
    """configuration: the parsed config JSON. m1/higher: injected bars (tests); otherwise fetched from MT5."""
    import xgboost  # noqa: F401  (fail early if the training stack is missing)
    from barrier_research_suite import make_direction_probs, predict_positive, train_binary_model

    run_dir = Path(run_dir)
    if not run_dir.is_dir():
        raise SystemExit(f"run directory missing (create it with training_run_history.py create): {run_dir}")
    c = configuration
    start, val_start, test_start, end = (pd.Timestamp(c[k], tz="UTC") for k in ("start", "validation_start", "test_start", "end"))
    if m1 is None:
        m1, higher = fetch_bars(start, end)
    last_bar = m1["TIME_DT"].max()
    if last_bar < end - DATA_END_SLACK:  # otherwise trades/day would be divided by days that have no data
        raise SystemExit(f"M1 ends {last_bar}, more than {DATA_END_SLACK} before end {end}; nothing trained")
    frame, features = build_feature_frame_v2(m1, higher)

    rng = np.random.default_rng(c["seed"])
    picked = parity_rows(frame, features, rng)
    parity = {name: live_parity(frame, features, m1, higher, rows) for name, rows in picked.items()}
    min_rows = c.get("min_parity_rows", MIN_PARITY_ROWS)
    for name, p in parity.items():
        p["enough_rows"] = p["compared"] >= min_rows.get(name, 1)
    if not all(p["pass"] and p["enough_rows"] for p in parity.values()):
        (run_dir / "parity.json").write_text(json.dumps(parity, indent=2), encoding="utf-8")
        raise SystemExit("feature frame does not match gemini's live features; nothing trained")

    usable = frame.iloc[:-HORIZON].dropna(subset=features + ["BARRIER_TARGET", "ATR"])
    usable = usable[usable["TIME_DT"] >= start]
    train_val = usable[usable["TIME_DT"] < val_start].iloc[:-HORIZON]  # purge: labels look HORIZON rows ahead
    train_test = usable[usable["TIME_DT"] < test_start].iloc[:-HORIZON]
    grid = {**c["grid"], "sessions": {k: (tuple(v[0]), tuple(v[1])) for k, v in c["grid"]["sessions"].items()}}

    val_model = train_binary_model(train_val, features, 1, c["n_estimators"])
    m1_val = m1[m1["TIME_DT"] < test_start].reset_index(drop=True)  # validation exits never see test prices
    val_scored = scored_bars(frame, m1_val, predict_positive(val_model, frame, features), val_start, test_start)
    candidates = search(m1_val, val_scored, grid, days_between(val_start, test_start))
    qualified = candidates[candidates["qualified"]]
    best = (qualified if len(qualified) else candidates).sort_values("score", ascending=False).iloc[0]

    test_model = train_binary_model(train_test, features, 1, c["n_estimators"])
    test_model.save_model(run_dir / "model.json")
    test_scored = scored_bars(frame, m1, predict_positive(test_model, frame, features), test_start, end)
    test_days = days_between(test_start, end)
    mask = signal_mask(test_scored, best["threshold"], *grid["sessions"][best["session_profile"]])
    args = (best["threshold"], best["tp_atr"], best["sl_atr"], int(best["max_hold"]))
    test = run_slice(m1, test_scored, mask, args, BASE_ENTRY_COST, test_days)
    stress = run_slice(m1, test_scored, mask, args, BASE_ENTRY_COST + STRESS_EXTRA, test_days)

    incumbent = None
    if c.get("incumbent_model"):  # read-only: what live does now, on the same corrected executor and period
        import xgboost as xgb

        live_model = xgb.XGBClassifier()
        live_model.load_model(Path(__file__).resolve().parent / c["incumbent_model"])
        inc_scored = scored_bars(frame, m1, predict_positive(live_model, frame, features), test_start, end)
        inc_mask = signal_mask(inc_scored, gemini.CONF_THRESHOLD, gemini.ALLOWED_ENTRY_HOURS, gemini.ALLOWED_ENTRY_WEEKDAYS)
        inc_args = (gemini.CONF_THRESHOLD, gemini.TP_ATR_MULT, gemini.SL_ATR_MULT, gemini.MAX_HOLD_MINUTES)
        incumbent = {"model": c["incumbent_model"], "rules": dict(zip(("threshold", "tp_atr", "sl_atr", "max_hold"), inc_args)),
                     "test": run_slice(m1, inc_scored, inc_mask, inc_args, BASE_ENTRY_COST, test_days),
                     "test_stress_plus10": run_slice(m1, inc_scored, inc_mask, inc_args, BASE_ENTRY_COST + STRESS_EXTRA,
                                                     test_days)}

    candidates.to_csv(run_dir / "candidates.csv", index=False)
    metrics = {"fixes": ["no_row_shift", "htf_close_time", "live_executor_minutes", "stress_plus_10_over_base"],
               "rows": {"train_validation": len(train_val), "train_test": len(train_test)},
               "parity": parity, "selected": best.to_dict(), "qualified_count": int(len(qualified)),
               "validation": best[["trades", "trades_per_day", "win_rate", "profit_factor", "mean_r", "pnl",
                                   "max_drawdown_pct"]].to_dict(),
               "test": test, "test_stress_plus10": stress, "incumbent": incumbent,
               "m1_last_bar": str(last_bar),
               "selection_rule": "legacy weighted score (gold_long_recent_walk_forward.score) kept to isolate the fixes; "
                                 "PnL/DD here are fixed-risk compounding on R, not the original dollar engine, so the "
                                 "legacy gate is legacy-style, not numerically comparable",
               "label_note": "label unchanged: bar-t close, 240 rows, TP1.8/SL1.2 whole-window barrier (not first touch); "
                             "a proxy target, not the probability of the executed trade winning",
               "evidence_level": "development (2026-06-01+ test period was already inspected; not untouched)"}
    # pre-declared in RETRAIN_PROPOSAL_GOLD_LONG_V2.md before any run
    metrics["proposal_gate_pass"] = bool(
        test["trades"] >= 20 and test["win_rate"] >= 0.58 and (test["profit_factor"] or 0) > 1.0 and (test["mean_r"] or 0) > 0
        and (stress["profit_factor"] or 0) > 1.0 and (incumbent is None or (test["mean_r"] or 0) > (incumbent["test"]["mean_r"] or 0)))
    metrics["original_gate_pass"] = bool(len(qualified) and is_qualified(test, 20) and stress["pnl"] > 0
                                         and (stress["profit_factor"] is None or stress["profit_factor"] >= 1.05))
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    (run_dir / "report.md").write_text(report_md(metrics), encoding="utf-8")
    return metrics


def report_md(m):
    def row(name, s):
        pf = "—" if s.get("profit_factor") is None else f"{s['profit_factor']:.3f}"
        mean = "—" if s.get("mean_r") is None else f"{s['mean_r']:+.4f}"
        return f"| {name} | {s['trades']} | {s.get('trades_per_day', 0)} | {s['win_rate']:.1%} | {pf} | {mean} | {s['max_drawdown_pct']:.1%} |"

    sel = m["selected"]
    return "\n".join([
        "# gold_long_train_v2（研究用重訓，research_only）", "",
        f"證據等級：{m['evidence_level']}", "",
        f"修正項目：{', '.join(m['fixes'])}", "",
        "特徵與實盤路徑比對：" + "、".join(f"{k} {'通過' if v['pass'] else '失敗'}（{v['rows']} 列）" for k, v in m["parity"].items()), "",
        f"選中：門檻 {sel['threshold']}、TP {sel['tp_atr']}、SL {sel['sl_atr']}、持有 {sel['max_hold']} 分鐘、時段 {sel['session_profile']}"
        f"（{m['qualified_count']} 組符合仿原版資格）", "",
        f"選擇規則：{m['selection_rule']}", "", f"標籤：{m['label_note']}", "",
        "結果未定（資料在出場前結束）而排除的交易：validation "
        f"{sel['unresolved_at_slice_end']}、test {m['test']['unresolved_at_data_end']}、test +10 點 "
        f"{m['test_stress_plus10']['unresolved_at_data_end']}"
        + (f"、現行模型 {m['incumbent']['test']['unresolved_at_data_end']}／"
           f"{m['incumbent']['test_stress_plus10']['unresolved_at_data_end']}" if m.get("incumbent") else ""), "",
        "| 區段 | 筆數 | 筆／日 | 勝率 | PF | 平均 R | 最大回撤 |", "|---|---:|---:|---:|---:|---:|---:|",
        row("validation", {**m["validation"], "max_drawdown_pct": m["validation"]["max_drawdown_pct"]}),
        row("test（基準成本）", m["test"]), row("test（基準 +10 點）", m["test_stress_plus10"]), "",
        *([row("現行模型＋現行規則（test，基準成本）", m["incumbent"]["test"]),
           row("現行模型＋現行規則（test，+10 點）", m["incumbent"]["test_stress_plus10"])] if m.get("incumbent") else []), "",
        f"仿原版閘門（統計方式不同，數值不能和原報告直接比較；validation 符合、test ≥ 20 筆且符合、壓力 PnL > 0 且 PF ≥ 1.05）：{'通過' if m['original_gate_pass'] else '未通過'}",
        f"提案閘門（RETRAIN_PROPOSAL_GOLD_LONG_V2.md）：{'通過' if m['proposal_gate_pass'] else '未通過'}",
        "", "通過原版閘門也只是開發證據；正式替換需要凍結後的新前推資料與使用者授權。", ""])


def fetch_bars(start, end):
    import MetaTrader5 as mt5
    import os

    if not mt5.initialize(path=os.environ.get("XM_TERMINAL_PATH", r"D:\XM2\terminal64.exe")):
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        # load_frames fetches warmup history before start and HORIZON-days margin after end
        frames = sr.load_frames(start - pd.Timedelta(days=7), end, exit_margin_days=4)
    finally:
        mt5.shutdown()
    return frames.pop("M1"), frames


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(run_training(args.run_dir, json.loads(args.config.read_text(encoding="utf-8"))), indent=2,
                     default=str))


if __name__ == "__main__":
    main()
