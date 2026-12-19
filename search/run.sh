#!/bin/sh
# Bundle a research prompt with a channel selection file and copy it to the
# clipboard (falls back to printing when pbcopy is unavailable).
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
# Write this run's time budget into the prompt (swaps the default number in).
sed "s/\*\*BUDGET:\*\* [0-9][0-9]* minutes/**BUDGET:** ${minutes} minutes/" "$out" > "$out.budget"
mv "$out.budget" "$out"
if command -v pbcopy >/dev/null 2>&1; then
  pbcopy < "$out"
  echo "Copied to clipboard: prompt.md (${minutes} min) + channels/$channel.md"
else
  cat "$out"
fi
rm -f "$out"
