"""Fetch every ALFRED vintage of the US release series used by H-003 / H-010 (first-release actual values and
revision history). Needs a free FRED API key in the environment variable FRED_API_KEY (the keyless graph
download endpoints did not answer from this host on 2026-12-20; the API answers 400 'api_key is not set').

    python -B alfred_fetch_v1.py [--out research_data/alfred_v1]
    python -B alfred_fetch_v1.py selftest

ALFRED vintages are dates only (no time of day). The release minute comes from the MT5 calendar capture, and the
consensus forecast exists only there (captured forward); ALFRED supplies the actual value as first published and
its later revisions, to cross-check the MT5 'actual' and to reconstruct what was known on each date.
Writes <series>.json.gz (raw API response) and manifest.json (sha256, URL without the key, retrieved_utc).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.stlouisfed.org/fred/series/observations"
KEY_FILE = Path.home() / ".config" / "fred_api_key.txt"  # fallback when the environment variable is not set
# MT5 calendar events these map to (USD): nonfarm payrolls, unemployment rate, CPI, core CPI, core PCE,
# retail sales, initial jobless claims, real GDP.
SERIES = ["PAYEMS", "UNRATE", "CPIAUCSL", "CPILFESL", "PCEPILFE", "RSAFS", "ICSA", "GDPC1"]


def url_for(series: str, key: str | None) -> str:
    q = {"series_id": series, "realtime_start": "1776-07-04", "realtime_end": "9999-12-31", "file_type": "json"}
    if key:
        q["api_key"] = key
    return API + "?" + urllib.parse.urlencode(q)


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=60) as r:
        return r.read()


def fetch(out: Path, key: str, fetcher=get):
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"source": "ALFRED (FRED API, all vintages)", "series": {}}
    for s in SERIES:
        body = fetcher(url_for(s, key))
        data = json.loads(body)
        obs = data.get("observations")
        if not obs:
            raise ValueError(f"{s}: no observations in response")
        (out / f"{s}.json.gz").write_bytes(gzip.compress(body, mtime=0))
        manifest["series"][s] = {"url_without_key": url_for(s, None), "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                 "rows": len(obs), "sha256_raw": hashlib.sha256(body).hexdigest(),
                                 "first_vintage": min(o["realtime_start"] for o in obs),
                                 "last_vintage": max(o["realtime_start"] for o in obs)}
        time.sleep(0.6)  # API limit 120 requests/minute
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def first_release(obs: list[dict]) -> dict[str, tuple[str, str]]:
    """date -> (value, vintage date) as first published: the observation row with the earliest realtime_start."""
    best = {}
    for o in obs:
        if o["value"] != "." and (o["date"] not in best or o["realtime_start"] < best[o["date"]][1]):
            best[o["date"]] = (o["value"], o["realtime_start"])
    return best


def selftest():
    import tempfile
    fake = {"observations": [
        {"realtime_start": "2026-11-06", "realtime_end": "2026-12-04", "date": "2026-10-01", "value": "100"},
        {"realtime_start": "2026-12-05", "realtime_end": "9999-12-31", "date": "2026-10-01", "value": "98"},
        {"realtime_start": "2026-12-05", "realtime_end": "9999-12-31", "date": "2026-11-01", "value": "."}]}
    calls = []
    out = Path(tempfile.mkdtemp())
    m = fetch(out, "KEY", fetcher=lambda u: calls.append(u) or json.dumps(fake).encode())
    assert len(calls) == len(SERIES) and all("api_key=KEY" in u for u in calls)
    assert "api_key" not in json.dumps(m) and m["series"]["PAYEMS"]["rows"] == 3
    assert json.loads(gzip.decompress((out / "PAYEMS.json.gz").read_bytes())) == fake
    assert first_release(fake["observations"]) == {"2026-10-01": ("100", "2026-11-06")}  # revision 98 kept out, '.' skipped
    try:
        fetch(out, "KEY", fetcher=lambda u: b'{"observations": []}')
        raise AssertionError("empty response accepted")
    except ValueError:
        pass
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="research_data/alfred_v1")
    a = ap.parse_args()
    key = os.environ.get("FRED_API_KEY") or (KEY_FILE.read_text(encoding="utf-8-sig").strip() if KEY_FILE.exists() else "")
    if not key:
        sys.exit(f"No FRED key: set FRED_API_KEY or put the key alone in {KEY_FILE} (outside the repo, never committed)")
    m = fetch(Path(a.out), key)
    for s, v in m["series"].items():
        print(s, v["rows"], v["first_vintage"], v["last_vintage"])


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
