"""H-027 / H-028: two fixed SMC/ICT market-structure rules on XM GOLD# M1, net of cost, against no-trade.

H-027 (Asian-range liquidity sweep reversal, "Judas swing"): the London window [09:00, 12:00) server time takes
out the Asian range [01:00, 08:00) on one side and a 5-minute bar closes back inside -> trade back toward the other
side of the range: stop at the sweep extreme, target the opposite range edge, exit at 20:00 at the latest.

H-028 (fair value gap continuation): an M15 three-bar gap after a displacement bar (body > 1 ATR14 of M15) formed
in [09:00, 20:00) -> limit order at the gap midpoint for 4 hours, stop beyond the first bar of the pattern, target
2R, 8 hours timeout.

Both rules are fixed before any result is seen (no search). Development evidence only: 2019-2026 prices have been
inspected by other studies. Bars are bid; the ask is bid + SPREAD x 0.01 x k. One round trip pays one spread
(long at entry, short at exit) plus 0.085 USD/oz; long positions pay swap per server night, shorts get no credit.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from exp_h012_v1 import load_csv
from exp_intraday_momentum_v1 import describe, load_raw, nights, sha256, stitch, week_ids

ROOT = Path(__file__).resolve().parent
SPEC_DEFAULT = {
    "csv": "GOLD#_M1_201401020000_202605082357.csv", "csv_until": "2024-01-10",
    "csv_sha256": "6cd87c0c4518bc8e2ae090cef0a750fc90711e31b9d838cf9a27337cb58c49eb",
    "raw_m1": "training_runs/20261218T085516Z_gold_long_train_v2/raw_bars/M1.csv.gz", "raw_from": "2024-01-10",
    "raw_m1_sha256": "d6872c8987881f8833bc4b360479fa31e08d06f92de6fcc0668b2b5ab52b7e3e",
    "stitch_max_open_diff": 0.01,
    "start": "2019-01-01", "end": "2026-12-12", "read_until": "2026-12-16", "protection_floor": "2026-12-21",
    "split": "2023-01-01", "k": 1.21, "extra_cost": 0.085, "stress": [1.5, 2.0],
    "swap_long_bp": 74.84 * 0.01 / 4449.02 * 1e4,
    "asia": ["01:00", "08:00"], "london": ["09:00", "12:00"], "sweep_bar_min": 5, "sweep_exit": "20:00",
    "min_asia_bars": 300,
    "fvg_bar_min": 15, "fvg_hours": [9, 20], "atr_n": 14, "displacement_atr": 1.0, "fvg_wait_min": 240,
    "fvg_rr": 2.0, "fvg_timeout_min": 480,
    "part": "H027",
    "min_trades": 200, "bootstrap_draws": 5000, "seed": 20261220, "ci_level": 0.975,  # Bonferroni over 2 rules
}


# ---------------------------------------------------------------- execution

class Bars:
    def __init__(self, f):
        self.T = f["TIME_DT"].to_numpy("datetime64[ns]")
        self.O, self.H, self.L, self.C = (f[c].to_numpy(float) for c in ("OPEN", "HIGH", "LOW", "CLOSE"))
        self.S = f["SPREAD"].to_numpy(float) * 0.01  # USD/oz


def first_at_or_after(b, when):
    return int(np.searchsorted(b.T, np.datetime64(when, "ns")))


def bracket(b, i0, side, sl, tp, i_end, k, intrabar_fill=False, timeout_close=False):
    """First touch from bar i0 (included) to i_end (excluded) on bid bars; shorts trigger on ask = bid + spread x k.
    Same bar SL and TP -> SL. A bar opening beyond the stop exits at that open (also the entry bar), except a limit
    order filled inside bar i0 (intrabar_fill): that bar's open came before the fill, so it can only stop at the stop
    price and cannot reach the target. Timeout: open of bar i_end, or with timeout_close the close of bar i_end - 1.
    Returns (exit price: bid for a long, ask for a short; exit index; reason)."""
    sp = b.S[i0:i_end] * k
    if side > 0:
        hit_sl, hit_tp = b.L[i0:i_end] <= sl, b.H[i0:i_end] >= tp
    else:
        hit_sl, hit_tp = b.H[i0:i_end] + sp >= sl, b.L[i0:i_end] + sp <= tp
    if intrabar_fill and len(hit_tp):
        hit_tp = hit_tp.copy()
        hit_tp[0] = False
    any_hit = hit_sl | hit_tp
    if any_hit.any():
        j = int(np.argmax(any_hit))
        i = i0 + j
        if hit_sl[j]:
            if intrabar_fill and j == 0:
                return sl, i, "sl"
            op = b.O[i] + (sp[j] if side < 0 else 0.0)
            return (min(op, sl) if side > 0 else max(op, sl)), i, "sl"
        return tp, i, "tp"
    if timeout_close:
        i = i_end - 1
        return b.C[i] + (b.S[i] * k if side < 0 else 0.0), i, "time_close"
    if i_end >= len(b.T):
        return None, None, "no_exit_bar"
    return b.O[i_end] + (b.S[i_end] * k if side < 0 else 0.0), i_end, "time"


def settle(b, side, entry, exit_px, i_entry, i_exit, risk, spec, k):
    """Net USD/oz, R and bp. entry: ask paid (long) or bid received (short); exit_px: bid (long) or ask (short).
    The 0.085 extra cost is never scaled by the spread stress. spread_usd: the one spread of the round trip."""
    usd = (exit_px - entry if side > 0 else entry - exit_px) - spec["extra_cost"]
    n = int(nights(pd.Series([pd.Timestamp(b.T[i_entry])]), pd.Series([pd.Timestamp(b.T[i_exit])]))[0])
    swap = n * spec["swap_long_bp"] * 1e-4 * entry if side > 0 else 0.0
    usd -= swap
    spread = b.S[i_entry] * k if side > 0 else b.S[i_exit] * k
    return {"usd": usd, "r": usd / risk, "bp": usd / entry * 1e4, "nights": n, "swap_usd": swap,
            "spread_usd": spread, "cost_usd": spread + spec["extra_cost"] + swap}


# ---------------------------------------------------------------- H-027

def day_index(b):
    days = b.T.astype("datetime64[D]")
    starts = np.flatnonzero(np.r_[True, days[1:] != days[:-1]])
    return days, starts, np.r_[starts[1:], len(days)]


def hm(s):
    h, m = s.split(":")
    return np.timedelta64(int(h) * 60 + int(m), "m")


def sweep_events(b, spec, lo_day, hi_day):
    """One candidate per weekday: (day, side, sweep bar end index, sweep extreme, opposite edge) or a skip reason."""
    days, st, en = day_index(b)
    out = []
    a0, a1, l0, l1 = (hm(x) for x in (*spec["asia"], *spec["london"]))
    step = np.timedelta64(spec["sweep_bar_min"], "m")
    for s, e in zip(st, en):
        d = days[s]
        if d < lo_day or d >= hi_day or pd.Timestamp(d).dayofweek > 4:
            continue
        tod = b.T[s:e] - d.astype("datetime64[ns]")
        asia = np.flatnonzero((tod >= a0) & (tod < a1)) + s
        row = {"day": pd.Timestamp(d)}
        if len(asia) < spec["min_asia_bars"]:
            out.append({**row, "skip": "asia_bars"}); continue
        ah, al = b.H[asia].max(), b.L[asia].min()
        lon = np.flatnonzero((tod >= l0) & (tod < l1)) + s
        if not len(lon):
            out.append({**row, "skip": "no_london_bars"}); continue
        slot = ((b.T[lon] - d.astype("datetime64[ns]") - l0) // step).astype(int)
        found = None
        for g in np.unique(slot):
            idx = lon[slot == g]
            hi, lo, cl = b.H[idx].max(), b.L[idx].min(), b.C[idx[-1]]
            bear, bull = hi > ah and cl < ah, lo < al and cl > al
            if bear and bull:
                found = {**row, "skip": "both_sides_one_bar"}; break
            if bear or bull:
                upto = lon[lon <= idx[-1]]
                found = {**row, "side": -1 if bear else 1, "i_sweep_end": int(idx[-1]),
                         "extreme": float(b.H[upto].max() if bear else b.L[upto].min()),
                         "target": float(al if bear else ah), "asia_high": float(ah), "asia_low": float(al)}
                break
        out.append(found or {**row, "skip": "no_sweep"})
    return out


def run_sweeps(b, events, spec, k_mult=1.0):
    """Entry needs only what is known at the sweep close: the next minute must exist before 12:00. Exit: stop, target
    or the open of the first quote at or after 20:00 (on a day that closes early this is the next session, with
    swap); the last bar of a day is never known in advance, so no exit is backdated to it."""
    k = spec["k"] * k_mult
    rows = []
    for ev in events:
        if "side" not in ev:
            continue
        i = ev["i_sweep_end"] + 1
        d = np.datetime64(ev["day"], "ns")
        if i >= len(b.T) or b.T[i] - b.T[i - 1] > np.timedelta64(1, "m") or b.T[i] >= d + hm(spec["london"][1]):
            rows.append({**ev, "status": "no_entry_bar"}); continue
        i_end = first_at_or_after(b, d + hm(spec["sweep_exit"]))
        side = ev["side"]
        entry = b.O[i] + (b.S[i] * k if side > 0 else 0.0)
        sl, tp = ev["extreme"], ev["target"]
        risk = (entry - sl) if side > 0 else (sl - entry)
        if risk <= 0 or ((tp - entry) * side) <= 0:
            rows.append({**ev, "status": "entry_beyond_stop_or_target"}); continue
        if i_end >= len(b.T):
            raise ValueError("data end before timeout quote; extend input, do not backdate an exit")
        px, ix, why = bracket(b, i, side, sl, tp, i_end, k)
        res = settle(b, side, entry, px, i, ix, risk, spec, k)
        # same entry, held to the timeout without stop or target (exit mechanism diagnostic)
        tpx, tix, _ = bracket(b, i, side, -np.inf * side, np.inf * side, i_end, k)
        plain = settle(b, side, entry, tpx, i, tix, risk, spec, k)
        j = ev["i_sweep_end"]  # known at the decision: spread and close of the sweep bar's last minute
        rows.append({**ev, "status": "trade", "t_entry": pd.Timestamp(b.T[i]), "t_exit": pd.Timestamp(b.T[ix]),
                     "entry": entry, "sl": sl, "tp": tp, "risk": risk, "exit": px, "reason": why, **res,
                     "plain_time_exit_bp": plain["bp"],
                     "cost_ex_ante_usd": b.S[j] * k + spec["extra_cost"], "risk_ex_ante": abs(b.C[j] - sl)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- H-028

def m15(b, minutes):
    """Server-aligned bars of `minutes` from M1: open/high/low/close, first and last M1 index, start time."""
    slot = b.T.astype("datetime64[m]").astype("int64") // minutes
    starts = np.flatnonzero(np.r_[True, slot[1:] != slot[:-1]])
    ends = np.r_[starts[1:], len(slot)] - 1
    f = pd.DataFrame({"t": (slot[starts] * minutes).astype("datetime64[m]").astype("datetime64[ns]"),
                      "o": b.O[starts], "h": np.maximum.reduceat(b.H, starts), "l": np.minimum.reduceat(b.L, starts),
                      "c": b.C[ends], "i_first": starts, "i_last": ends})
    prev_c = f["c"].shift(1)
    tr = np.maximum(f["h"] - f["l"], np.maximum((f["h"] - prev_c).abs(), (f["l"] - prev_c).abs()))
    return f.assign(tr=tr)


def fvg_events(b, spec, lo_day, hi_day):
    m = spec["fvg_bar_min"]
    f = m15(b, m)
    atr = f["tr"].rolling(spec["atr_n"]).mean().shift(2)  # through bar i-2: known before the displacement bar
    step = pd.Timedelta(minutes=m)
    contiguous = (f["t"] - f["t"].shift(1) == step) & (f["t"].shift(1) - f["t"].shift(2) == step)
    body = f["c"].shift(1) - f["o"].shift(1)
    bull = (f["l"] > f["h"].shift(2)) & (body > spec["displacement_atr"] * atr)
    bear = (f["h"] < f["l"].shift(2)) & (-body > spec["displacement_atr"] * atr)
    hour = f["t"].dt.hour
    ok = contiguous & (bull | bear) & (hour >= spec["fvg_hours"][0]) & (hour < spec["fvg_hours"][1]) \
        & (f["t"].dt.dayofweek <= 4) & (f["t"] >= pd.Timestamp(lo_day)) & (f["t"] < pd.Timestamp(hi_day))
    ev = f[ok].copy()
    ev["side"] = np.where(bull[ok], 1, -1)
    ev["mid"] = np.where(ev["side"] > 0, (ev["l"] + f["h"].shift(2)[ok]) / 2, (ev["h"] + f["l"].shift(2)[ok]) / 2)
    ev["stop"] = np.where(ev["side"] > 0, f["l"].shift(2)[ok], f["h"].shift(2)[ok])
    ev["atr"] = atr[ok]
    return ev.reset_index(drop=True)


def run_fvg(b, ev, spec, k_mult=1.0, max_cost_ratio=None):
    """Chronological, one order or position at a time. The order is placed at the M15 close (t + 15 min) and
    expires 240 minutes later; an unfilled order occupies until expiry, a position until its exit (the exit minute
    itself when stopped or targeted inside a bar). A fill counts when the ask (long) or bid (short) reaches the
    midpoint; it fills at the midpoint (no positive slippage), also when the bar opens through it.
    max_cost_ratio (H-029): skip the order before placing it when (spread of the pattern's last minute x k + extra
    cost) / planned risk exceeds it; a skipped order does not occupy."""
    k = spec["k"] * k_mult
    rows, busy = [], np.datetime64("1970-01-01", "ns")
    step = np.timedelta64(spec["fvg_bar_min"], "m")
    wait, tout = np.timedelta64(spec["fvg_wait_min"], "m"), np.timedelta64(spec["fvg_timeout_min"], "m")
    for e in ev.itertuples():
        t_ready = np.datetime64(e.t, "ns") + step
        if t_ready < busy:
            rows.append({"t": e.t, "side": e.side, "status": "busy"}); continue
        if max_cost_ratio is not None and e.stop != e.mid and \
                (b.S[e.i_last] * k + spec["extra_cost"]) / abs(e.mid - e.stop) > max_cost_ratio:
            rows.append({"t": e.t, "side": e.side, "status": "cost_gate"}); continue
        i0, i1 = first_at_or_after(b, t_ready), first_at_or_after(b, t_ready + wait)
        if i0 >= len(b.T):
            break
        if e.side > 0:
            touch = b.L[i0:i1] + b.S[i0:i1] * k <= e.mid
        else:
            touch = b.H[i0:i1] >= e.mid
        if not touch.any():
            rows.append({"t": e.t, "side": e.side, "status": "not_filled"})
            busy = t_ready + wait
            continue
        i = i0 + int(np.argmax(touch))
        opened_through = (b.O[i] + b.S[i] * k <= e.mid) if e.side > 0 else (b.O[i] >= e.mid)
        side, entry, risk = e.side, e.mid, abs(e.mid - e.stop)
        if risk <= 0:
            rows.append({"t": e.t, "side": e.side, "status": "zero_risk"}); continue
        sl, tp = entry - side * risk, entry + side * spec["fvg_rr"] * risk
        i_end = first_at_or_after(b, b.T[i] + tout)
        px, ix, why = bracket(b, i, side, sl, tp, i_end, k, intrabar_fill=not opened_through)
        if px is None:
            rows.append({"t": e.t, "side": e.side, "status": why}); break
        res = settle(b, side, entry, px, i, ix, risk, spec, k)
        busy = b.T[ix] + (np.timedelta64(1, "m") if why in ("sl", "tp") else np.timedelta64(0, "m"))
        rows.append({"t": e.t, "side": side, "status": "trade", "t_entry": pd.Timestamp(b.T[i]), "i_fill": i,
                     "intrabar_fill": not opened_through, "i_end": i_end,
                     "t_exit": pd.Timestamp(b.T[ix]), "entry": entry, "sl": sl, "tp": tp, "risk": risk,
                     "risk_atr": risk / e.atr, "exit": px, "reason": why, **res,
                     "cost_ex_ante_usd": b.S[e.i_last] * k + spec["extra_cost"], "risk_ex_ante": risk})
    return pd.DataFrame(rows)


def mirror_fvg(b, t, spec, k_mult=1.0):
    """Paired counterfactual diagnostic, not a strategy: for every filled FVG trade, the opposite side at the same
    minute and planned risk, mirrored bracket, same timeout. The ask at a long fill is the midpoint, so the mirror
    short sells at the bid (midpoint - spread); a short filled at the bid makes the mirror long buy at the ask.
    No occupancy: mirrored trades may overlap."""
    k = spec["k"] * k_mult
    rows = []
    for r in t[t["status"] == "trade"].itertuples():
        i, side = int(r.i_fill), -int(r.side)
        entry = r.entry - b.S[i] * k if side < 0 else r.entry + b.S[i] * k
        sl, tp = entry - side * r.risk, entry + side * spec["fvg_rr"] * r.risk
        px, ix, why = bracket(b, i, side, sl, tp, int(r.i_end), k, intrabar_fill=bool(r.intrabar_fill))
        if px is None:
            continue
        res = settle(b, side, entry, px, i, ix, r.risk, spec, k)
        rows.append({"t": r.t, "side": side, "status": "trade", "t_entry": r.t_entry,
                     "t_exit": pd.Timestamp(b.T[ix]), "entry": entry, "sl": sl, "tp": tp,
                     "risk": r.risk, "exit": px, "reason": why, **res})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- statistics

def boot(stat, weeks, draws, seed, level):
    uw, inv = np.unique(weeks, return_inverse=True)
    groups = [np.flatnonzero(inv == g) for g in range(len(uw))]
    rng = np.random.default_rng(seed)
    vals = [stat(np.concatenate([groups[p] for p in rng.integers(0, len(uw), len(uw))])) for _ in range(draws)]
    a = (1 - level) / 2 * 100
    return [float(np.percentile(vals, a)), float(np.percentile(vals, 100 - a))]


def summarize(t, n_days, spec, seed):
    t = t[t["status"] == "trade"] if "status" in t else t
    if not len(t):
        return {"n": 0, "net_bp_per_day": 0.0, "coverage": 0.0}
    bp, r = t["bp"].to_numpy(), t["r"].to_numpy()
    w = week_ids(t["t_entry"])
    split = (t["t_entry"] < pd.Timestamp(spec["split"])).to_numpy()
    return {"n": int(len(t)), "trades_per_day": len(t) / n_days, "coverage": t["t_entry"].dt.normalize().nunique() / n_days,
            "bp": describe(bp), "r": describe(r), "net_bp_per_day": float(bp.sum() / n_days),
            "net_r_per_day": float(r.sum() / n_days),
            "ci_bp": boot(lambda i: bp[i].mean(), w, spec["bootstrap_draws"], seed, spec["ci_level"]),
            "ci_r": boot(lambda i: r[i].mean(), w, spec["bootstrap_draws"], seed, spec["ci_level"]),
            "halves_bp": {"2019-2022": float(bp[split].mean()) if split.any() else None,
                          "2023-2026": float(bp[~split].mean()) if (~split).any() else None},
            "by_year_bp": {str(y): describe(g["bp"]) for y, g in t.groupby(t["t_entry"].dt.year)},
            "by_side_bp": {("long" if s > 0 else "short"): describe(g["bp"]) for s, g in t.groupby("side")},
            "exits": {str(k): int(v) for k, v in t["reason"].value_counts().items()},
            "mean_cost_bp_note": "cost = spread x k + 0.085 per round trip, long swap per night"}


def decide(s, stress15, spec):
    """bp per trade. n < min -> inconclusive; CI (Bonferroni over 2 rules) lower > 0, both halves > 0, spread x1.5
    mean > 0 and both the long and the short side mean > 0 (else the gain may be the gold drift) -> supported;
    point mean <= 0 -> refuted; else inconclusive."""
    if s["n"] < spec["min_trades"]:
        return "inconclusive"
    mean = s["bp"]["net_mean"]
    halves = [v for v in s["halves_bp"].values() if v is not None]
    sides = [s["by_side_bp"].get(x, {}).get("net_mean") for x in ("long", "short")]
    both_sides = all(v is not None and v > 0 for v in sides)
    if s["ci_bp"][0] > 0 and len(halves) == 2 and min(halves) > 0 and stress15 > 0 and both_sides:
        return "supported"
    if mean <= 0:
        return "refuted"
    return "inconclusive"


# ---------------------------------------------------------------- run

def load_bars(spec):
    if pd.Timestamp(spec["read_until"]) >= pd.Timestamp(spec["protection_floor"]):
        raise SystemExit("read_until reaches the S4 v5 protection floor")
    if sha256(ROOT / spec["csv"]) != spec["csv_sha256"]:
        raise SystemExit("CSV does not match its preregistered SHA-256")
    a = load_csv(ROOT / spec["csv"], pd.Timestamp(spec["start"]) - pd.Timedelta(days=3),
                 pd.Timestamp(spec["csv_until"]) + pd.Timedelta(days=20))
    raw = load_raw(ROOT / spec["raw_m1"], spec["raw_from"], spec["read_until"], spec["raw_m1_sha256"])
    bars, check = stitch(a, raw[["TIME_DT", "OPEN", "HIGH", "LOW", "CLOSE", "SPREAD"]], spec["raw_from"],
                         spec["stitch_max_open_diff"])
    if (bars["SPREAD"][bars["TIME_DT"] >= pd.Timestamp(spec["start"])] <= 0).mean() > 0.01:
        raise SystemExit("more than 1% of bars have SPREAD <= 0")
    return bars, check


def run(run_dir, spec, trials):
    spec = {**SPEC_DEFAULT, **spec}
    bars, check = load_bars(spec)
    b = Bars(bars)
    lo, hi = np.datetime64(spec["start"], "D"), np.datetime64(spec["end"], "D")
    wd = pd.bdate_range(spec["start"], pd.Timestamp(spec["end"]) - pd.Timedelta(days=1))
    n_days = len(wd)
    res = {"part": spec["part"], "stitch_check": check, "weekdays": n_days,
           "no_trade": {"n": 0, "net_bp_per_day": 0.0, "net_r_per_day": 0.0}}
    if spec["part"] == "H027":
        sw_ev = sweep_events(b, spec, lo, hi)
        t, name, again = run_sweeps(b, sw_ev, spec), "H-027_sweep_reversal", lambda m: run_sweeps(b, sw_ev, spec, m)
    else:
        fv_ev = fvg_events(b, spec, lo, hi)
        t, name, again = run_fvg(b, fv_ev, spec), "H-028_fvg_continuation", lambda m: run_fvg(b, fv_ev, spec, m)
    if True:
        s = summarize(t, n_days, spec, spec["seed"])
        stress = {f"x{m}": summarize(again(m), n_days, spec, spec["seed"]) for m in spec["stress"]}
        s["stress"] = {k: {kk: v.get(kk) for kk in ("n", "net_bp_per_day")} | {"mean_bp": v["bp"]["net_mean"] if v["n"] else None}
                       for k, v in stress.items()}
        s["status_counts"] = {str(k): int(v) for k, v in t["status"].value_counts().items()} if len(t) else {}
        s["outcome"] = decide(s, s["stress"]["x1.5"]["mean_bp"] or -1.0, spec)
        res[name] = s
    if spec["part"] == "H027":
        sk = pd.DataFrame(sw_ev)
        res[name]["day_counts"] = {str(k): int(v) for k, v in sk["skip"].fillna("event").value_counts().items()}
        tr = t[t["status"] == "trade"]
        res[name]["plain_time_exit_bp"] = describe(tr["plain_time_exit_bp"]) if len(tr) else {"n": 0}
        t.to_csv(run_dir / "h027_days.csv", index=False)
    else:
        res[name]["events"] = int(len(fv_ev))
        paired = mirror_fvg(b, t, spec)
        paired.to_csv(run_dir / "h028_mirror_pairs.csv", index=False)
        res[name]["mirror_paired_diagnostic"] = summarize(paired, n_days, spec, spec["seed"])
        ft = t[t["status"] == "trade"]
        if len(ft):
            res[name]["risk_atr_quartiles"] = [float(x) for x in ft["risk_atr"].quantile([.25, .5, .75])]
        t.to_csv(run_dir / "h028_events.csv", index=False)
    return finish(res, name, spec, bars, trials)


def finish(res, name, spec, bars, trials):
    a = res[name]
    outcome = a["outcome"]
    f = lambda s: (f"{s['n']} trades, mean {s['bp']['net_mean']:.2f} bp CI {[round(x, 2) for x in s['ci_bp']]}, "
                   f"{s['net_bp_per_day']:.2f} bp/day, R {s['r']['net_mean']:.3f}, PF {s['bp']['pf']:.2f} -> {s['outcome']}"
                   if s["n"] else f"0 trades -> {s['outcome']}")
    summary = f"SMC {name}: {f(a)}; no-trade 0 bp/day"
    report = "\n".join([
        "# SMC／ICT 市場結構（H-027 掃流動性反轉、H-028 FVG 延續）", "", summary, "",
        "兩條規則在看結果前固定，沒有參數搜尋；CI 以 ISO 週區塊 bootstrap，兩條規則 Bonferroni（97.5%）。",
        "成本：bid bar；多單以 ask（bid + SPREAD × 0.01 × 1.21）進場，空單以 ask 出場，一個來回一次點差，另加 0.085 USD/oz；多單每晚 swap 1.682 bp，空單不計 swap 收入。",
        "限價單（H-028）：多單在 ask 觸及中點時成交，空單在 bid 觸及中點時成交；同一根 bar 同時碰到停損與目標時算停損。",
        "不交易基準：0 筆、每日 0 bp。證據等級：development（2019–2026 價格已被其他研究看過，但這兩條規則從未計算過）。",
        "", "```json", json.dumps(res, indent=1, default=str), "```"])
    sources = [{"path": spec["csv"], "sha256": spec["csv_sha256"], "retention_status": "local_only_not_durable (gitignored; identity by sha256)"},
               {"path": spec["raw_m1"], "sha256": spec["raw_m1_sha256"], "retention_status": "git (v2 run directory)"}]
    manifest = {"symbols": ["GOLD#"], "data_sources": [s["path"] for s in sources], "source_files": sources,
                "timezone": "MT5 server clock (UTC+2 winter / UTC+3 summer)",
                "data_start_utc": str(bars["TIME_DT"].iloc[0]) + " (server clock)", "data_end_utc": str(bars["TIME_DT"].iloc[-1]) + " (server clock)",
                "train_start_utc": "not_applicable_no_training", "train_end_utc": "not_applicable_no_training",
                "train_rows": "not_applicable_no_training", "validation_start_utc": "not_applicable_no_training",
                "validation_end_utc": "not_applicable_no_training", "validation_rows": "not_applicable_no_training",
                "test_start_utc": spec["start"] + " (server clock)", "test_end_utc": spec["end"] + " (server clock)",
                "test_rows": int(a["n"]), "purge_details": "not_applicable_no_training", "embargo_details": "not_applicable_no_training",
                "raw_snapshot_retained": False,
                "reproducibility_claim": "code_and_parameters_only; every trade and skip in h027_days.csv or h028_events.csv (git); the CSV part of the M1 input is local only, identified by sha256",
                "stitch_check": res["stitch_check"], "mt5_fetch": {"used": False, "not_applicable_reason": "CSV input"}}
    return {"outcome": outcome, "evidence_class": "development", "summary": summary,
            "failure_cause": {"supported": "none", "refuted": "information", "inconclusive": "method"}[outcome],
            "lessons": f"SMC {name}: {outcome}",
            "next_questions": {"supported": "freeze the rule; confirm only on data after the freeze",
                               "refuted": "these fixed SMC rules do not beat no-trade net of cost",
                               "inconclusive": "evidence insufficient either way; no rule change from this result"}[outcome],
            "metrics": {**res, "trades_per_day": a["n"] / res["weekdays"],
                        "realized_win_rate": a["bp"].get("win_rate") if a["n"] else None,
                        "pf": a["bp"].get("pf") if a["n"] else None, "mean_r": a["r"].get("net_mean") if a["n"] else None,
                        "pnl": f"{a['bp']['total']:.1f} bp" if a["n"] else "0", "max_dd": f"{a['bp']['max_dd']:.1f} bp" if a["n"] else "0"},
            "report": report, "manifest_data": manifest, "model_note": "no model; two fixed SMC/ICT rules"}


# ---------------------------------------------------------------- selftest (synthetic only)

def selftest():
    spec = dict(SPEC_DEFAULT)
    day = pd.Timestamp("2024-03-05")  # Tuesday
    t = pd.date_range(day + pd.Timedelta(hours=1), day + pd.Timedelta(hours=21), freq="1min")
    px = np.full(len(t), 100.0)
    tod = (t - day) / pd.Timedelta(minutes=1)
    px[(tod >= 60) & (tod < 480)] = 100.0 + np.sin(np.arange(((tod >= 60) & (tod < 480)).sum())) * 1.0  # Asia 99..101
    f = pd.DataFrame({"TIME_DT": t, "OPEN": px, "HIGH": px + 0.05, "LOW": px - 0.05, "CLOSE": px, "SPREAD": 10})
    i_sweep = int(np.flatnonzero(tod == 600)[0])  # 10:00 bar spikes to 103, closes 100.5
    f.loc[i_sweep, ["HIGH", "CLOSE"]] = [103.0, 100.5]
    after = tod > 604
    f.loc[after, ["OPEN", "HIGH", "LOW", "CLOSE"]] = 100.0
    i_drop = int(np.flatnonzero(tod == 700)[0])  # falls through the Asian low at 11:40
    f.loc[i_drop:, ["OPEN", "HIGH", "LOW", "CLOSE"]] = 98.0
    f.loc[i_drop:, "HIGH"] = 98.05
    b = Bars(f)
    ev = sweep_events(b, spec, np.datetime64("2024-03-05"), np.datetime64("2024-03-06"))
    assert ev[0]["side"] == -1 and ev[0]["extreme"] == 103.0, ev
    tr = run_sweeps(b, ev, spec)
    row = tr.iloc[0]
    assert row["status"] == "trade" and row["reason"] == "tp", row
    exp = row["entry"] - row["tp"] - 0.085  # short: entry bid 100.0, target hit when ask <= Asian low
    assert abs(row["usd"] - exp) < 1e-9 and row["nights"] == 0, (row["usd"], exp)
    # stop first when one bar touches both
    px, ix, why = bracket(b, i_drop - 5, -1, 100.02, 98.5, i_drop + 10, 1.21)
    assert why == "sl", why
    # long bracket and swap across midnight
    t2 = pd.date_range("2024-03-06 23:00", "2024-03-07 02:00", freq="1min")
    g = pd.DataFrame({"TIME_DT": t2, "OPEN": 100.0, "HIGH": 100.05, "LOW": 99.95, "CLOSE": 100.0, "SPREAD": 10})
    g.loc[len(g) - 5:, ["OPEN", "HIGH", "LOW", "CLOSE"]] = [102.0, 102.1, 101.9, 102.0]
    b2 = Bars(g)
    px, ix, why = bracket(b2, 1, 1, 99.0, 102.05, len(t2) - 1, 1.21)
    s = settle(b2, 1, 100.121, px, 1, ix, 1.121, spec, 1.21)
    assert why == "tp" and s["nights"] == 3 and s["swap_usd"] > 0, (why, s)  # Wed -> Thu counts 3
    # FVG: three contiguous M15 bars, displacement body > ATR
    t3 = pd.date_range("2024-03-04 04:00", "2024-03-04 14:00", freq="1min")
    h = pd.DataFrame({"TIME_DT": t3, "OPEN": 100.0, "HIGH": 100.1, "LOW": 99.9, "CLOSE": 100.0, "SPREAD": 10})
    m = (h["TIME_DT"] >= "2024-03-04 09:15") & (h["TIME_DT"] < "2024-03-04 09:30")
    h.loc[m, ["OPEN", "HIGH", "LOW", "CLOSE"]] = np.c_[np.linspace(100, 103, m.sum()), np.linspace(100.1, 103.1, m.sum()),
                                                       np.linspace(99.9, 102.9, m.sum()), np.linspace(100, 103, m.sum())]
    h.loc[h["TIME_DT"] >= "2024-03-04 09:30", ["OPEN", "HIGH", "LOW", "CLOSE"]] = [103.0, 103.1, 102.9, 103.0]
    b3 = Bars(h)
    fe = fvg_events(b3, spec, np.datetime64("2024-03-04"), np.datetime64("2024-03-05"))
    assert len(fe) == 1 and fe.iloc[0]["side"] == 1 and fe.iloc[0]["t"] == pd.Timestamp("2024-03-04 09:30"), fe
    assert abs(fe.iloc[0]["mid"] - (102.9 + 100.1) / 2) < 1e-9 and fe.iloc[0]["stop"] == 99.9
    out = run_fvg(b3, fe, spec)
    assert out.iloc[0]["status"] == "not_filled", out  # price never returns to the midpoint
    # fill: price returns to the midpoint at 10:00, then rallies to the 2R target
    h2 = h.copy()
    back = (h2["TIME_DT"] >= "2024-03-04 10:00") & (h2["TIME_DT"] < "2024-03-04 10:05")
    h2.loc[back, ["OPEN", "HIGH", "LOW", "CLOSE"]] = [101.5, 101.6, 101.2, 101.5]
    h2.loc[h2["TIME_DT"] >= "2024-03-04 10:05", ["OPEN", "HIGH", "LOW", "CLOSE"]] = [105.0, 106.5, 104.9, 105.0]
    b4 = Bars(h2)
    out = run_fvg(b4, fvg_events(b4, spec, np.datetime64("2024-03-04"), np.datetime64("2024-03-05")), spec)
    r0 = out[out["status"] == "trade"].iloc[0]
    assert r0["t_entry"] == pd.Timestamp("2024-03-04 10:00") and r0["reason"] == "tp", r0
    assert abs(r0["usd"] - (2 * (101.5 - 99.9) - 0.085)) < 1e-9, r0["usd"]  # entry 101.5, risk 1.6, 2R target
    mir = mirror_fvg(b4, out, spec)
    assert mir.iloc[0]["reason"] == "sl" and mir.iloc[0]["side"] == -1
    # Codex r1 cases
    t5 = pd.date_range("2024-03-05 10:00", periods=6, freq="1min")
    c = pd.DataFrame({"TIME_DT": t5, "OPEN": 102.0, "HIGH": 103.0, "LOW": 99.5, "CLOSE": 100.0, "SPREAD": 0})
    c.loc[1:, ["OPEN", "HIGH", "LOW", "CLOSE"]] = 100.0
    b5 = Bars(c)
    assert bracket(b5, 0, 1, 99.0, 102.0, 5, 1.21, intrabar_fill=True)[2] == "time"  # pre-fill high cannot target
    c.loc[0, ["OPEN", "LOW"]] = [95.0, 95.0]
    b5 = Bars(c)
    assert bracket(b5, 0, 1, 99.0, 102.0, 5, 1.21)[:3] == (95.0, 0, "sl")  # gap through the stop on the first bar
    assert bracket(b5, 0, 1, 99.0, 102.0, 5, 1.21, timeout_close=False, intrabar_fill=True)[0] == 99.0
    st = settle(b5, -1, 100.0, 100.0, 1, 2, 1.0, spec, 1.21 * 1.5)
    assert abs(st["usd"] + 0.085) < 1e-12  # the 0.085 extra cost is not scaled by the spread stress
    # H-027: no hindsight close; wait for the next available quote and charge swap
    early = f[f["TIME_DT"] < day + pd.Timedelta(hours=11)].copy()
    early.loc[early.index[-1], "CLOSE"] = 100.3
    tail = pd.DataFrame({"TIME_DT": [day + pd.Timedelta(days=1, hours=1)],
                         "OPEN": [100.0], "HIGH": [100.0], "LOW": [100.0],
                         "CLOSE": [100.0], "SPREAD": [10]})
    b6 = Bars(pd.concat([early, tail], ignore_index=True))
    tr6 = run_sweeps(b6, sweep_events(b6, spec, np.datetime64("2024-03-05"), np.datetime64("2024-03-06")), spec)
    assert tr6.iloc[0]["reason"] == "time" and tr6.iloc[0]["nights"] == 1, tr6.iloc[0]
    assert tr6.iloc[0]["t_exit"] == day + pd.Timedelta(days=1, hours=1)
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
