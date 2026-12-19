"""Data qualification: is the 'actual' in the MT5 historical USD calendar export the value as FIRST published,
or a later revision (which would leak future information into any historical surprise study)?
Compares with ALFRED vintages (alfred_fetch_v1.py). No prices are read.

    python -B calendar_alfred_check_v1.py [--mt5 <usd_calendar_values_v2_*.csv>] [--alfred research_data/alfred_v1]
    python -B calendar_alfred_check_v1.py selftest

For every MT5 value of the mapped events (scheduled before the export time):
  first   = ALFRED value of that reference period in its earliest vintage (US release date)
  latest  = ALFRED value in the newest vintage before the MT5 export time
Class: matches_first, matches_latest_only (revised value stored as actual), matches_neither, no_alfred.
Also: ALFRED first-vintage date minus the MT5 scheduled date (US Eastern), which should be 0 days.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

COMMON = Path.home() / "AppData/Roaming/MetaQuotes/Terminal/Common/Files"
# MT5 event_id -> (ALFRED series, transform, tolerance)
EVENTS = {
    840140001: ("ICSA", "level_thousands", 0.5),    # initial jobless claims, thousands
    840030015: ("UNRATE", "level", 0.05),           # unemployment rate, %
    840030016: ("PAYEMS", "change", 0.5),           # nonfarm payrolls change, thousands
    840020010: ("RSAFS", "pct_change", 0.05),       # retail sales m/m, %
}


def load_alfred(path: Path, series: str) -> pd.DataFrame:
    obs = json.loads(gzip.decompress((path / f"{series}.json.gz").read_bytes()))["observations"]
    df = pd.DataFrame(obs)
    df = df[df["value"] != "."].copy()
    df["value"] = df["value"].astype(float)
    for c in ("date", "realtime_start", "realtime_end"):
        df[c] = pd.to_datetime(df[c].replace("9999-12-31", "2262-01-01"))
    return df


def as_of(df: pd.DataFrame, vintage: pd.Timestamp) -> pd.Series:
    """Series of values by reference date as known on `vintage`."""
    v = df[(df["realtime_start"] <= vintage) & (df["realtime_end"] >= vintage)]
    return v.set_index("date")["value"].sort_index()


def transformed(df, ref, vintage, how):
    s = as_of(df, vintage)
    if ref not in s.index:
        return np.nan
    if how == "level":
        return s[ref]
    if how == "level_thousands":
        return s[ref] / 1000.0
    prev = s[s.index < ref]
    if not len(prev):
        return np.nan
    if how == "change":
        return s[ref] - prev.iloc[-1]
    return (s[ref] / prev.iloc[-1] - 1) * 100  # pct_change


def ref_date(series, period, df):
    """MT5 period (start of the reference period) -> ALFRED observation date."""
    p = pd.Timestamp(period, unit="s").normalize()
    if series == "ICSA":  # weekly, ALFRED dates the week by its ending Saturday
        cands = df["date"].drop_duplicates()
        c = cands[(cands >= p) & (cands <= p + pd.Timedelta(days=7))]
        return c.min() if len(c) else pd.NaT
    return p.replace(day=1)


def check(mt5: pd.DataFrame, alfred_dir: Path) -> dict:
    out = {}
    for eid, (series, how, tol) in EVENTS.items():
        df = load_alfred(alfred_dir, series)
        ev = mt5[(mt5["event_id"] == eid) & mt5["actual"].notna()]
        rows = []
        for r in ev.itertuples(index=False):
            ref = ref_date(series, r.period, df)
            if pd.isna(ref):
                rows.append({"cls": "no_alfred"}); continue
            vins = df.loc[df["date"] == ref, "realtime_start"]
            if not len(vins):
                rows.append({"cls": "no_alfred"}); continue
            first_v = vins.min()
            export = pd.Timestamp(r.export_time, unit="s")
            first = transformed(df, ref, first_v, how)
            latest = transformed(df, ref, export.normalize(), how)
            sched_et = pd.Timestamp(r.scheduled_time, unit="s").tz_localize("Europe/Athens").tz_convert("America/New_York")
            a = float(r.actual)
            if np.isnan(first):
                cls = "no_alfred"
            elif abs(a - first) <= tol:
                cls = "matches_first"
            elif not np.isnan(latest) and abs(a - latest) <= tol:
                cls = "matches_latest_only"
            else:
                cls = "matches_neither"
            rows.append({"cls": cls, "lag_days": (first_v - sched_et.tz_localize(None).normalize()).days,
                         "year": sched_et.year, "actual": a, "first": first, "latest": latest})
        t = pd.DataFrame(rows, columns=["cls", "lag_days", "year", "actual", "first", "latest"])
        res = {"series": series, "n": int(len(t)), "classes": t["cls"].value_counts().to_dict()}
        if "lag_days" in t:
            lag = t["lag_days"].dropna()
            res["first_vintage_minus_scheduled_days"] = lag.value_counts().sort_index().to_dict() if len(lag) else {}
            by = t.dropna(subset=["year"]).groupby("year")["cls"].apply(lambda s: round((s == "matches_first").mean(), 3))
            res["share_matches_first_by_year"] = {int(k): float(v) for k, v in by.items()}
            sample = t[t["cls"] == "matches_neither"].head(3)
            res["examples_neither"] = sample[["year", "actual", "first", "latest"]].to_dict("records")
        out[str(eid)] = res
    return out


def selftest():
    import tempfile
    d = Path(tempfile.mkdtemp())
    obs = [  # UNRATE for 2026-10: first published 2026-11-06 as 4.1, revised 2026-12-04 to 4.2
        {"realtime_start": "2026-11-06", "realtime_end": "2026-12-03", "date": "2026-10-01", "value": "4.1"},
        {"realtime_start": "2026-12-04", "realtime_end": "9999-12-31", "date": "2026-10-01", "value": "4.2"},
        {"realtime_start": "2026-10-03", "realtime_end": "9999-12-31", "date": "2026-09-01", "value": "4.0"}]
    for s in ("UNRATE", "ICSA", "PAYEMS", "RSAFS"):
        (d / f"{s}.json.gz").write_bytes(gzip.compress(json.dumps({"observations": obs}).encode()))
    sched = int(pd.Timestamp("2026-11-06 15:30").timestamp())   # server clock 15:30 = 08:30 ET
    period = int(pd.Timestamp("2026-10-01").timestamp())
    export = int(pd.Timestamp("2026-12-10").timestamp())
    mt5 = pd.DataFrame({"event_id": [840030015] * 3, "actual": [4.1, 4.2, 5.0], "period": period,
                        "scheduled_time": sched, "export_time": export})
    r = check(mt5, d)["840030015"]
    assert r["classes"] == {"matches_first": 1, "matches_latest_only": 1, "matches_neither": 1}, r
    assert r["first_vintage_minus_scheduled_days"] == {0: 3}, r
    df = load_alfred(d, "UNRATE")
    assert abs(transformed(df, pd.Timestamp("2026-10-01"), pd.Timestamp("2026-11-06"), "change") - 0.1) < 1e-9
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mt5", default=str(sorted(COMMON.glob("usd_calendar_values_v2_*.csv"))[-1]))
    ap.add_argument("--alfred", default="research_data/alfred_v1")
    a = ap.parse_args()
    mt5 = pd.read_csv(a.mt5)
    print(json.dumps({"mt5_file": Path(a.mt5).name, "results": check(mt5, Path(a.alfred))}, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
