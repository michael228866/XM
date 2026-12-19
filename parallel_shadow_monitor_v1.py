"""Data-health monitor for the parallel shadow forward window (GOLD_S4_PROTOCOL_V5 §4 class ①). MONITORING ONLY:
it never computes a strategy result, never calls order_send and never changes gemini.py or a model.

Each `daily` call:
  1. runs `parallel_shadow_v1.py check` in a subprocess (frozen files unchanged, approval valid). A subprocess because
     the freeze list is built from the modules loaded in the process, and this file must not appear in it;
  2. probes MT5 read-only (retries on failure): server clock offset from the last tick vs Europe/Athens, and the age of
     the newest M1 bar while the market should be open;
  3. when the last successful snapshot is 7+ days old (or none exists), runs `parallel_shadow_v1.py snapshot`, which is
     cumulative from 60 days before the window start up to now, so a missed week (disconnect, PC off) is caught up by
     the next call; then records rows and M1 gaps per snapshot;
  4. appends one line to health_log.jsonl and exits 0 (healthy) or 1 (needs attention).

    .venv\\Scripts\\python.exe -B parallel_shadow_monitor_v1.py daily | status | selftest
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "forward_reports" / "parallel_shadow_v1_monitor"
LOG = OUT / "health_log.jsonl"
LOCK = OUT / "monitor.lock"
SERVER_TZ = "Europe/Athens"
SNAPSHOT_EVERY = pd.Timedelta(days=7)
STALE_LOCK = pd.Timedelta(hours=6)
MAX_BAR_AGE = pd.Timedelta(minutes=10)
GAP_REPORT = pd.Timedelta(minutes=15)


def server_now():
    return pd.Timestamp.now(tz="UTC").tz_convert(SERVER_TZ).tz_localize(None)


def market_should_be_open(t):
    """Server wall time inside Mon-Fri 02:00-22:00, well clear of the daily break and the weekend close."""
    return t.dayofweek < 5 and 2 <= t.hour < 22


def expected_offset_hours(utc_now):
    return int(pd.Timestamp(utc_now).tz_convert(SERVER_TZ).utcoffset().total_seconds() // 3600)


def offset_from_tick(tick_epoch, utc_now):
    """MT5 stores server wall time as epoch seconds; the difference to real UTC is the server offset (rounded)."""
    return round((tick_epoch - pd.Timestamp(utc_now).timestamp()) / 3600)


def m1_gaps(times):
    """Gaps > GAP_REPORT between consecutive M1 bars, except the weekend close (Friday evening -> Monday) and the daily
    break (23:5x -> 01:0x next day)."""
    t = pd.Series(sorted(pd.to_datetime(times)))
    d = t.diff()
    out = []
    for i in d[d > GAP_REPORT].index:
        a, b = t[i - 1], t[i]
        if a.dayofweek == 4 and b.dayofweek == 0 and (b - a) < pd.Timedelta(days=3, hours=6):
            continue
        if a.hour == 23 and b.hour == 1 and (b - a) <= pd.Timedelta(minutes=70):
            continue
        out.append([str(a), str(b), round((b - a).total_seconds() / 60)])
    return out


def last_success():
    if not LOG.exists():
        return None
    times = [json.loads(line).get("snapshot", {}).get("utc") for line in LOG.read_text(encoding="utf-8").splitlines()
             if line.strip() and json.loads(line).get("snapshot", {}).get("ok")]
    return pd.Timestamp(times[-1]) if times else None


def py(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "parallel_shadow_v1.py"), *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def probe_mt5(tries=3, wait=60):
    import MetaTrader5 as mt5
    for attempt in range(1, tries + 1):
        if mt5.initialize():
            try:
                tick = mt5.symbol_info_tick("GOLD#")
                last = mt5.copy_rates_from_pos("GOLD#", mt5.TIMEFRAME_M1, 1, 1)  # newest closed bar
                utc = pd.Timestamp.now(tz="UTC")
                if tick is None or last is None or len(last) == 0:
                    raise RuntimeError(f"query failed: {mt5.last_error()}")
                bar = pd.to_datetime(int(last[0]["time"]), unit="s")
                return {"ok": True, "attempts": attempt, "server_offset_h": offset_from_tick(tick.time, utc),
                        "expected_offset_h": expected_offset_hours(utc), "last_closed_m1": str(bar),
                        "bar_age_min": round((server_now() - bar).total_seconds() / 60, 1)}
            except RuntimeError as exc:
                error = str(exc)
            finally:
                mt5.shutdown()
        else:
            error = f"initialize failed: {mt5.last_error()}"
        if attempt < tries:
            time.sleep(wait)
    return {"ok": False, "attempts": tries, "error": error}


def snapshot_health(folder):
    man = json.loads((folder / "snapshot_manifest.json").read_text(encoding="utf-8"))
    m1 = pd.read_csv(folder / "GOLD#_M1_snapshot.csv", sep="\t", usecols=["<DATE>", "<TIME>"])
    times = pd.to_datetime(m1["<DATE>"] + " " + m1["<TIME>"], format="%Y.%m.%d %H:%M:%S")
    return {"rows": {k: v["rows"] for k, v in man["files"].items()}, "m1_first": str(times.min()),
            "m1_last": str(times.max()), "m1_gaps_over_15min": m1_gaps(times),
            "sha256": {k: v["sha256"] for k, v in man["files"].items()}}


def acquire_lock():
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        age = pd.Timestamp.now(tz="UTC") - pd.Timestamp(LOCK.stat().st_mtime, unit="s", tz="UTC")
        if age < STALE_LOCK:
            raise SystemExit(f"another monitor run holds {LOCK} ({age} old)")
        LOCK.unlink()
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)


def daily():
    acquire_lock()
    try:
        utc = datetime.now(timezone.utc)
        rec = {"utc": utc.isoformat(), "server": str(server_now()), "problems": []}
        gate = py("check")
        rec["gates"] = {"ok": gate.returncode == 0, "out": (gate.stdout + gate.stderr).strip()[-400:]}
        if not rec["gates"]["ok"]:
            rec["problems"].append("gates: frozen files or approval no longer valid")
        rec["mt5"] = probe_mt5()
        m = rec["mt5"]
        if not m["ok"]:
            rec["problems"].append("mt5 unreachable (next run retries; snapshots are cumulative)")
        else:
            if m["server_offset_h"] != m["expected_offset_h"] and market_should_be_open(server_now()):
                rec["problems"].append(f"server offset {m['server_offset_h']}h != Europe/Athens {m['expected_offset_h']}h "
                                       "(GOLD_S4_PROTOCOL_V5 §7: record before any result)")
            if market_should_be_open(server_now()) and pd.Timedelta(minutes=m["bar_age_min"]) > MAX_BAR_AGE:
                rec["problems"].append(f"newest closed M1 bar is {m['bar_age_min']} min old")
        last = last_success()
        if rec["gates"]["ok"] and m["ok"] and (last is None or pd.Timestamp(utc) - last >= SNAPSHOT_EVERY):
            folder = OUT / ("snapshot_" + utc.strftime("%Y%m%dT%H%M%SZ"))
            snap = py("snapshot", "--out", str(folder))
            rec["snapshot"] = {"ok": snap.returncode == 0, "utc": utc.isoformat(), "dir": folder.name}
            if snap.returncode == 0:
                rec["snapshot"].update(snapshot_health(folder))
            else:
                rec["snapshot"]["error"] = (snap.stdout + snap.stderr).strip()[-400:]
                rec["problems"].append("snapshot failed (next run retries)")
        elif last is not None:
            rec["last_snapshot_utc"] = str(last)
            if pd.Timestamp(utc) - last > SNAPSHOT_EVERY + pd.Timedelta(days=2):
                rec["problems"].append(f"last successful snapshot {last} is overdue")
        rec["healthy"] = not rec["problems"]
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(json.dumps({k: rec[k] for k in ("utc", "healthy", "problems")}, ensure_ascii=False))
        return 0 if rec["healthy"] else 1
    finally:
        LOCK.unlink(missing_ok=True)


def status():
    if not LOG.exists():
        print("no monitor runs yet")
        return 1
    rows = [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines() if line.strip()]
    last = rows[-1]
    print(json.dumps({"runs": len(rows), "last_run_utc": last["utc"], "last_healthy": last["healthy"],
                      "last_problems": last["problems"], "last_snapshot_utc": str(last_success())}, ensure_ascii=False))
    return 0 if last["healthy"] else 1


def selftest():
    assert market_should_be_open(pd.Timestamp("2026-12-22 10:00")) and not market_should_be_open(pd.Timestamp("2026-12-26 10:00"))
    assert expected_offset_hours(pd.Timestamp("2026-12-22 10:00", tz="UTC")) == 2
    assert expected_offset_hours(pd.Timestamp("2027-04-01 10:00", tz="UTC")) == 3
    utc = pd.Timestamp("2026-12-22 10:00", tz="UTC")
    assert offset_from_tick(utc.timestamp() + 2 * 3600 - 5, utc) == 2  # a 5 s old tick still reads 2 h
    t = list(pd.date_range("2026-12-24 23:40", "2026-12-24 23:55", freq="min")) + \
        list(pd.date_range("2026-12-28 01:00", "2026-12-28 01:05", freq="min"))  # Thursday -> Monday: not a weekend close
    assert len(m1_gaps(t)) == 1
    t = list(pd.date_range("2026-12-25 23:40", "2026-12-25 23:55", freq="min")) + \
        list(pd.date_range("2026-12-28 01:00", "2026-12-28 01:05", freq="min"))  # Friday -> Monday
    assert m1_gaps(t) == []
    t = list(pd.date_range("2026-12-22 10:00", "2026-12-22 10:05", freq="min")) + [pd.Timestamp("2026-12-22 10:30")]
    assert m1_gaps(t) == [["2026-12-22 10:05:00", "2026-12-22 10:30:00", 25]]
    assert m1_gaps([pd.Timestamp("2026-12-22 23:58"), pd.Timestamp("2026-12-23 01:00")]) == []  # daily break
    src = Path(__file__).read_text(encoding="utf-8")
    assert "import parallel_shadow_v1" not in src.replace('"import parallel_shadow_v1"', "")  # stays out of the freeze list
    print("selftest OK")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    sys.exit({"daily": daily, "status": status, "selftest": selftest}[cmd]())
