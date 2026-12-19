#!/bin/sh
# Install (or with --uninstall, remove) a per-user launchd job that runs
# scheduled-refresh.sh at 00:17, 06:17, 12:17 and 18:17 local time.
# Run it from the checkout the job should use; that path is written into the job.
# A run missed while the Mac is asleep or off runs once at the next wake.
set -eu
LABEL=local.streaming.epg-refresh
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
EPG_DIR=$(cd "$(dirname "$0")" && pwd)
DOMAIN="gui/$(id -u)"

if [ "${1:-}" = "--uninstall" ]; then
    launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
    rm -f "$PLIST"
    echo "removed $LABEL"
    exit 0
fi

PY=$(command -v python3)
mkdir -p "$HOME/Library/LaunchAgents" "$EPG_DIR/.epg-cache"
slot() { printf '    <dict><key>Hour</key><integer>%s</integer><key>Minute</key><integer>17</integer></dict>\n' "$1"; }
cat > "$PLIST" <<PLISTEOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/sh</string><string>$EPG_DIR/scheduled-refresh.sh</string></array>
  <key>EnvironmentVariables</key>
  <dict><key>EPG_PYTHON</key><string>$PY</string></dict>
  <key>StartCalendarInterval</key>
  <array>
$(slot 0)
$(slot 6)
$(slot 12)
$(slot 18)
  </array>
  <key>ProcessType</key><string>Background</string>
  <key>StandardErrorPath</key><string>$EPG_DIR/.epg-cache/launchd.err</string>
</dict>
</plist>
PLISTEOF
plutil -lint "$PLIST" >/dev/null
launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
launchctl bootstrap "$DOMAIN" "$PLIST"
echo "installed $LABEL: $EPG_DIR/scheduled-refresh.sh at 00:17 06:17 12:17 18:17 ($(date +%Z)), python $PY"
