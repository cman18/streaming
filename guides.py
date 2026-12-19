"""Guide management: configured sources, cached downloads, health checks, merge.

Sources and their priority live in epg-sources.json (list order = priority).
Every download is checked before it replaces the cached copy, so a failed,
empty, malformed or stale download never displaces the last known good guide,
and a cached guide that has since gone stale is excluded rather than trusted.
Standard library only.
"""
import gzip
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

import epg

USER_AGENT = "epg-refresh/1.0"
DEFAULTS = {
    "refresh_hours": 6,
    "health": {"min_future_hours": 12, "min_upcoming_fraction": 0.5},
    "limits": {"request_timeout": 30, "retries": 1, "per_source_seconds": 180, "total_seconds": 900},
}


def load_config(path):
    cfg = json.loads(Path(path).read_text())
    for k, v in DEFAULTS.items():
        cfg[k] = {**v, **cfg.get(k, {})} if isinstance(v, dict) else cfg.get(k, v)
    names = [s["name"] for s in cfg["sources"]]
    if len(names) != len(set(names)):
        raise ValueError("source names must be unique")
    return cfg


def selected(cfg, experimental=False):
    """Enabled sources in priority order; experimental ones only on request."""
    return [s for s in cfg["sources"]
            if s.get("enabled", True) and (experimental or not s.get("experimental"))]


def health(guide, now, rules):
    """'ok', 'empty' or 'stale', with the evidence. Dates come from programme
    start/stop times, never from file modification dates."""
    channels = len(guide.names)
    info = dict(channels=channels, programmes=guide.total,
                first=guide.first.isoformat() if guide.first else None,
                last=guide.last.isoformat() if guide.last else None,
                upcoming=len(guide.upcoming & set(guide.names)),
                placeholder=len(guide.placeholder))
    if not channels or not guide.total:
        return "empty", info
    if not guide.last or guide.last < now + timedelta(hours=rules["min_future_hours"]):
        return "stale", info
    if info["upcoming"] < rules["min_upcoming_fraction"] * channels:
        return "stale", info
    return "ok", info


def check(path, day, now, rules):
    """Parse and judge a guide file -> (status, info, Guide or None)."""
    try:
        guide = epg.read(str(path), day, now)
    except (ET.ParseError, OSError, EOFError, KeyError, ValueError) as exc:
        return "malformed", {"error": f"{type(exc).__name__}: {str(exc)[:120]}"}, None
    status, info = health(guide, now, rules)
    return status, info, guide


class Budget:
    """Shared wall-clock budget for all network work in one run."""

    def __init__(self, seconds):
        self.deadline = time.monotonic() + seconds

    def left(self):
        return self.deadline - time.monotonic()


def download(url, dest, meta, limits, budget):
    """Conditional GET into dest. -> ('fetched'|'not-modified', headers) or raises."""
    cap = min(limits["per_source_seconds"], budget.left())
    if cap <= 0:
        raise TimeoutError("network budget exhausted")
    headers = {"User-Agent": USER_AGENT}
    if meta.get("etag"):
        headers["If-None-Match"] = meta["etag"]
    if meta.get("last_modified"):
        headers["If-Modified-Since"] = meta["last_modified"]
    error = None
    for _ in range(1 + limits["retries"]):
        start = time.monotonic()
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=limits["request_timeout"]) as r, open(dest, "wb") as f:
                while chunk := r.read(1 << 16):
                    f.write(chunk)
                    if time.monotonic() - start > cap:
                        raise TimeoutError(f"source exceeded {cap:.0f}s")
                return "fetched", dict(r.headers)
        except urllib.error.HTTPError as exc:
            if exc.code == 304:
                return "not-modified", dict(exc.headers)
            error = exc
            if exc.code < 500:
                break          # 4xx will not improve on retry
        except TimeoutError:
            raise
        except (urllib.error.URLError, OSError) as exc:
            error = exc
    raise error


def refresh(source, cache, day, now, cfg, budget, network=True):
    """Bring one source's cache up to date and return its usable guide.

    -> dict(name, url, action, status, info, path, guide). `guide` is None when
    neither a fresh download nor the last known good copy is healthy.
    """
    cache = Path(cache)
    name = source["name"]
    path, meta_path = cache / f"{name}.xmltv", cache / f"{name}.meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    age = now - datetime.fromisoformat(meta["checked_at"]) if meta.get("checked_at") else None
    result = dict(name=name, url=source["url"], path=str(path))
    # Per-source overrides: short rolling guides need a shorter horizon and
    # a refresh interval inside that horizon.
    rules = {**cfg["health"], **source.get("health", {})}
    refresh_hours = source.get("refresh_hours", cfg["refresh_hours"])
    if not network:
        result["action"] = "cache only" if path.exists() else "no cache"
    elif path.exists() and age is not None and age < timedelta(hours=refresh_hours):
        result["action"] = f"cache fresh ({age.total_seconds() / 3600:.1f} h old)"
    else:
        cache.mkdir(parents=True, exist_ok=True)
        tmp = cache / f"{name}.download"
        try:
            outcome, headers = download(source["url"], tmp, meta if path.exists() else {}, cfg["limits"], budget)
            meta["checked_at"] = now.isoformat()
            if outcome == "not-modified":
                result["action"] = "not modified"
            else:
                status, info, guide = check(tmp, day, now, rules)
                if status == "ok":
                    os.replace(tmp, path)
                    meta.update(etag=headers.get("ETag"), last_modified=headers.get("Last-Modified"),
                                fetched_at=now.isoformat(), bytes=path.stat().st_size,
                                sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                    result.update(action="downloaded", status=status, info=info, guide=guide)
                else:
                    result["action"] = f"download rejected ({status}); kept last good"
            meta_path.write_text(json.dumps(meta, indent=1) + "\n")
        except Exception as exc:  # network failure must never stop the run
            result["action"] = f"download failed ({type(exc).__name__}: {str(exc)[:80]}); kept last good"
        finally:
            tmp.unlink(missing_ok=True)
    if "guide" not in result:
        if path.exists():
            status, info, guide = check(path, day, now, rules)
            result.update(status=status, info=info, guide=guide if status == "ok" else None)
        else:
            result.update(status="unavailable", info={}, guide=None)
    result["fetched_at"] = meta.get("fetched_at")
    return result


def merge(sources, wanted, out_path):
    """Write one XMLTV file holding only `wanted` channels.

    `sources` is [(name, path)] in priority order; `wanted` maps channel id ->
    the source name whose schedule was selected for it. Each channel appears
    once and takes its programmes from that one source only, so schedules are
    never interleaved; duplicate programmes (same channel and start) are
    dropped. Distinct ids are never merged, which keeps regional, country and
    time-shifted channels apart. Output is sorted and gzip-timestamp-free, so
    identical inputs give byte-identical output.
    """
    channels, programmes = {}, {}
    for name, path in sources:
        mine = {cid for cid, src in wanted.items() if src == name}
        if not mine:
            continue
        with open(path, "rb") as raw:
            data = gzip.GzipFile(fileobj=raw) if raw.peek(2)[:2] == b"\x1f\x8b" else raw
            for _, elem in ET.iterparse(data, events=("end",)):
                if elem.tag == "channel" and elem.get("id") in mine:
                    channels.setdefault(elem.get("id"), ET.tostring(elem, encoding="unicode").strip())
                elif elem.tag == "programme" and elem.get("channel") in mine:
                    k = (elem.get("channel"), elem.get("start", ""))
                    programmes.setdefault(k, ET.tostring(elem, encoding="unicode").strip())
                if elem.tag in ("channel", "programme"):
                    elem.clear()
    body = ['<?xml version="1.0" encoding="UTF-8"?>', '<tv generator-info-name="epg-refresh">']
    body += [channels[c] for c in sorted(channels)]
    body += [programmes[k] for k in sorted(programmes, key=lambda k: (k[0], epg.when(k[1]) or k[1]))]
    body.append("</tv>\n")
    tmp = Path(str(out_path) + ".tmp")
    with open(tmp, "wb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as gz:
        gz.write("\n".join(body).encode("utf-8"))
    os.replace(tmp, out_path)
    return len(channels), len(programmes)
