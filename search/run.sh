#!/bin/sh
# Build the research prompt (prompt.md + channel selection file, with this
# run's time budget substituted in) and run the search with the claude CLI.
# Falls back to copying the bundle to the clipboard when claude is absent.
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
if command -v claude >/dev/null 2>&1; then
  echo "Running search for $channel with a ${minutes}-minute budget…"
  # stream-json + --verbose so each step is printed as it happens; without it
  # `claude -p` stays silent until the final answer.
  if command -v python3 >/dev/null 2>&1; then
    claude -p "$(cat "$out")" \
      --allowedTools "WebSearch,WebFetch,Read,Bash,Write,Edit" \
      --output-format stream-json --verbose \
      | python3 "$root/search/stream-progress.py"
  else
    # No python3 to render the stream: fall back to plain text output.
    claude -p "$(cat "$out")" --allowedTools "WebSearch,WebFetch,Read,Bash,Write,Edit"
  fi
else
  pbcopy < "$out"
  echo "claude CLI not found — copied bundle to clipboard instead (${minutes} min): prompt.md + channels/$channel.md"
fi
rm -f "$out"
