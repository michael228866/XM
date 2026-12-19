#!/bin/sh
# O-050 items 1-3: rerun the archived V2 report and V3 diagnosis (their own archived sources, unchanged) on the same
# inputs, with deal_time converted from the broker server clock (Europe/Athens) to true UTC. Outputs: v2_corrected/,
# v3_corrected/. The conversion is in convert_deals() below; nothing else differs from the archived reproduce_argv.
set -e
V=forward_reports/20261029_forward_edge_diagnosis_v3; W=${1:?work dir}; PY="$(pwd)/.venv/Scripts/python.exe"
mkdir -p "$W"; cp -r $V/v2 "$W/v2fix"; cp -r $V/source $V/evidence "$W/"; rm -rf "$W/v2fix/reproduced"
"$PY" - "$W/v2fix/inputs/deals_000.csv" <<'PYEOF'
import sys, pandas as pd
p = sys.argv[1]; d = pd.read_csv(p, dtype=str)
t = pd.to_datetime(d["deal_time"].str.replace(r"\+00:00$", "", regex=True))
d["deal_time"] = (t.dt.tz_localize("Europe/Athens", ambiguous=True, nonexistent="shift_forward").dt.tz_convert("UTC")
                  .dt.strftime("%Y-%m-%dT%H:%M:%S+00:00"))
d.to_csv(p, index=False)
PYEOF
(cd "$W/v2fix" && "$PY" -B source/forward_test_report_v2.py --deals inputs/deals_000.csv --signals inputs/signals_000.csv \
  --start 2026-06-08T00:00:00Z --end 2026-10-27T00:00:00Z --output out --recorded-start 2026-05-15T00:00:00 --recorded-end 2026-06-06T00:00:00)
echo "then: source/forward_edge_diagnosis_v3.py --v2-dir v2fix/out with the archived --retained-evidence arguments (manifest.json reproduce_argv)"
