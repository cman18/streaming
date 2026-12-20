#!/usr/bin/env python3
"""Render a `claude -p --output-format stream-json` run as readable progress.

Reads the JSON event stream on stdin and prints one line per step as it
happens, so `search/run.sh` shows what the search is doing instead of going
silent until the final answer.

Usage (normally called by run.sh):
    claude -p ... --output-format stream-json --verbose | stream-progress.py
"""
import json
import sys

# Tools worth narrating, mapped to a verb. Anything else is skipped.
NARRATE = {
    "WebSearch": "search",
    "WebFetch": "fetch",
    "Write": "write",
    "Edit": "edit",
    "Read": "read",
    "Bash": "run",
}

MAX_FIELD = 110


def clip(text):
    """One line, trimmed to a readable width."""
    text = " ".join(str(text).split())
    return text if len(text) <= MAX_FIELD else text[: MAX_FIELD - 1] + "…"


def describe(name, tool_input):
    """A short human-readable description of a tool call.

    Returns None for internal CLI tools (ToolSearch, Task, …) that are not
    part of the research work and would only add noise.
    """
    verb = NARRATE.get(name)
    if verb is None:
        return None
    if not isinstance(tool_input, dict):
        return clip(verb)
    # The most specific field first, whatever the tool used.
    for key in ("query", "url", "file_path", "path", "command", "prompt"):
        if key in tool_input:
            return clip("%s %s" % (verb, tool_input[key]))
    return clip(verb)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue  # partial line or non-JSON noise

        kind = event.get("type")
        if kind == "assistant":
            for block in event.get("message", {}).get("content", []):
                btype = block.get("type")
                if btype == "tool_use":
                    description = describe(block.get("name", ""), block.get("input"))
                    if description:
                        print("  %s" % description)
                elif btype == "text" and block.get("text", "").strip():
                    print("  %s" % clip(block["text"]))
        elif kind == "user":
            for block in event.get("message", {}).get("content", []):
                if block.get("type") == "tool_result" and block.get("is_error"):
                    print("  ! step failed: %s" % clip(block.get("content")))
        elif kind == "result":
            if event.get("is_error") or event.get("subtype") != "success":
                print("\nSearch ended: %s" % event.get("subtype", "error"))
                if event.get("result"):
                    print(clip(event["result"]))
            else:
                print("\nSearch complete — %s turn(s)." % event.get("num_turns", "?"))
        sys.stdout.flush()


if __name__ == "__main__":
    main()