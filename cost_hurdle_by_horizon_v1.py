"""T-020：各持倉時間尺度的成本門檻（描述性）。事前宣告見 AGENT_TASKS.md「T-020 事前宣告」。"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HORIZONS = [5, 15, 60, 240, 1440, 7200]
EXTRA_COST = 0.085


def load(path):
    df = pd.read_csv(path, sep="\t")
    df.columns = [c.strip("<>") for c in df.columns]
    df["t"] = pd.to_datetime(df["DATE"] + " " + df["TIME"], format="%Y.%m.%d %H:%M:%S")
    return df[df["t"] >= "2019-01-01"].reset_index(drop=True)


def horizon_stats(df, h):
    t = df["t"].to_numpy("datetime64[ns]")
    # last bar with time <= t + h (time-based, not row-based)
    j = np.searchsorted(t, t + np.timedelta64(h, "m"), side="right") - 1
    close, high, low = df["CLOSE"].to_numpy(float), df["HIGH"].to_numpy(float), df["LOW"].to_numpy(float)
    valid = (j > np.arange(len(t))) & (t + np.timedelta64(h, "m") <= t[-1])
    move = np.abs(close[j] - close)
    # range over bars (t, j]: rolling max/min via reverse cumulative windows is costly; use sparse table
    rng = range_max(high, np.arange(len(t)) + 1, j) - range_min(low, np.arange(len(t)) + 1, j)
    out = pd.DataFrame({"year": df["t"].dt.year, "cost": df["SPREAD"] * 0.01 + EXTRA_COST, "move": move, "range": rng})
    return out[valid & (j >= np.arange(len(t)) + 1)]


def sparse(a, op):
    table = [a]
    k = 1
    while 2 * k <= len(a):
        prev = table[-1]
        table.append(op(prev[:-k], prev[k:]))
        k *= 2
    return table


_cache = {}


def range_query(a, lo, hi, op, key):
    if _cache.get(key, (None,))[0] is not a:  # table belongs to this exact array
        _cache[key] = (a, sparse(a, op))
    table = _cache[key][1]
    hi = np.maximum(hi, lo)
    length = hi - lo + 1
    level = np.floor(np.log2(np.maximum(length, 1))).astype(int)
    res = np.empty(len(lo))
    for lv in np.unique(level):
        m = level == lv
        tb = table[lv]
        res[m] = op(tb[np.minimum(lo[m], len(tb) - 1)], tb[np.minimum(hi[m] - (1 << lv) + 1, len(tb) - 1)])
    return res


def range_max(a, lo, hi):
    return range_query(a, np.minimum(lo, len(a) - 1), hi, np.maximum, "max")


def range_min(a, lo, hi):
    return range_query(a, np.minimum(lo, len(a) - 1), hi, np.minimum, "min")


def self_test():
    a = np.array([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0])
    _cache.clear()
    assert list(range_max(a, np.array([0, 2, 5]), np.array([3, 4, 6]))) == [4.0, 5.0, 9.0]
    assert list(range_min(a, np.array([0, 2, 5]), np.array([3, 4, 6]))) == [1.0, 1.0, 2.0]
    assert range_max(np.array([10.0, 20.0]), np.array([0]), np.array([1]))[0] == 20.0  # new data, no stale table
    _cache.clear()


def main(src, out_dir):
    self_test()
    df = load(src)
    rows = []
    for h in HORIZONS:
        s = horizon_stats(df, h)
        for year, g in list(s.groupby("year")) + [("all", s)]:
            cost, move, rng = g["cost"].median(), g["move"].median(), g["range"].median()
            per_bar = (g["cost"] / g["range"]).replace(np.inf, np.nan)  # declared statistic: median of per-bar ratios
            rows.append({"horizon_min": h, "year": year, "n": len(g), "cost_median": round(cost, 3),
                         "abs_move_median": round(move, 3), "range_median": round(rng, 3),
                         "cost_over_move": round(cost / move, 3), "cost_over_range_R": round(cost / rng, 4),
                         "median_per_bar_cost_over_range": round(per_bar.median(), 4),
                         "zero_range_bars": int((g["range"] == 0).sum())})
    res = pd.DataFrame(rows)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "cost_hurdle.csv", index=False)
    (out / "summary.json").write_text(json.dumps({"source": src, "start": str(df["t"].iloc[0]),
                                                  "end": str(df["t"].iloc[-1]), "rows": len(df)}), encoding="utf-8")
    print(res[res.year == "all"].to_string(index=False))
    print(res.pivot(index="year", columns="horizon_min", values="cost_over_range_R").to_string())
    print(res.pivot(index="year", columns="horizon_min", values="median_per_bar_cost_over_range").to_string())
    print(res.pivot(index="year", columns="horizon_min", values="range_median").to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
