"""O-050 item 10 (O-037 / M23): S4-chain simulations put broker server time into exit_time_actual_utc (offset 0 for
the 2018-2020 secondary cohort) and then used +8 h as the Taiwan day of the daily-loss guard. Diagnose, on the
fixed old trade paths of the archived development ledgers, on which days the realized running loss reaches the 5%
guard under the buggy and the corrected day assignment. This is not a re-simulation: the lock moment, trades the
lock blocked (absent from the ledger) and path effects on later balance/RG are not covered. Reads only archived training_runs ledgers (development data; no protected path).
    .venv\\Scripts\\python.exe -B research_evidence/gemini_server_clock_impact/recompute/recompute_s4_day_boundary_v1.py
"""
import glob
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
LIMIT = 0.05


def taipei_day(utc):
    return (utc + pd.Timedelta(hours=8)).dt.date


def guard_days(t, day):
    """Days on which the running realized pnl of that day reaches -5% of the balance after that trade
    (the simulator checks the updated state["balance"])."""
    hit = set()
    for d, g in t.assign(day=day).groupby("day", sort=False):
        run = g["account_pnl"].cumsum()
        if (run <= -LIMIT * g["balance_after"]).any():
            hit.add(str(d))
    return hit


def analyse(t, name):
    t = t.sort_values("exit_time_api").reset_index(drop=True)
    api = pd.to_datetime(t["exit_time_api"])
    buggy = taipei_day(pd.to_datetime(t["exit_time_actual_utc"]))
    true_utc = api.dt.tz_localize("Europe/Athens", ambiguous=True, nonexistent="shift_forward").dt.tz_convert("UTC").dt.tz_localize(None)
    fixed = taipei_day(true_utc)
    gb, gf = guard_days(t, buggy), guard_days(t, fixed)
    diff = gb ^ gf
    on_diff = buggy.astype(str).isin(diff) | fixed.astype(str).isin(diff)
    reasons = t.get("risk_guard_reasons", pd.Series(dtype=str)).fillna("").astype(str)
    return {"ledger": name, "trades": int(len(t)), "day_changed": int((buggy != fixed).sum()),
            "guard_days_buggy": len(gb), "guard_days_fixed": len(gf), "guard_days_differ": sorted(diff),
            "trades_on_differing_days": int(on_diff.sum()),
            "share_trades_on_differing_days": round(float(on_diff.mean()), 4) if len(t) else 0.0,
            "rows_with_daily_reason": int(reasons.str.contains("daily", case=False).sum())}


def main():
    out = []
    led = ROOT / "training_runs/20260903T044116Z_gemini_execution_semantics_v1/trade_ledger.csv"
    t = pd.read_csv(led)
    for (cohort, sim), g in t.groupby(["cohort", "simulator"]):
        out.append(analyse(g, f"execution_semantics/{cohort}/{sim}"))
    for p in sorted(glob.glob(str(ROOT / "training_runs/*gold_s4_secondary_improvement*/ledgers/*.json"))):
        rows = json.loads(Path(p).read_text(encoding="utf-8"))
        if isinstance(rows, list) and rows and "exit_time_api" in rows[0]:
            out.append(analyse(pd.DataFrame(rows), str(Path(p).relative_to(ROOT / "training_runs"))))
    df = pd.DataFrame(out)
    path = Path(__file__).with_name("s4_day_boundary_recompute.csv")
    df.to_csv(path, index=False)
    summary = {"ledgers": int(len(df)), "trades": int(df["trades"].sum()), "trades_day_changed": int(df["day_changed"].sum()),
               "ledgers_with_any_guard_day_buggy": int((df["guard_days_buggy"] > 0).sum()),
               "ledgers_with_any_guard_day_fixed": int((df["guard_days_fixed"] > 0).sum()),
               "ledgers_where_guard_days_differ": int((df["guard_days_differ"].str.len() > 0).sum()),
               "rows_with_daily_reason": int(df["rows_with_daily_reason"].sum()),
               "max_share_trades_on_differing_days": float(df["share_trades_on_differing_days"].max()),
               "median_share_trades_on_differing_days": float(df["share_trades_on_differing_days"].median())}
    Path(__file__).with_name("s4_day_boundary_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print(df.sort_values("share_trades_on_differing_days").tail(5)[["ledger", "trades", "trades_on_differing_days", "share_trades_on_differing_days"]].to_string())


if __name__ == "__main__":
    main()
