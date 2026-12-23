#!/usr/bin/env python3
"""Search backends for the NVIDIA agent path (stdlib only).

Bing serves plain HTML, so it is the primary search engine here — DuckDuckGo's
certificate fails from this machine. Bing wraps result links in
`/ck/a?!&&p=…&u=a1<base64>` redirects, which `unwrap()` undoes. GitHub's API
answers repository searches and is used both as a fallback and on its own, since
the prompt sends the agent to code hosts first. `iptv_org()` reads the
iptv-org/iptv playlists directly for the deterministic harvest.
"""
import base64
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
FETCH_TIMEOUT = 30
MAX_QUERY_TERMS = 6
MAX_PAGE_CHARS = 4000
TAG_RX = re.compile(r"<[^>]+>")
ALGO_RX = re.compile(r'<li class="b_algo".*?</li>', re.S)
ANCHOR_RX = re.compile(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S)
SNIPPET_RX = re.compile(r"<p[^>]*>(.*?)</p>", re.S)   # the b_caption line of a b_algo block


def get(url, timeout=FETCH_TIMEOUT):
    """GET a URL. Returns the decoded body, or "" on any error."""
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except Exception:
        return ""


def strip_tags(fragment):
    """Tags out, entities decoded, whitespace collapsed."""
    return " ".join(html.unescape(TAG_RX.sub(" ", fragment or "")).split())


def normalize_query(query):
    """Collapse whitespace and cap the term count: long queries score badly on Bing."""
    terms = " ".join(str(query).split()).split(" ")
    if len(terms) > MAX_QUERY_TERMS:
        terms = terms[:MAX_QUERY_TERMS]
    return " ".join(terms)


def unwrap(url):
    """Turn a Bing `/ck/a` redirect into the destination URL.

    The `u=` value is base64 of the real url (`a1aHR0cHM6…`), frequently unpadded,
    so it has to be decoded rather than passed through.
    """
    url = html.unescape(url or "")
    if "/ck/a" not in url:
        return url
    parsed = urllib.parse.urlparse(url)
    target = urllib.parse.parse_qs(parsed.query).get("u", [""])[0]
    if target.startswith("a1"):
        target = target[2:]
    if not target:
        return url
    try:
        decoded = base64.b64decode(target + "=" * (-len(target) % 4)).decode("utf-8", "replace")
    except Exception:
        return url
    return decoded if decoded.startswith("http") else url


def bing(query, limit=8):
    """Search Bing. Returns [{"title", "url", "snippet"}], possibly empty."""
    url = "https://www.bing.com/search?q=" + urllib.parse.quote(normalize_query(query)) + "&count=10"
    page = get(url)
    if not page:
        return []
    results = []
    for block in ALGO_RX.findall(page):
        anchor = ANCHOR_RX.search(block)
        if not anchor:
            continue
        href, title = anchor.group(1), strip_tags(anchor.group(2))
        snippet = SNIPPET_RX.search(block)
        if snippet:
            text = strip_tags(snippet.group(1))
        else:                                   # no b_caption <p>: fall back to whatever follows the title
            text = strip_tags(block.split("</h2>")[-1])
        results.append({"title": title or href, "url": unwrap(href), "snippet": text[:220]})
        if len(results) >= limit:
            break
    return results


def github(query, limit=6):
    """Search GitHub repositories. Unauthenticated: 60 requests/hour."""
    url = "https://api.github.com/search/repositories?q=" + urllib.parse.quote(normalize_query(query)) + "&per_page=%d" % limit
    page = get(url)
    if not page:
        return []
    try:
        payload = json.loads(page)
    except ValueError:
        return []
    results = []
    for repository in payload.get("items", [])[:limit]:
        description = (repository.get("description") or "").strip()
        if description.startswith("{"):        # some repos store metadata JSON as the description
            description = ""
        results.append(
            {
                "title": repository.get("full_name", ""),
                "url": repository.get("html_url", ""),
                "snippet": description[:220],
            }
        )
    return results


def web_search(query, limit=8):
    """GitHub then Bing, merged and de-duplicated by url.

    Both are always consulted. Bing's HTML endpoint answers long queries badly — it
    degrades to the *leading* term, so `usa network east live m3u8` returns USA TODAY
    and USAJOBS — while GitHub matches exact tokens, and this project lives on repo
    playlists. Lead a query with its discriminating term (`m3u8 usa network east`)
    when you want Bing to answer it properly.
    """
    results = github(query, limit)
    seen = {item["url"] for item in results}
    for item in bing(query, limit):
        if item["url"] not in seen:
            seen.add(item["url"])
            results.append(item)
    return results[:limit]


def format_results(results):
    """Render search results as the text a tool call returns."""
    if not results:
        return "No results."
    lines = []
    for position, item in enumerate(results, start=1):
        lines.append("%d. %s\n   %s%s" % (position, item["title"], item["url"], ("\n   " + item["snippet"]) if item.get("snippet") else ""))
    return "\n".join(lines)


def fetch(url, max_chars=MAX_PAGE_CHARS):
    """Fetch a page and return readable text (raw for playlists), capped in size."""
    if url.endswith((".m3u", ".m3u8")):
        body = get(url)
        if not body:
            return "Fetch failed (no response)."
        return body[:max_chars] + ("\n… truncated" if len(body) > max_chars else "")
    page = get(url)
    if not page:
        return "Fetch failed (no response or non-200 status)."
    text = strip_tags(page)
    return text[:max_chars] + ("… truncated" if len(text) > max_chars else "")


def iptv_org(country="us"):
    """The iptv-org playlist for a country: [{"title", "url"}] — the big pool."""
    url = "https://iptv-org.github.io/iptv/countries/%s.m3u" % country
    body = get(url)
    if not body:
        return []
    streams = []
    lines = body.splitlines()
    for position, line in enumerate(lines):
        if not line.startswith("#EXTINF"):
            continue
        title = line.split(",", 1)[1].strip() if "," in line else ""
        for following in lines[position + 1: position + 4]:
            if following and not following.startswith("#"):
                streams.append({"title": title, "url": following.strip()})
                break
    return streams


if __name__ == "__main__":
    import sys

    query = " ".join(sys.argv[1:]) or "usa network iptv m3u8 github"
    print("query:", query)
    for item in bing(query)[:5]:
        print(" -", item["title"][:70], "|", item["url"][:90])
    print("github:", len(github(query)), "hits")
    print("iptv-org us:", len(iptv_org("us")), "streams")