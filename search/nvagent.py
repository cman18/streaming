#!/usr/bin/env python3
"""Search agent: the contract the `claude` CLI runs, over NVIDIA's OpenAI-compatible API.

    python3 search/nvagent.py [channel] [minutes]        # standalone; default channel01, 15

pipeline.py calls `run()` when `claude` is missing, rate-limited or answers in prose.
Five tools and no other way to reach the network: `web_search` (Bing, GitHub as
fallback), `web_fetch`, `web_write`, `web_ledger` and `web_done`. The ledger and the
staging playlist are written by the agent itself, so `probe()` downstream sees exactly
the same files as a claude run.
"""
import argparse
import json
import sys
import time
import urllib.parse
from datetime import date
from pathlib import Path

import nvllm
import searchback

ROOT = Path(__file__).resolve().parent.parent
LEDGER = "search/searched-sources.md"
MAX_RESULT_CHARS = 4000       # a tool result longer than this is clipped before it reaches the model
NARRATE = {                   # verbs, one line per step, matching stream-progress.py
    "web_search": "searching",
    "web_fetch": "fetching",
    "web_write": "staging",
    "web_ledger": "logging",
}
TOOLS = [
    {"type": "function", "function": {
        "name": "web_search",
        "description": ("Search the web for stream lists, playlists and channel pages. Returns titles, "
                        "urls and snippets. Long queries are cut to a handful of terms."),
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "What to look for, e.g. 'usa network east live m3u8'."},
        }, "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "web_fetch",
        "description": ("Fetch one url: a page as text, or a .m3u/.m3u8 playlist as given. Use this on every "
                        "candidate url before staging it. Counts against the fetch budget."),
        "parameters": {"type": "object", "properties": {
            "url": {"type": "string", "description": "Absolute http(s) url."},
        }, "required": ["url"]}}},
    {"type": "function", "function": {
        "name": "web_write",
        "description": ("Write a file under search/ — the staging playlist, or a note. Overwrites. "
                        "Path must start with search/."),
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string", "description": "Path relative to the repo root."},
            "content": {"type": "string", "description": "Full file content."},
        }, "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "web_ledger",
        "description": ("Append one row to search/searched-sources.md for a source consulted in this run "
                        "(only if it is not already listed)."),
        "parameters": {"type": "object", "properties": {
            "url": {"type": "string", "description": "Source host or url."},
            "note": {"type": "string", "description": "What it provided."},
            "status": {"type": "string", "description": "e.g. Exhausted, Open: still hunting X, Applied."},
        }, "required": ["url", "note"]}}},
    {"type": "function", "function": {
        "name": "web_done",
        "description": ("Stop searching and report. Call this once the staging playlist is written, "
                        "or when you are certain no more feeds are out there."),
        "parameters": {"type": "object", "properties": {
            "summary": {"type": "string", "description": "One line: what was staged, or why nothing was found."},
        }, "required": ["summary"]}}},
]

SYSTEM = ("You are an IPTV channel researcher working inside the streaming repo. You find live "
          "stream URLs for one channel, then stage them. You have four tools and no other way to "
          "reach the network: use web_search to find lists, web_fetch to read one url, web_write to "
          "save the staging playlist under search/, and web_ledger to record a source you have "
          "consulted. Never answer in prose alone — act, one or several tool calls per turn. When "
          "the staging file is written and every fetch budget is spent, call web_done.")
NUDGE = ("No tool call in that turn. Pick one now: search, fetch, write the staging playlist, "
         "or web_done. Prose is not progress.")


def _say(verb, detail):
    print("  %s %s" % (verb, detail[:110]), flush=True)


def _clip(text):
    return text if len(text) <= MAX_RESULT_CHARS else text[:MAX_RESULT_CHARS] + "\n[... clipped]"


def log_source(wt, url, note, status="Exhausted"):
    """Append a ledger row unless this source is already listed. Returns whether it was written."""
    path = wt / LEDGER
    text = path.read_text() if path.exists() else ""
    host = urllib.parse.urlsplit(url).netloc.lower()
    if url in text or (host and host in text):
        return False
    with path.open("a") as fh:
        fh.write("| %s | %s | %s | %s |\n" % (url, note.replace("|", "/"), date.today().isoformat(), status))
    return True


def execute(wt, name, arguments):
    """Run one tool call. Returns (result text, narration verb, narration detail)."""
    arguments = arguments if isinstance(arguments, dict) else {"_raw": str(arguments)}
    if name == "web_search":
        query = (arguments.get("query") or "").strip()
        if not query:
            return "web_search needs a query.", "", ""
        results = searchback.web_search(searchback.normalize_query(query))
        return searchback.format_results(results) or "no results for that query.", "searching", query
    if name == "web_fetch":
        url = (arguments.get("url") or "").strip()
        if not url:
            return "web_fetch needs a url.", "", ""
        try:
            body = searchback.fetch(url)
        except Exception as error:  # SSL, DNS, 403, timeout: all of these happen
            return "fetch failed: %s %s" % (type(error).__name__, error), "fetching", url
        return _clip(body) or "(empty response)", "fetching", url
    if name == "web_write":
        path = (arguments.get("path") or "").strip()
        content = arguments.get("content") or ""
        if not path.startswith("search/") or ".." in Path(path).parts:
            return "refused: %s is not under search/" % path, "staging", path
        target = wt / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        return "wrote %s (%d chars)" % (path, len(content)), "staging", path
    if name == "web_ledger":
        url = (arguments.get("url") or "").strip()
        note = (arguments.get("note") or "").strip() or "consulted"
        status = (arguments.get("status") or "").strip() or "Exhausted"
        written = log_source(wt, url, note, status)
        return (("logged %s" % url) if written else "already in the ledger: %s" % url), "logging", url
    if name == "web_done":
        return (arguments.get("summary") or "").strip() or "done", "staged", (arguments.get("summary") or "").strip()
    return "unknown tool %r" % name, "", ""


GRACE_MINUTES = 5           # spent after the budget, as the claude path allows
STOP_MARGIN_MINUTES = 3     # left in hand when a round stops, so it can still stage
FETCH_CAP_FLOOR = 20        # prompt.md's HARD STOP floor
MAX_NUDGES = 3              # prose-only turns before the run gives up


def _nudge_turn(assistant, result):
    """Append the assistant turn (with any tool calls) to the transcript."""
    message = {"role": "assistant", "content": result.text or None}
    if result.calls:
        message["tool_calls"] = [
            {"id": call["id"], "type": "function",
             "function": {"name": call["name"], "arguments": json.dumps(call["arguments"])}}
            for call in result.calls
        ]
    assistant.append(message)


def _report(reason, searches, fetches):
    """One line on stderr, then (status, searches) in the shape pipeline.run_search returns."""
    print("  %s — %d searches, %d fetches" % (reason, searches, fetches), flush=True)
    return "%s (%d searches, %d fetches)" % (reason, searches, fetches), searches


def run(wt, prompt, minutes, grace=GRACE_MINUTES, cap=None):
    """Agent loop. Returns (status, number of web searches made).

    The budgets in prompt.md are enforced here too, not just asked for: `cap` fetches or
    the margin before the deadline ends the run, so a round always leaves time to stage.
    """
    if not nvllm.available():
        return _report("failed: no NVIDIA_API key in .env", 0, 0)
    deadline = time.monotonic() + (minutes + grace) * 60
    stop_at = deadline - STOP_MARGIN_MINUTES * 60
    cap = cap if cap is not None else max(FETCH_CAP_FLOOR, int(2 * minutes))
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    searches = fetches = nudges = 0
    while True:
        left = stop_at - time.monotonic()
        if left <= 0:
            return _report("killed by the time budget", searches, fetches)
        try:
            result = nvllm.complete(messages, tools=TOOLS)
        except nvllm.LLMError as error:
            return _report("failed: %s" % error, searches, fetches)
        _nudge_turn(messages, result)
        if not result.calls:
            # A prose-only turn is a failure, not an answer: the tools are there and went unused.
            nudges += 1
            _say("prose", result.text or "(nothing)")
            if nudges > MAX_NUDGES:
                return _report("prose only after %d nudges" % MAX_NUDGES, searches, fetches)
            messages.append({"role": "user", "content": NUDGE})
            continue
        for call in result.calls:
            out, verb, detail = execute(wt, call["name"], call["arguments"])
            if verb:
                _say(verb, detail)
            if call["name"] == "web_search":
                searches += 1
            elif call["name"] == "web_fetch":
                fetches += 1
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": out[:MAX_RESULT_CHARS]})
            if call["name"] == "web_done":
                return _report("staged %s" % detail, searches, fetches)
            if fetches >= cap:
                return _report("fetch cap hit after %d fetches" % fetches, searches, fetches)
        if time.monotonic() >= stop_at:
            return _report("killed by the time budget", searches, fetches)


def _standalone_prompt(wt, channel):
    """What the pipeline would send: prompt.md + the channel brief + the run rules."""
    prompt = (wt / "search/prompt.md").read_text()
    chfile = (wt / ("search/channels/%s.md" % channel)).read_text()
    rules = ("**RUN RULES:** Write the staging playlist to `search/staging/%s.m3u` and append new "
             "sources to `search/searched-sources.md`. You may write under `search/` only. "
             "Start from an empty staging file: every feed must come from a web search or fetch "
             "in this run." % channel)
    return "%s\n\n---\n\n%s\n\n---\n\n%s\n" % (prompt, chfile, rules)


def main():
    parser = argparse.ArgumentParser(description="Run the NVIDIA tool-calling search agent.")
    parser.add_argument("channel", nargs="?", default="channel01")
    parser.add_argument("minutes", nargs="?", type=float, default=15)
    args = parser.parse_args()
    if not nvllm.available():
        print("no NVIDIA_API key: set it in the environment or in .env")
        return 1
    status, searches = run(ROOT, _standalone_prompt(ROOT, args.channel), args.minutes)
    print(status)
    return 0 if searches else 1


if __name__ == "__main__":
    sys.exit(main())