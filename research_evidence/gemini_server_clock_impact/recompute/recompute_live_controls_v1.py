"""O-050 items 6-9: how gemini's live loss cooldown, post-loss cap, rolling guard (RG), daily loss lock and timeout
behaved under the server-clock bug, against the intended rules on true UTC. Read-only: MT5 deal history + the signal log.

Live model of the bug (gemini.py before the P0 fix):
  * trade history sync asks MT5 up to real UTC, but deal times are the server clock, so a deal becomes visible only once
    its server time <= real UTC now, i.e. 2-3 h after it happened; exit_time is then the server value read as UTC;
  * daily pnl window = history_deals_get(Taipei midnight naive, Taipei now naive): MT5 turns naive datetimes into epoch
    with the host zone (UTC+8), so the window is server-clock [Taipei 00:00 as UTC epoch, real UTC now].
The model's minutes_since_loss / rolling PF / daily pnl are checked against the values gemini logged.
    .venv\\Scripts\\python.exe -B research_evidence/gemini_server_clock_impact/recompute/recompute_live_controls_v1.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
MAGIC, TZ = 20260514, "Europe/Athens"
COOLDOWN, CAP, WINDOW, MIN_TRADES, MIN_PF, RG_MULT, DAILY = 15, 120, 30, 18, 1.15, 0.5, 0.05
VALID = {"order_opened", "lot_below_minimum", "order_failed", "daily_loss_guard", "loss_cooldown", "spread_too_wide"}


def to_utc(server_naive):
    return (pd.to_datetime(server_naive).dt.tz_localize(TZ, ambiguous=True, nonexistent="shift_forward")
            .dt.tz_convert("UTC").dt.tz_localize(None))


def load_trades():
    import MetaTrader5 as mt5
    if not mt5.initialize():
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        raw = mt5.history_deals_get(datetime(2026, 5, 1, tzinfo=timezone.utc), datetime(2027, 1, 1, tzinfo=timezone.utc)) or []
    finally:
        mt5.shutdown()
    d = pd.DataFrame([{"position_id": x.position_id, "entry": x.entry, "magic": x.magic, "time": x.time,
                       "net": x.profit + x.swap + x.commission + getattr(x, "fee", 0.0)} for x in raw if x.symbol == "GOLD#"])
    gem = set(d.loc[d["magic"] == MAGIC, "position_id"])
    d = d[d["position_id"].isin(gem)].copy()  # gemini positions incl. manual (magic 0) closes
    d["server"] = pd.to_datetime(d["time"], unit="s")
    d["utc"] = to_utc(d["server"])
    entries = d[d["entry"] == 0].groupby("position_id")["utc"].min()
    exits = d[d["entry"] == 1].groupby("position_id").agg(exit_server=("server", "max"), exit_utc=("utc", "max"),
                                                           net=("net", "sum"))
    daily_deals = d[d["magic"] == MAGIC][["server", "utc", "net"]]  # live daily pnl counted magic==MAGIC deals only
    t = exits.join(entries.rename("entry_utc"), how="inner").sort_values("exit_utc")
    t["hold_min"] = (t["exit_utc"] - t["entry_utc"]).dt.total_seconds() / 60
    return t.reset_index(), daily_deals


def decision_utc(s):
    """Decision time = the logged event_time (gemini's real clock). Rows with a +00:00 suffix are UTC; older rows without
    a suffix were written in Taipei local time (UTC+8): they lag bar_time by 481-482 min instead of 1-2 min."""
    ev = pd.to_datetime(s["event_time"].str[:19])
    naive = ~s["event_time"].str[19:].fillna("").str.startswith("+00:00")
    ev = ev.where(~naive, ev - pd.Timedelta(hours=8))
    lag = (ev - to_utc(pd.to_datetime(s["bar_time"].str[:19]))).dt.total_seconds() / 60
    assert lag.between(0.5, 2.5).all(), lag.value_counts()
    return ev


def guard(closed, now_minutes_since):
    """closed: trades visible, ordered by exit; returns (cooldown_block, cap_active, rg_mult, pf, minutes_since_loss)."""
    if not len(closed):
        return False, False, 1.0, None, None
    last = closed.iloc[-1]
    msl = now_minutes_since(last) if last["net"] < 0 else None
    recent = closed["net"].iloc[-WINDOW:]
    pf = None
    mult = 1.0
    if len(recent) >= MIN_TRADES:
        loss = -recent[recent < 0].sum()
        pf = float(recent[recent > 0].sum() / loss) if loss > 0 else float("inf")
        mult = RG_MULT if pf < MIN_PF else 1.0
    return (msl is not None and msl < COOLDOWN), (msl is not None and msl < CAP), mult, pf, msl


def main():
    trades, daily_deals = load_trades()
    s = pd.read_csv(ROOT / "gemini_signal_log.csv", dtype=str, on_bad_lines="skip")
    s = s[s["status"].isin(VALID)].copy()
    s["decision_utc"] = decision_utc(s)
    rows = []
    for _, r in s.iterrows():
        d = r["decision_utc"]
        # intended rule: everything that exited before the decision, true UTC
        true_c = trades[trades["exit_utc"] < d]
        tb, tcap, tmult, tpf, tmsl = guard(true_c, lambda x: (d - x["exit_utc"]).total_seconds() / 60)
        # live under the bug: visible once exit_server <= real UTC; exit_time = server value read as UTC
        live_c = trades[trades["exit_server"] <= d].sort_values("exit_server")
        lb, lcap, lmult, lpf, lmsl = guard(live_c, lambda x: max(0.0, (d - x["exit_server"]).total_seconds() / 60))
        srv_now = d.tz_localize("UTC").tz_convert(TZ).tz_localize(None)
        true_day = daily_deals[(daily_deals["server"] >= srv_now.normalize()) & (daily_deals["server"] <= srv_now)]["net"].sum()
        taipei_midnight_utc = (d + pd.Timedelta(hours=8)).normalize() - pd.Timedelta(hours=8)
        live_day = daily_deals[(daily_deals["server"] >= taipei_midnight_utc) & (daily_deals["server"] <= d)]["net"].sum()
        bal = pd.to_numeric(r["balance"], errors="coerce")
        flo = pd.to_numeric(r["floating_pnl"], errors="coerce")
        flo = 0.0 if pd.isna(flo) else float(flo)  # early rows did not log floating pnl
        pos = pd.to_numeric(r.get("position_ticket"), errors="coerce")
        net = trades.loc[trades["position_id"] == pos, "net"]
        rows.append({"decision_utc": d, "status": r["status"], "position": pos,
                     "trade_net": float(net.iloc[0]) if len(net) else None,
                     "logged_msl": r["minutes_since_loss"], "model_live_msl": lmsl, "true_msl": tmsl,
                     "logged_pf": r["rolling_profit_factor"], "model_live_pf": lpf, "true_pf": tpf,
                     "logged_mult": r["runtime_risk_mult"], "model_live_mult": lmult, "true_mult": tmult,
                     "true_cooldown_block": tb, "model_live_cooldown_block": lb, "true_cap": tcap,
                     "logged_daily_realized": r["daily_realized_pnl"], "model_live_daily": round(live_day, 2),
                     "true_daily": round(true_day, 2), "balance": bal, "floating": flo,
                     "true_daily_lock": bool(true_day + flo <= -bal * DAILY) if bal == bal else None,
                     "model_live_daily_lock": bool(live_day + flo <= -bal * DAILY) if bal == bal else None})
    x = pd.DataFrame(rows)
    num = lambda c: pd.to_numeric(x[c], errors="coerce")
    # the runtime guard (cooldown / RG) is logged from its introduction on; earlier entries had no such rule
    era_start = x.loc[pd.to_numeric(x["logged_mult"], errors="coerce").notna(), "decision_utc"].min()
    x["guard_era"] = x["decision_utc"] >= era_start
    opened = (x["status"] == "order_opened") & x["guard_era"]
    lock_open = (x["status"] == "order_opened") & x["true_daily_lock"].eq(True)
    res = {
        "valid_decisions": int(len(x)), "by_status": x["status"].value_counts().to_dict(),
        "trades": int(len(trades)), "guard_era_start_utc": str(era_start), "max_hold_min": round(float(trades["hold_min"].max()), 1),
        "holds_over_90_min": int((trades["hold_min"] > 90).sum()),
        "model_check": {
            "pf_rows_compared": int(num("logged_pf").notna().sum()),
            "pf_abs_err_le_0.01": int(((num("logged_pf") - num("model_live_pf")).abs() <= 0.01).sum()),
            "mult_match": int((num("logged_mult") == num("model_live_mult")).sum()), "mult_rows": int(num("logged_mult").notna().sum()),
            "daily_rows": int(num("logged_daily_realized").notna().sum()),
            "daily_abs_err_le_0.05": int(((num("logged_daily_realized") - x["model_live_daily"]).abs() <= 0.05).sum()),
            "cooldown_rows_logged": int((x["status"] == "loss_cooldown").sum()),
            "cooldown_rows_model_live_block": int((x["status"].eq("loss_cooldown") & x["model_live_cooldown_block"]).sum())},
        "cooldown": {
            "entries_true_rule_would_block": int((opened & x["true_cooldown_block"]).sum()),
            "their_net_pnl": round(float(x.loc[opened & x["true_cooldown_block"], "trade_net"].sum()), 2),
            "their_wins": int((x.loc[opened & x["true_cooldown_block"], "trade_net"] > 0).sum()),
            "live_blocks": int(x["status"].eq("loss_cooldown").sum()),
            "live_blocks_true_rule_would_allow": int((x["status"].eq("loss_cooldown") & ~x["true_cooldown_block"]).sum()),
            "live_blocks_last_close_loss": int(x.loc[x["status"].eq("loss_cooldown"), "true_msl"].notna().sum()),
            "live_blocks_true_minutes_since_loss": x.loc[x["status"].eq("loss_cooldown"), "true_msl"].round(1).astype(object).where(lambda v: v.notna(), None).tolist()},
        "post_loss_cap": "never binding: logged runtime multipliers are only 0.5/1.0, meta overlay off, cap = 1.0",
        "rolling_guard": {
            "entries": int(opened.sum()),
            "entries_true_mult_differs": int((opened & (num("logged_mult") != x["true_mult"])).sum()),
            "their_net_pnl": round(float(x.loc[opened & (num("logged_mult") != x["true_mult"]), "trade_net"].sum()), 2),
            "true_0.5_logged_1.0": int((opened & (x["true_mult"] == 0.5) & (num("logged_mult") == 1.0)).sum()),
            "true_1.0_logged_0.5": int((opened & (x["true_mult"] == 1.0) & (num("logged_mult") == 0.5)).sum())},
        "daily_lock": {
            "logged_locks": int((x["status"] == "daily_loss_guard").sum()),
            "logged_locks_true_rule_also_locks": int((x["status"].eq("daily_loss_guard") & x["true_daily_lock"].eq(True)).sum()),
            "entries_true_rule_would_lock": int(lock_open.sum()),
            "their_net_pnl": round(float(x.loc[lock_open, "trade_net"].sum()), 2),
            "logged_lock_days_true_rule_no_lock": sorted(set(x.loc[x["status"].eq("daily_loss_guard") & x["true_daily_lock"].eq(False), "decision_utc"].dt.strftime("%Y-%m-%d"))),
            "lock_days_logged": sorted(set(x.loc[x["status"] == "daily_loss_guard", "decision_utc"].dt.strftime("%Y-%m-%d")))},
    }
    out = Path(__file__).with_name("live_controls_recompute.json")
    out.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    x.to_csv(Path(__file__).with_name("live_controls_decisions.csv"), index=False)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
