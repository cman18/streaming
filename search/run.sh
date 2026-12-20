#!/bin/sh
# Research run. With the claude CLI it runs search/pipeline.py: an isolated git
# worktree and branch, a path-limited search, dedupe, a stream probe, and a
# report of proposed additions. Nothing in the live playlist changes.
# Without claude it copies the prompt bundle to the clipboard instead.
#
# Usage: ./search/run.sh [channel01|channel02|...] [minutes]
#        (default: channel01, 15 minutes)
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
channel="${1:-channel01}"
minutes="${2:-15}"
case "$minutes" in
  '' | *[!0-9]* | 0)
    echo "Minutes must be a positive number, got: ${minutes:-<empty>}" >&2
    exit 1
    ;;
esac
if command -v claude >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1; then
  exec python3 "$root/search/pipeline.py" run "$channel" "$minutes"
fi
chfile="$root/search/channels/$channel.md"
if [ ! -f "$chfile" ]; then
  echo "No such channel selection: $channel (expected $chfile)" >&2
  exit 1
fi
out="/tmp/search-prompt-$$.md"
{ cat "$root/search/prompt.md"; printf '\n---\n\n'; cat "$chfile"; } |
  sed "s/\*\*BUDGET:\*\* [0-9][0-9]* minutes/**BUDGET:** ${minutes} minutes/" > "$out"
pbcopy < "$out"
rm -f "$out"
echo "claude CLI or python3 not found — copied bundle to clipboard instead (${minutes} min): prompt.md + channels/$channel.md"
