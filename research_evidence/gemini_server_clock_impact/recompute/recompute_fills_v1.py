"""O-050 items 4-5: E-014 / E-015 queried MT5 deals up to the real UTC run time, but deal times are the broker server
clock (UTC+2 in November), so deals of the last 2 hours before each run were missed. Re-query read-only with the same
fill logic, (a) up to the original end (reproduction) and (b) up to the server-clock end, and compare.
    .venv\\Scripts\\python.exe -B research_evidence/gemini_server_clock_impact/recompute/recompute_fills_v1.py
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import exp_cost_bound_v1 as e15  # noqa: E402
import exp_spread_cost_v1 as e14  # noqa: E402

RUNS = {"E-014": datetime(2026, 11, 16, 15, 31, 37, 998770, tzinfo=timezone.utc),
        "E-015": datetime(2026, 11, 17, 2, 17, 37, 214805, tzinfo=timezone.utc)}
TICK_START = datetime(2023, 8, 7, tzinfo=timezone.utc)
SERVER_OFFSET = timedelta(hours=2)  # Europe/Athens in November (EET)


def deals_and_fills(mt5, end):
    raw = mt5.history_deals_get(TICK_START, end) or []
    deals = pd.DataFrame([{"position_id": d.position_id, "entry": d.entry, "type": d.type, "price": d.price,
                           "volume": d.volume, "profit": d.profit, "commission": d.commission,
                           "fee": getattr(d, "fee", 0.0), "swap": d.swap, "time": d.time, "time_msc": d.time_msc,
                           "reason": d.reason} for d in raw if d.symbol == "GOLD#" and d.type in (0, 1)])
    fills, skipped = [], 0
    for _, dl in deals[deals["entry"].isin([0, 1])].iterrows():  # same quote lookup as both experiments
        t = mt5.copy_ticks_from("GOLD#", datetime.fromtimestamp(int(dl["time"]) - 300, timezone.utc), 20000, mt5.COPY_TICKS_ALL)
        t = pd.DataFrame(t) if t is not None and len(t) else None
        q = None if t is None else t[(t["time_msc"] <= dl["time_msc"]) & (t["time_msc"] >= dl["time_msc"] - 60_000)]
        if q is None or not len(q):
            skipped += 1
            continue
        last = q.iloc[-1]
        fills.append({"side": "buy" if dl["type"] == 0 else "sell", "price": dl["price"], "bid": last["bid"],
                      "ask": last["ask"], "reason": int(dl["reason"]), "entry": int(dl["entry"]),
                      "lag_ms": int(dl["time_msc"] - last["time_msc"])})
    return deals, pd.DataFrame(fills), skipped


def main():
    import MetaTrader5 as mt5
    if not mt5.initialize():
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    out = {}
    try:
        info = mt5.symbol_info("GOLD#")
        for name, end in RUNS.items():
            res = {}
            for label, e in (("original_end", end), ("server_clock_end", end + SERVER_OFFSET)):
                deals, fills, skipped = deals_and_fills(mt5, e)
                r = {"query_end_epoch_as_server_clock": str(e), "deals": int(len(deals)), "fills": int(len(fills)),
                     "skipped_no_quote_within_60s": skipped,
                     "execution": (e14.execution if name == "E-014" else e15.execution)(fills, info.point)}
                if name == "E-015":
                    r["round_trips"] = e15.round_trips(deals, info.trade_contract_size)
                late = deals[deals["time"] > int(end.timestamp())]
                r["deals_after_original_end"] = [{"server_time": str(pd.to_datetime(int(t), unit="s")), "entry": int(en)}
                                                  for t, en in zip(late["time"], late["entry"])]
                res[label] = r
            out[name] = res
    finally:
        mt5.shutdown()
    path = Path(__file__).with_name("fills_recompute.json")
    path.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
