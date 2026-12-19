#!/bin/sh
# Bundle a research prompt with a channel selection file and copy it to the
# clipboard (falls back to printing when pbcopy is unavailable).
#
# Usage: ./search/run.sh [channel01|channel02|...]
#        (default: channel01)
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
channel="${1:-channel01}"
chfile="$root/search/channels/$channel.md"
if [ ! -f "$chfile" ]; then
  echo "No such channel selection: $channel (expected $chfile)" >&2
  exit 1
fi
out="/tmp/search-prompt-$$.md"
{
  cat "$root/search/prompt.md"
  echo
  echo '---'
  echo
  cat "$chfile"
} > "$out"
if command -v pbcopy >/dev/null 2>&1; then
  pbcopy < "$out"
  echo "Copied to clipboard: prompt.md + channels/$channel.md"
else
  cat "$out"
fi
rm -f "$out"
