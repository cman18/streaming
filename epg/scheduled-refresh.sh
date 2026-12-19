#!/bin/sh
# Scheduled EPG refresh, run by launchd (see install-schedule.sh).
# Writes only epg/review/ and epg/.epg-cache/. It never touches the production
# playlist or epg/epg-mappings.json; deployment stays a manual, reviewed step.
# Overlapping runs are refused by epg_refresh.py's lock (exit 3). A failed or
# unhealthy download never replaces the last known good cached guide.
set -u
EPG_DIR=$(cd "$(dirname "$0")" && pwd)
LOG_DIR="$EPG_DIR/.epg-cache"
mkdir -p "$LOG_DIR"
PY=${EPG_PYTHON:-python3}
start=$(date '+%Y-%m-%d %H:%M:%S %Z')
out=$("$PY" "$EPG_DIR/epg_refresh.py" 2>&1)
code=$?
{ echo "== $start exit $code"; printf '%s\n' "$out"; } >> "$LOG_DIR/refresh.log"
if [ "$code" -ne 0 ]; then
    echo "$start exit $code: $(printf '%s\n' "$out" | tail -n 1)" >> "$LOG_DIR/failures.log"
fi
# Keep the run log bounded (about two months of six-hourly runs).
if [ "$(wc -l < "$LOG_DIR/refresh.log")" -gt 4000 ]; then
    tail -n 3000 "$LOG_DIR/refresh.log" > "$LOG_DIR/refresh.log.tmp" && mv "$LOG_DIR/refresh.log.tmp" "$LOG_DIR/refresh.log"
fi
exit "$code"
