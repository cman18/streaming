"""Coverage reporting for epg_refresh.py.

Two quantities are kept apart throughout:

  available  a selected guide has a titled programme for the channel on the
             review day. This says EPG data exists, nothing about accuracy.
  verified   playback validation (epg-validation.json) classed the channel's
             current target Confirmed / Likely / Inconclusive / Failed.
             Only Confirmed counts as verified programming accuracy.
"""
import re
from collections import Counter

CLASSES = ("Confirmed", "Likely", "Inconclusive", "Failed", "Unverified")
WEAK = ("prefix", "review", "ambiguous")


def provider(url):
    """Coarse stream provider from the URL host, for grouping unresolved ids."""
    host = url.split("/")[2].lower() if "://" in url else url.lower()
    for needle, label in (("pluto", "Pluto TV"), ("samsung", "Samsung TV Plus"), ("xumo", "Xumo"),
                          ("roku", "Roku"), ("rakuten", "Rakuten TV"), ("plex", "Plex"),
                          ("bozztv", "bozztv restream"), ("amagi", "Amagi (other FAST)"),
                          ("wurl", "Wurl (FAST)"), ("cloudfront", "CloudFront (direct)"),
                          ("akamai", "Akamai (direct)")):
        if needle in host:
            return label
    if re.match(r"^[\d.:]+$", host):
        return "bare IP restream"
    return ".".join(host.split(":")[0].split(".")[-2:])


def build(results, rows, info, decisions, proposed, previous=None):
    """Assemble the report dict. `info` maps tid -> dict(url, group, entries)."""
    listed = {t: r for t, r in rows.items() if r["listed"]}
    sources = []
    for r in results:
        served = [t for t, row in listed.items() if row["source"] == r["name"]]
        sources.append(dict(
            name=r["name"], url=r["url"], status=r["status"], action=r["action"],
            used=r["guide"] is not None, fetched_at=r.get("fetched_at"), **{k: r.get("info", {}).get(k) for k in
            ("channels", "programmes", "first", "last", "upcoming", "placeholder")},
            available=len(served),
            confirmed=sum(listed[t]["validation"] == "Confirmed" for t in served)))
    validation = Counter(r["validation"] for r in listed.values())
    stored = {t: r for t, r in rows.items() if r.get("mapping_source") == "stored"}
    pending = {t: r for t, r in rows.items() if r.get("mapping_source") == "pending"}
    unresolved = {t: r for t, r in rows.items() if r["method"] == "unmatched"}
    weak = {t: r for t, r in rows.items() if r["method"] in WEAK}
    out = dict(
        totals=dict(ids=len(rows), entries=sum(i["entries"] for i in info.values())),
        availability=dict(
            available=len(listed),
            real=sum(not r["placeholder"] for r in listed.values()),
            placeholder=sum(r["placeholder"] for r in listed.values()),
            matched_without_listings=sum(bool(r.get("target")) and not r["listed"] for r in rows.values()),
            methods=dict(sorted(Counter(r["method"] for r in rows.values()).items()))),
        verification={k: validation.get(k, 0) for k in CLASSES},
        sources=sources,
        unhealthy=[s for s in sources if not s["used"]],
        placeholders=sorted((t, r["target"], r["source"]) for t, r in listed.items() if r["placeholder"]),
        mappings=dict(
            stored_approved=sorted(t for t, r in stored.items() if r.get("approved")),
            pending_approved=sorted(t for t, r in pending.items() if r.get("approved")),
            suspended={t: r["suspended"] for t, r in sorted(rows.items()) if r.get("suspended")},
            held={t: r["held"] for t, r in sorted(rows.items()) if r.get("held")},
            revalidation_rejected={t: r["rejected"] for t, r in sorted(rows.items()) if r.get("rejected") and not r.get("held")},
            rejected_by_review={t: d["reason"] for t, d in sorted(decisions.get("reject", {}).items())},
            deferred={t: d["reason"] for t, d in sorted(decisions.get("defer", {}).items())},
            proposed=sorted(proposed)),
        unresolved=dict(
            unmatched=len(unresolved), weak=len(weak),
            weak_by_method=dict(Counter(r["method"] for r in weak.values())),
            by_provider=Counter(provider(info[t]["url"]) for t in unresolved).most_common(12),
            by_group=Counter(info[t]["group"] for t in unresolved).most_common(12),
            ids=sorted(unresolved)),
        foreign_origin_unconfirmed=sorted(t for t, r in listed.items()
                                          if r.get("origin_region") and r["validation"] != "Confirmed"),
    )
    out["changes"] = compare(out, rows, previous) if previous else None
    return out


def compare(now, rows, previous):
    """What changed since the previous report.json in the same output folder."""
    old_rows = previous.get("channels", {})
    old = previous.get("report", {})
    was = lambda t: old_rows.get(t, {})
    avail_now = {t for t, r in rows.items() if r["listed"]}
    avail_old = {t for t, r in old_rows.items() if r.get("listed")}
    retargeted = sorted((t, was(t).get("target"), r.get("target")) for t, r in rows.items()
                        if t in old_rows and was(t).get("target") != r.get("target"))
    method = sorted((t, was(t).get("method"), r["method"]) for t, r in rows.items()
                    if t in old_rows and was(t).get("method") != r["method"])
    old_maps = old.get("mappings", {})
    old_src = {s["name"]: s for s in old.get("sources", [])}
    return dict(
        previous_generated=previous.get("generated"),
        available=[len(avail_old), len(avail_now)],
        confirmed=[old.get("verification", {}).get("Confirmed"), now["verification"]["Confirmed"]],
        unmatched=[old.get("unresolved", {}).get("unmatched"), now["unresolved"]["unmatched"]],
        newly_available=sorted(avail_now - avail_old),
        no_longer_available=sorted(avail_old - avail_now),
        retargeted=retargeted, method_changes=method,
        newly_suspended=sorted(set(now["mappings"]["suspended"]) - set(old_maps.get("suspended", {}))),
        no_longer_suspended=sorted(set(old_maps.get("suspended", {})) - set(now["mappings"]["suspended"])),
        source_status=[(s["name"], old_src.get(s["name"], {}).get("status"), s["status"])
                       for s in now["sources"] if old_src.get(s["name"], {}).get("status") != s["status"]],
    )


def pct(n, d):
    return f"{n} ({100 * n / d:.1f}%)" if d else str(n)


def markdown(rep, day, generated):
    t = rep["totals"]["ids"]
    a, v, m, u = rep["availability"], rep["verification"], rep["mappings"], rep["unresolved"]
    lines = [f"# EPG coverage report · {day}", "", f"Generated {generated}. {t} distinct tvg-ids across "
             f"{rep['totals']['entries']} playlist entries with an id.", "",
             "**Available** means a selected guide lists a titled programme for the channel on this day. "
             "**Verified** means playback was compared with the listing. Availability says nothing about accuracy.", "",
             "## Headline", "",
             "| Measure | Channels |", "|---|---:|",
             f"| EPG data available | {pct(a['available'], t)} |",
             f"| … of which real schedules | {pct(a['real'], t)} |",
             f"| … of which placeholder schedules | {pct(a['placeholder'], t)} |",
             f"| Verified accurate (playback Confirmed) | {pct(v['Confirmed'], t)} |",
             f"| Unresolved (no candidate) | {pct(u['unmatched'], t)} |", "",
             "## Coverage by source", "",
             "| Source | Status | Used | Channels | Listings to | Upcoming | Placeholders | Serves (available) | Serves (Confirmed) |",
             "|---|---|---|---:|---|---:|---:|---:|---:|"]
    for s in rep["sources"]:
        lines.append(f"| {s['name']} | {s['status']} | {'yes' if s['used'] else 'no'} | {s['channels'] or '—'} | "
                     f"{(s['last'] or '—')[:16]} | {s['upcoming'] if s['upcoming'] is not None else '—'} | "
                     f"{s['placeholder'] if s['placeholder'] is not None else '—'} | {s['available']} | {s['confirmed']} |")
    lines += ["", "## Programme availability", "",
              "| Method | Channels |", "|---|---:|"]
    lines += [f"| {k} | {n} |" for k, n in a["methods"].items()]
    lines += ["", f"Matched without listings: {a['matched_without_listings']}.", "",
              "## Playback validation confidence", "",
              "Among channels with available EPG data:", "",
              "| Class | Channels | Meaning |", "|---|---:|---|",
              f"| Confirmed | {v['Confirmed']} | Frame identifies the listed programme, or content changes at the listed boundary |",
              f"| Likely | {v['Likely']} | Consistent with the listing but not identifying |",
              f"| Inconclusive | {v['Inconclusive']} | Slate, break, conflicting captures or no playback |",
              f"| Failed | {v['Failed']} | A different programme from the listing |",
              f"| Unverified | {v['Unverified']} | Never checked against playback |", ""]
    if rep["foreign_origin_unconfirmed"]:
        lines += [f"Available schedules on non-US playout origins without Confirmed playback "
                  f"({len(rep['foreign_origin_unconfirmed'])}): " + ", ".join(f"`{x}`" for x in rep["foreign_origin_unconfirmed"]), ""]
    lines += ["## Mappings", "",
              f"- Stored and revalidated: {len(m['stored_approved'])}",
              f"- Approved by review, pending deployment: {len(m['pending_approved'])}",
              f"- Suspended: {len(m['suspended'])}",
              f"- Held unchanged during a guide outage: {len(m['held'])}",
              f"- Rejected during revalidation: {len(m['revalidation_rejected'])}",
              f"- Rejected by review: {len(m['rejected_by_review'])}",
              f"- Deferred: {len(m['deferred'])}",
              f"- New proposals awaiting review: {len(m['proposed'])}", ""]
    for title, items in (("Suspended", m["suspended"]), ("Held during a guide outage", m["held"]),
                         ("Rejected during revalidation", m["revalidation_rejected"]),
                         ("Rejected by review", m["rejected_by_review"])):
        if items:
            lines += [f"### {title}", "", "| tvg-id | Reason |", "|---|---|"]
            lines += [f"| `{k}` | {'; '.join(r) if isinstance(r, list) else r} |" for k, r in items.items()]
            lines.append("")
    if m["proposed"]:
        lines += ["### New proposals", "", ", ".join(f"`{x}`" for x in m["proposed"]), ""]
    lines += ["## Guide health", ""]
    if rep["unhealthy"]:
        lines += ["| Source | Status | Action |", "|---|---|---|"]
        lines += [f"| {s['name']} | {s['status']} | {s['action']} |" for s in rep["unhealthy"]]
    else:
        lines.append("Every selected guide passed health checks (listings far enough ahead, most channels with upcoming programmes).")
    lines += ["", "## Placeholder schedules", ""]
    if rep["placeholders"]:
        lines += ["| tvg-id | Target | Source |", "|---|---|---|"]
        lines += [f"| `{x}` | `{y}` | {z} |" for x, y, z in rep["placeholders"]]
    else:
        lines.append("None.")
    lines += ["", "## Unresolved channels", "",
              f"{u['unmatched']} unmatched, plus {u['weak']} weak "
              f"({', '.join(f'{k} {n}' for k, n in sorted(u['weak_by_method'].items()))}) with candidates but no target.", "",
              "| Provider | Unmatched |", "|---|---:|"]
    lines += [f"| {k} | {n} |" for k, n in u["by_provider"]]
    lines += ["", "| Group | Unmatched |", "|---|---:|"]
    lines += [f"| {k} | {n} |" for k, n in u["by_group"]]
    lines += ["", "## Changes since the previous run", ""]
    c = rep["changes"]
    if not c:
        lines.append("No previous report in this output folder.")
    else:
        lines += [f"Compared with the run generated {c['previous_generated']}.", "",
                  "| Measure | Previous | Now |", "|---|---:|---:|",
                  f"| Available | {c['available'][0]} | {c['available'][1]} |",
                  f"| Confirmed | {c['confirmed'][0] if c['confirmed'][0] is not None else '—'} | {c['confirmed'][1]} |",
                  f"| Unmatched | {c['unmatched'][0] if c['unmatched'][0] is not None else '—'} | {c['unmatched'][1]} |", ""]
        for title, items in (("Newly available", c["newly_available"]), ("No longer available", c["no_longer_available"]),
                             ("Newly suspended", c["newly_suspended"]), ("No longer suspended", c["no_longer_suspended"])):
            if items:
                lines.append(f"- {title}: " + ", ".join(f"`{x}`" for x in items))
        for t_, a_, b_ in c["retargeted"]:
            lines.append(f"- Target changed: `{t_}` `{a_}` → `{b_}`")
        for t_, a_, b_ in c["method_changes"]:
            lines.append(f"- Method changed: `{t_}` {a_} → {b_}")
        for n_, a_, b_ in c["source_status"]:
            lines.append(f"- Source {n_}: {a_} → {b_}")
        if not any(c[k] for k in ("newly_available", "no_longer_available", "retargeted", "method_changes",
                                   "newly_suspended", "no_longer_suspended", "source_status")):
            lines.append("No channel-level changes.")
    return "\n".join(lines) + "\n"
