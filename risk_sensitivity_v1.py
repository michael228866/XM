"""RISK_PER_TRADE 離線敏感度分析（描述性，開發期資料，不選參數）。

輸入：嚴格語義 214 筆交易（T-008 trades_A.csv，含 sl_distance、spread_points、r）。
手數規則照抄 gemini.py（約 1289-1310 行與 normalize_lot）：
  stop_cost = sl_distance*100 + spread_points*0.01*100
  raw_lot = balance * risk / stop_cost
  raw_lot < 0.01 時：raw_lot*1.5 >= 0.01 用 0.01，否則跳過；其他往下取到 0.01 的倍數。
假設：volume_min = volume_step = 0.01（XM GOLD# 現行值，執行時不連 MT5）；1 手 = 100 盎司。
損益近似：r * lot * sl_distance * 100（r 已含成本）。不模擬每日 5% 虧損閘門以外的其他閘門。
"""
import argparse
import json
import math
from pathlib import Path

import pandas as pd

MIN_LOT, STEP, MIN_MULT = 0.01, 0.01, 1.5


def lot_for(balance, risk, stop_cost):
    raw = balance * risk / stop_cost
    if raw < MIN_LOT:
        return MIN_LOT if raw * MIN_MULT >= MIN_LOT else None
    return round(math.floor(raw / STEP) * STEP, 2)  # same as gemini.normalize_lot (no volume_max cap)


def simulate(trades, start_balance, risk, compound):
    bal, peak, max_dd, rows = start_balance, start_balance, 0.0, []
    day_pnl, day = 0.0, None
    for t in trades.itertuples():
        d = t.bar_time[:10]
        if d != day:
            day, day_pnl = d, 0.0
        if day_pnl <= -0.05 * bal:  # gemini MAX_DAILY_LOSS_PCT（以已實現近似）
            rows.append(("daily_guard", None, None))
            continue
        stop_cost = t.sl_distance * 100 + t.spread_points * 0.01 * 100
        lot = lot_for(bal if compound else start_balance, risk, stop_cost)
        if lot is None:
            rows.append(("skipped", None, None))
            continue
        eff = lot * stop_cost / (bal if compound else start_balance)
        pnl = t.r * lot * t.sl_distance * 100
        bal += pnl
        day_pnl += pnl
        peak = max(peak, bal)
        max_dd = max(max_dd, (peak - bal) / peak)
        rows.append(("taken", eff, pnl))
    taken = [r for r in rows if r[0] == "taken"]
    effs = pd.Series([r[1] for r in taken], dtype=float)
    return {
        "risk": risk, "start_balance": start_balance, "compound": compound,
        "signals": len(rows), "taken": len(taken),
        "skipped_min_lot": sum(r[0] == "skipped" for r in rows),
        "daily_guard": sum(r[0] == "daily_guard" for r in rows),
        "skip_pct": round(100 * (1 - len(taken) / len(rows)), 1),
        "eff_risk_median_pct": round(100 * effs.median(), 3) if len(effs) else None,
        "eff_risk_max_pct": round(100 * effs.max(), 3) if len(effs) else None,
        "end_balance": round(bal, 2),
        "return_pct": round(100 * (bal / start_balance - 1), 2),
        "max_dd_pct": round(100 * max_dd, 2),
    }


def self_test():
    assert lot_for(1000, 0.005, 400.0) == 0.01     # raw 0.0125 往下取 0.01
    assert lot_for(1000, 0.005, 700.0) == 0.01     # raw 0.00714，×1.5 >= 0.01 用最小手
    assert lot_for(1000, 0.005, 800.0) is None     # raw 0.00625，×1.5 < 0.01 跳過
    assert abs(lot_for(10000, 0.01, 400.0) - 0.25) < 1e-12


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--balance", type=float, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    self_test()
    trades = pd.read_csv(a.trades).sort_values("bar_time")
    res = [simulate(trades, a.balance * m, risk, compound)
           for m in (0.5, 1.0, 2.0)
           for risk in (0.0025, 0.005, 0.0075, 0.01, 0.014, 0.02)
           for compound in (False, True)]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(res).to_csv(out / "risk_sensitivity.csv", index=False)
    (out / "summary.json").write_text(json.dumps({
        "trades_file": a.trades, "n_trades": len(trades), "mean_r": round(trades.r.mean(), 4),
        "balance": a.balance, "note": "開發期資料（2026-09～12 已檢視），只作描述；不據此選風險值"},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(pd.DataFrame(res).to_string(index=False))


if __name__ == "__main__":
    main()
