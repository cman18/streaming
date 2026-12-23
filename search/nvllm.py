#!/usr/bin/env python3
"""NVIDIA HTTP tool-calling client — the runtime for search when claude is out.

`search/run.sh` normally runs the claude CLI. That CLI is session limited: when
the limit is hit it exits 1 after a single turn with `error: rate_limit`, so a
run searches nothing and reports "0 found". These helpers talk to the
OpenAI-compatible NVIDIA endpoint instead, with the standard library only.

Two details are worth knowing:

* Streaming is the only reliable transport. Several hosted models raise
  RemoteDisconnected when the response is buffered, while `"stream": true`
  delivers bytes progressively.
* Streamed `tool_calls` deltas carry no `id` on the first fragment, so parallel
  calls are reassembled keyed on `index` and get synthesized ids here.

Usage:
    import nvllm
    result = nvllm.complete(messages, tools)   # Result(calls, text, model)
    for call in result.calls:                  # {"id", "name", "arguments": dict}
        ...
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / ".env"
BASE = "https://integrate.api.nvidia.com/v1"

# Tried in order; the first model that answers is used. glm-5.3-flash was the
# only model in the 33-model sweep that called tools reliably; nemotron is the
# fallback. A prose-only answer from qwen4-35b-a3b made it unusable here.
MODELS = ("z-ai/glm-5.3-flash", "nvidia/nemotron-3.5-lightning-30b-a3b")

RETRIES = 3
TIMEOUT = 180
KEY_RX = re.compile(r'NVIDIA_API\s*[:=]\s*"?(nvapi-[\w\-]+)')


class LLMError(Exception):
    """Every model in MODELS failed; the caller reports the run as failed."""


def api_key():
    """The NVIDIA key: environment first, then .env (which uses colon syntax)."""
    from_env = os.environ.get("NVIDIA_API")
    if from_env:
        return from_env
    if ENV.exists():
        match = KEY_RX.search(ENV.read_text())
        if match:
            return match.group(1)
    return None


def available():
    """True when the NVIDIA path can run at all."""
    return api_key() is not None


class Result:
    """One completed assistant turn."""

    def __init__(self, calls, text, model):
        self.calls = calls  # [{"id": str, "name": str, "arguments": dict}]
        self.text = text or ""
        self.model = model

    def __repr__(self):
        return "<Result %s %d call(s)>" % (self.model, len(self.calls))


def _parse_arguments(raw):
    raw = (raw or "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except ValueError:
        return {"_raw": raw}  # truncated JSON: hand the text back rather than lose it
    return parsed if isinstance(parsed, dict) else {"_raw": raw}


def _stream(model, messages, tools, max_tokens, timeout):
    """One streaming request. Returns (calls, text); raises on transport errors."""
    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "tools": tools or [],
            "stream": True,
            "max_tokens": max_tokens,
            "temperature": 0.2,
        }
    ).encode()
    request = urllib.request.Request(
        BASE + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key()},
    )
    text_parts = []
    # index -> {"id", "name", "arguments"}: fragments of one call arrive in order.
    slots = {}
    with urllib.request.urlopen(request, timeout=timeout) as response:
        for raw_line in response:
            line = raw_line.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[len("data:"):].strip()
            if payload == "[DONE]":
                break
            try:
                chunk = json.loads(payload)
            except ValueError:
                continue  # partial line
            choices = chunk.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            if delta.get("content"):
                text_parts.append(delta["content"])
            for call in delta.get("tool_calls") or []:
                slot = slots.setdefault(call.get("index", 0), {"id": None, "name": "", "arguments": ""})
                if call.get("id"):
                    slot["id"] = call["id"]
                function = call.get("function") or {}
                slot["name"] += function.get("name") or ""
                slot["arguments"] += function.get("arguments") or ""

    calls = []
    for position, slot in enumerate(slots.values()):
        if not slot["name"]:
            continue
        calls.append(
            {
                "id": slot["id"] or "call_%d_%s" % (position, model.replace("/", "-")),
                "name": slot["name"],
                "arguments": _parse_arguments(slot["arguments"]),
            }
        )
    return calls, "".join(text_parts)


def complete(messages, tools=None, max_tokens=1024, models=MODELS, timeout=TIMEOUT, retries=RETRIES):
    """Complete one turn, walking MODELS on failure. Raises LLMError if all fail."""
    if not api_key():
        raise LLMError("no NVIDIA_API key in .env")
    errors = []
    for model in models:
        for attempt in range(retries):
            try:
                calls, text = _stream(model, messages, tools, max_tokens, timeout)
                return Result(calls, text, model)
            except Exception as error:  # transport, HTTP status, JSON shape
                errors.append("%s: %s %s" % (model, type(error).__name__, error))
                if attempt + 1 < retries:
                    time.sleep(2 * (attempt + 1))
    raise LLMError("; ".join(errors))


if __name__ == "__main__":
    print("key:", "set" if available() else "missing")
    if available():
        result = complete(
            [{"role": "user", "content": "Call web_search once for: usa iptv m3u8"}],
            [
                {
                    "type": "function",
                    "function": {
                        "name": "web_search",
                        "description": "Search the web.",
                        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}},
                    },
                }
            ],
            max_tokens=128,
        )
        print(result, result.calls, repr(result.text[:120]))