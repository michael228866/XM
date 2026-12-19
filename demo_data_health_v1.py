"""Demo environment health and data-quality check. Read-only; prints no trading result or performance.

    python -B demo_data_health_v1.py [--base D:/XM/數據] [--days 3]
    python -B demo_data_health_v1.py selftest

Checks
- processes: exactly one MT5 terminal, gemini.py, codex.py --paper and watchdog; watchdog restart-loop pauses.
- spread_*.csv (per-minute, from CalendarCaptureV1): duplicate minutes, gaps > 5 min inside trading hours
  (= disconnect intervals), and minute_server vs flush_utc consistent with the Europe/Athens server clock.
- usd_*.csv (calendar): unparsable rows, exact duplicates, revisions, and how late the first actual value was SEEN
  versus its scheduled time: > 10 min late = not captured live (terminal down); earlier than scheduled = clock error.
- event_ticks_*.csv: time order, duplicates, and ticks copied > 60 s after their time (recovered from broker
  history after a gap, not live) - reported separately, never relabelled as live.
- S4 v5: only the gate line of parallel_shadow_v1.py check.
Writes forward_reports/demo_data_health_v1/<utc stamp>.json and prints a short summary.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ATHENS = ZoneInfo("Europe/Athens")
COMMON = Path.home() / "AppData/Roaming/MetaQuotes/Terminal/Common/Files/calendar_capture_v1"


def server_to_utc(naive: datetime) -> datetime:
    return naive.replace(tzinfo=ATHENS).astimezone(timezone.utc)


def trading_minute(server: datetime) -> bool:
    """GOLD# server hours: Mon 01:05 .. Fri 23:50, daily pause 23:55-01:05 (margins keep the break out)."""
    wd, hm = server.weekday(), server.hour * 60 + server.minute
    if wd >= 5 or (wd == 0 and hm < 65) or (wd == 4 and hm > 23 * 60 + 50):
        return False
    return 65 <= hm <= 23 * 60 + 50


def read_csv(path: Path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        return list(csv.DictReader(f))


def check_spread(files):
    out = {"files": len(files), "rows": 0, "duplicate_minutes": 0, "bad_offset_rows": 0, "gaps": []}
    minutes = {}
    for p in files:
        for r in read_csv(p):
            out["rows"] += 1
            m = datetime.strptime(r["minute_server"], "%Y.%m.%d %H:%M")
            flush = datetime.strptime(r["flush_utc"], "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)
            if m in minutes:
                out["duplicate_minutes"] += 1
            minutes[m] = 1
            lag = (flush - server_to_utc(m)).total_seconds()  # flush happens 60..~185 s after the minute starts
            if not 0 <= lag <= 240:
                out["bad_offset_rows"] += 1
    ms = sorted(minutes)
    for a, b in zip(ms, ms[1:]):
        if (b - a) > timedelta(minutes=5):
            inside = [a + timedelta(minutes=k) for k in range(1, int((b - a).total_seconds() // 60))]
            missing = sum(trading_minute(x) for x in inside)
            if missing > 5:
                out["gaps"].append({"from_server": a.isoformat(), "to_server": b.isoformat(), "trading_minutes_missing": missing})
    out["first_minute_server"] = ms[0].isoformat() if ms else None
    out["last_minute_server"] = ms[-1].isoformat() if ms else None
    return out


def check_calendar(files, late_minutes=10):
    out = {"files": len(files), "rows": 0, "unparsable": 0, "exact_duplicates": 0, "revisions": 0,
           "actual_seen": 0, "actual_seen_late": [], "actual_seen_before_schedule": []}
    seen, first_actual, last_actual, first_capture = set(), {}, {}, None
    for p in files:
        for r in read_csv(p):
            out["rows"] += 1
            try:
                cap = datetime.strptime(r["capture_utc"], "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)
                sched = server_to_utc(datetime.strptime(r["scheduled_server"], "%Y.%m.%d %H:%M"))
                vid = r["value_id"]
            except (KeyError, ValueError, TypeError):
                out["unparsable"] += 1
                continue
            first_capture = cap if first_capture is None else min(first_capture, cap)
            key = tuple(r.get(k) for k in ("value_id", "capture_utc", "actual", "forecast", "previous", "revised_previous", "revision"))
            if key in seen:
                out["exact_duplicates"] += 1
            seen.add(key)
            if r.get("actual"):
                if vid in last_actual and last_actual[vid] != r["actual"]:
                    out["revisions"] += 1
                last_actual[vid] = r["actual"]
                if vid not in first_actual or cap < first_actual[vid][0]:
                    first_actual[vid] = (cap, sched, r.get("importance"), r.get("name"))
    for vid, (cap, sched, imp, name) in first_actual.items():
        if first_capture and sched < first_capture:
            continue  # released before capture started: cannot have been seen live, not counted either way
        out["actual_seen"] += 1
        delay = (cap - sched).total_seconds() / 60
        item = {"value_id": vid, "importance": imp, "scheduled_utc": sched.isoformat(), "first_seen_utc": cap.isoformat(),
                "delay_min": round(delay, 2)}
        if delay < -1:
            out["actual_seen_before_schedule"].append(item)
        elif delay > late_minutes:
            out["actual_seen_late"].append(item)
    return out


def check_ticks(files, live_lag_seconds=60):
    out = {"files": len(files), "rows": 0, "duplicates": 0, "out_of_order": 0, "recovered_not_live": 0}
    seen, prev = set(), None
    for p in files:
        for r in read_csv(p):
            out["rows"] += 1
            key = (r["time_msc_server"], r["bid"], r["ask"], r["flags"])
            if key in seen:
                out["duplicates"] += 1
                continue
            seen.add(key)
            t = int(r["time_msc_server"])
            if prev is not None and t < prev:
                out["out_of_order"] += 1
            prev = t
            tick_utc = server_to_utc(datetime.fromtimestamp(t / 1000, tz=timezone.utc).replace(tzinfo=None))
            copied = datetime.strptime(r["copied_utc"], "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)
            if (copied - tick_utc).total_seconds() > live_lag_seconds:
                out["recovered_not_live"] += 1
    return out


def check_processes(base: Path):
    ps = ("Get-CimInstance Win32_Process | Select ProcessId,Name,ExecutablePath,CommandLine | ConvertTo-Json -Compress")
    try:
        rows = json.loads(subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True,
                                         text=True, timeout=60).stdout or "[]")
    except (subprocess.SubprocessError, json.JSONDecodeError) as exc:
        return {"error": str(exc)}
    cmd = lambda r: (r.get("CommandLine") or "")
    count = {
        "terminal": sum(1 for r in rows if (r.get("Name") or "").lower() == "terminal64.exe"),
        "gemini": sum(1 for r in rows if "python" in (r.get("Name") or "").lower() and "gemini.py" in cmd(r)),
        "codex_paper": sum(1 for r in rows if "python" in (r.get("Name") or "").lower() and "codex.py" in cmd(r)),
        "watchdog": sum(1 for r in rows if "gemini_watchdog_v1" in cmd(r) and "powershell" in (r.get("Name") or "").lower()),
    }
    log = base / "runtime_logs" / "gemini_watchdog.log"
    lines = log.read_text(encoding="utf-8-sig", errors="replace").splitlines() if log.exists() else []
    since = datetime.now() - timedelta(days=1)
    recent = [l for l in lines if l[1:20] >= since.strftime("%Y-%m-%d %H:%M:%S")]
    return {"count": count, "ok": all(v == 1 for v in count.values()),
            "watchdog_restarts_24h": sum("] restart:" in l for l in recent),
            "watchdog_loop_pauses_24h": sum("restart loop suspected" in l for l in recent)}


def check_s4(base: Path):
    try:
        r = subprocess.run([str(base / ".venv/Scripts/python.exe"), "-B", "parallel_shadow_v1.py", "check"], cwd=base,
                           capture_output=True, text=True, timeout=300, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    except subprocess.SubprocessError as exc:
        return {"gates": f"error: {exc}"}
    gate = [l for l in (r.stdout + r.stderr).splitlines() if "gates" in l.lower()]
    return {"gates": gate[-1][:200] if gate else f"no gate line (exit {r.returncode})"}


def recent(pattern: str, days: int):
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y%m%d")
    return sorted(p for p in COMMON.glob(pattern) if p.stem[-8:] >= cutoff)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="D:/XM/數據")
    ap.add_argument("--days", type=int, default=3)
    a = ap.parse_args(argv)
    base = Path(a.base)
    report = {"checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "processes": check_processes(base),
              "spread": check_spread(recent("spread_*.csv", a.days)),
              "calendar": check_calendar(recent("usd_*.csv", a.days)),
              "event_ticks": check_ticks(recent("event_ticks_*.csv", a.days)),
              "s4_v5": check_s4(base)}
    out = base / "forward_reports" / "demo_data_health_v1"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    p, s, c, t = report["processes"], report["spread"], report["calendar"], report["event_ticks"]
    print(f"processes ok={p.get('ok')} {p.get('count')} watchdog restarts 24h={p.get('watchdog_restarts_24h')} loop pauses={p.get('watchdog_loop_pauses_24h')}")
    print(f"spread rows={s['rows']} dup={s['duplicate_minutes']} bad_offset={s['bad_offset_rows']} gaps={len(s['gaps'])} last={s['last_minute_server']}")
    print(f"calendar rows={c['rows']} unparsable={c['unparsable']} dup={c['exact_duplicates']} revisions={c['revisions']} "
          f"actual_seen={c['actual_seen']} late={len(c['actual_seen_late'])} before_schedule={len(c['actual_seen_before_schedule'])}")
    print(f"event_ticks rows={t['rows']} dup={t['duplicates']} out_of_order={t['out_of_order']} recovered_not_live={t['recovered_not_live']}")
    print(f"s4_v5 {report['s4_v5']['gates']}")


def selftest():
    import tempfile
    d = Path(tempfile.mkdtemp())
    # Winter (UTC+2). Monday 2026-12-21 10:00-10:09 server with 10:04-10:05 missing -> no gap (<=5); then a 20-min gap.
    rows = ["minute_server,flush_utc,ticks,spread_min_pts,spread_mean_pts,spread_max_pts,bid_last,ask_last"]
    for mi in list(range(0, 4)) + list(range(6, 10)) + list(range(30, 32)):
        m = datetime(2026, 12, 21, 10, 0) + timedelta(minutes=mi)
        rows.append(f"{m:%Y.%m.%d %H:%M},{m - timedelta(hours=2) + timedelta(seconds=61):%Y.%m.%d %H:%M:%S},5,20,21,25,1,1")
    rows.append(rows[1])  # duplicate minute
    bad = datetime(2026, 12, 21, 11, 0)
    rows.append(f"{bad:%Y.%m.%d %H:%M},{bad - timedelta(hours=3):%Y.%m.%d %H:%M:%S},5,20,21,25,1,1")  # wrong offset
    (d / "spread_GOLD#_20261221.csv").write_text("\n".join(rows), encoding="utf-8")
    s = check_spread([d / "spread_GOLD#_20261221.csv"])
    assert s["duplicate_minutes"] == 1 and s["bad_offset_rows"] == 1, s
    assert len(s["gaps"]) == 2 and s["gaps"][0]["trading_minutes_missing"] == 20, s  # 10:09->10:30 and 10:31->11:00
    assert not trading_minute(datetime(2026, 12, 21, 0, 30)) and not trading_minute(datetime(2026, 12, 19, 12))

    h = "capture_utc,capture_server,value_id,event_id,importance,scheduled_server,period,revision,actual,forecast,previous,revised_previous,impact_type,name"
    cal = [h,
           "2026.12.21 13:00:00,2026.12.21 15:00:00,1,9,3,2026.12.21 15:30,2026.11.01,0,,1.0,0.9,,0,A",   # forecast first
           "2026.12.21 13:30:20,2026.12.21 15:30:20,1,9,3,2026.12.21 15:30,2026.11.01,0,1.2,1.0,0.9,,1,A",  # live, 20 s
           "2026.12.21 13:30:20,2026.12.21 15:30:20,1,9,3,2026.12.21 15:30,2026.11.01,0,1.2,1.0,0.9,,1,A",  # duplicate
           "2026.12.21 15:00:00,2026.12.21 17:00:00,1,9,3,2026.12.21 15:30,2026.11.01,1,1.3,1.0,0.9,,1,A",  # revision
           "2026.12.21 14:00:00,2026.12.21 16:00:00,2,8,2,2026.12.21 15:30,2026.11.01,0,5,4,3,,1,B",       # 30 min late
           "2026.12.21 13:20:00,2026.12.21 15:20:00,3,7,2,2026.12.21 15:30,2026.11.01,0,5,4,3,,1,C",       # before schedule
           "bad,row"]
    (d / "usd_20261221.csv").write_text("\n".join(cal), encoding="utf-8")
    c = check_calendar([d / "usd_20261221.csv"])
    assert c["exact_duplicates"] == 1 and c["revisions"] == 1 and c["unparsable"] == 1, c
    assert c["actual_seen"] == 3 and len(c["actual_seen_late"]) == 1 and len(c["actual_seen_before_schedule"]) == 1, c

    t0 = int(datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc).timestamp() * 1000)  # 15:00 server = 13:00 UTC
    ticks = ["time_msc_server,bid,ask,flags,copied_utc",
             f"{t0},1,2,6,2026.12.21 13:00:03",
             f"{t0},1,2,6,2026.12.21 13:00:03",          # duplicate
             f"{t0 + 1000},1,2,6,2026.12.21 13:10:00",   # copied 10 min later -> recovered
             f"{t0 - 5000},1,2,6,2026.12.21 13:10:00"]   # out of order and recovered
    (d / "event_ticks_GOLD#_20261221.csv").write_text("\n".join(ticks), encoding="utf-8")
    t = check_ticks([d / "event_ticks_GOLD#_20261221.csv"])
    assert t == {"files": 1, "rows": 4, "duplicates": 1, "out_of_order": 1, "recovered_not_live": 2}, t
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
