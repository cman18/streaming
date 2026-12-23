#!/bin/sh
# Research run. search/pipeline.py runs the search in an isolated git worktree and
# branch, dedupes what it finds, probes the streams and writes a report of proposed
# additions. Nothing in the live playlist changes.
# The search runs with the claude CLI, or with search/nvagent.py (a stdlib tool-calling
# agent over the NVIDIA endpoint) when the CLI is absent, rate-limited or prose-only.
# With no agent at all it copies the prompt bundle to the clipboard instead.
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
nvkey="${NVIDIA_API:-$(sed -n 's/.*nvapi-\([A-Za-z0-9_-]*\).*/nvapi-\1/p' "$root/.env" 2>/dev/null | head -1)}"
if command -v python3 >/dev/null 2>&1 && { command -v claude >/dev/null 2>&1 || [ -n "$nvkey" ]; }; then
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
echo "no search agent (no claude, no NVIDIA_API in .env) — copied bundle to clipboard instead (${minutes} min): prompt.md + channels/$channel.md"
