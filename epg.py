"""XMLTV identity and schedule evidence for playlist review."""
from collections import defaultdict
import io
import gzip
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET

# Qualifiers that carry no edition evidence of their own.
PLAIN = ('hd', 'sd', 'uhd', 'us', 'usa', 'unitedstates')
# Trailing tokens that name a feed edition rather than the channel.
EDITION = ("east", "west", "eastern", "western", "mountain", "alternate", "alt", "plus1", "plus2")


def fold(text):
    """Drop accents so 'Español' and 'Espanol' compare equal."""
    return ''.join(c for c in unicodedata.normalize('NFD', text) if not unicodedata.combining(c))


def key(name):
    name = fold(name).casefold().strip()
    while True:
        shorter = re.sub(r'[\s.(\[|_-]+(?:geo-blocked|\d{3,4}[pi]|[48]k|fhd|uhd|hd|sd|us|usa|united states|uk|ca|br)[)\]]*$', '', name)
        if shorter == name:
            break
        name = shorter.rstrip()
    # Keep plus signs but spell them out: 'FIFA+' and 'FIFA Plus' are one name.
    return ''.join(c for c in name if c.isalnum() or c == '+').replace('+', 'plus')


def identity(cid):
    """Reduce a tvg-id to its channel name, dropping platform, country and quality tags."""
    base = re.sub(r'^(?:plex\.tv|plex)\.', '', cid, flags=re.I)
    base = re.sub(r'@(sd|hd|uhd|\d{3,4}p|us|usa|unitedstates)$', '', base, flags=re.I)
    return key(re.sub(r'\.(us2?|us_locals1|us_sports1|us_distritv1|ca|uk|br|plex)$', '', base, flags=re.I))


class Guide:
    def __init__(self):
        self.names = defaultdict(set)
        self.ids = defaultdict(set)
        self.aliases = defaultdict(set)
        self.listed = defaultdict(int)
        self.total = 0

    def add(self, cid, names):
        self.names[cid].update(names)
        if identity(cid):
            self.ids[identity(cid)].add(cid)
        for name in names:
            if key(name):
                self.aliases[key(name)].add(cid)


def scan(stream, day):
    guide = Guide()
    events = ET.iterparse(stream, events=('start', 'end'))
    _, root = next(events)
    for event, elem in events:
        if event != 'end':
            continue
        if elem.tag == 'channel':
            guide.add(elem.attrib['id'], [n.text.strip() for n in elem.findall('display-name') if n.text])
        elif elem.tag == 'programme':
            guide.total += 1
            start = elem.get('start', '')
            if start[:8] == day and any((t.text or '').strip() for t in elem.findall('title')):
                guide.listed[elem.get('channel')] += 1
        else:
            continue
        root.clear()
    return guide


def read(path, day):
    with (urllib.request.urlopen(path, timeout=120) if '://' in path else open(path, 'rb')) as src:
        with io.BufferedReader(src) as buf:
            if buf.peek(2).startswith(b'\x1f\x8b'):
                with gzip.GzipFile(fileobj=buf) as data:
                    return scan(data, day)
            return scan(buf, day)


def resolve(tid, names, guide):
    """Separate identity evidence from listing availability and write approval.

    Resolution is strongest-first, and each verdict says what the evidence was:

      exact        `tid` is a channel id in this guide. Nothing to approve.
      normalized   `tid` matches a guide id once platform/quality/country tags
                   are stripped (`identity()`), e.g. `Foo.us@SD` -> `plex.tv.Foo.plex`.
      display      no id matched, but the guide's display name matches the
                   playlist name *and* shares a prefix with `tid`, so the name
                   evidence and the id evidence agree -> single `target`.
      prefix       no id and no name match; exactly one guide id shares a
                   prefix with `tid`. Candidates only - a prefix is weak.
      review       a single plausible candidate exists but a qualifier is
                   non-plain, a country tag disagrees, an edition suffix
                   disagrees (`east`/`west`/`plus1`...) or the name is very
                   short. Candidates only, no `target`: a human must confirm.
      ambiguous    several candidates; `candidates` lists them all.
      unmatched    nothing to go on.

    Identity evidence outranks name evidence (editions change more often than
    display names), which is why `ids or aliases` wins and why `display` and
    `normalized` share the auto-target branch while `review` does not.
    """
    def result(method, candidates):
        row = dict(method=method, candidates=sorted(candidates), listed=False)
        if method in ('exact', 'normalized', 'display'):
            cid, = candidates
            row.update(target=cid, listed=bool(guide.listed.get(cid)))
        return row

    if tid in guide.names:
        return result('exact', {tid})
    n = identity(tid)
    ids = guide.ids.get(n, set())
    keys = {key(name) for name in names} - {''}
    aliases = {cid for k in keys for cid in guide.aliases.get(k, ())}
    # Identity evidence outranks name evidence: editions vary more often than display names.
    hits = ids or aliases
    if len(hits) > 1:
        return result('ambiguous', hits)
    if hits:
        cid, = hits
        qualifier = tid.partition('@')[2].casefold()
        unsafe = bool(qualifier) and qualifier not in PLAIN
        country = re.search(r'\.([a-z]{2})(?:2|_locals1)?(?:@.*)?$', tid, re.I)
        # With no identity hit, a foreign tag and a shared name is a guess.
        if not ids and country and country[1].lower() != "us" and qualifier not in PLAIN:
            unsafe = True
        # A short alias can hide a distinct edition in either ID.
        for marker in EDITION:
            if n.endswith(marker) != identity(cid).endswith(marker):
                unsafe = True
        if not ids and country and n and not any(n.startswith(k) or k.startswith(n) for k in keys):
            unsafe = True
        if unsafe or len(keys) > 1 or (not ids and max(map(len, keys)) < 4):
            return result('review', hits)
        return result('normalized' if ids else 'display', {cid})

    prefixes = {cid for k, group in guide.ids.items()
                if min(len(n), len(k)) >= 5 and (k.startswith(n) or n.startswith(k))
                for cid in group}
    if len(prefixes) == 1:
        return result('prefix', prefixes)
    return result('ambiguous' if prefixes else 'unmatched', prefixes)


def combine(guides):
    union = Guide()
    for guide in guides:
        for cid, aliases in guide.names.items():
            union.add(cid, aliases)
            union.listed[cid] += guide.listed.get(cid, 0)
    return union


def evaluate(channels, guides, mappings, missing=(), no_id=None):
    """Prefer primary identities. Search all fallback guides together."""
    primary = next(iter(guides.values()))
    union = combine(guides.values())
    fallback = combine(list(guides.values())[1:])
    rows = {}
    for tid, names in sorted(channels.items()):
        saved = mappings.get(tid)
        row = resolve(tid, names, primary)
        if tid in union.names or not row.get('target'):
            row = resolve(tid, names, union)
        cid = row.get('target')
        if cid and not union.listed.get(cid):
            alt = resolve(tid, names, fallback)
            if fallback.listed.get(alt.get('target')):
                alt['unlisted_target'] = cid
                row, cid = alt, alt['target']
        sources = [path for path, g in guides.items() if cid in g.names]
        listed = [path for path in sources if guides[path].listed.get(cid)]
        row.update(names=sorted(names), source=next(iter(listed or sources), None),
                   listed=bool(listed), alternative=bool(listed and not primary.listed.get(cid)))
        row['evidence'] = {c: sorted(union.names.get(c, ())) for c in row['candidates']}
        if cid:
            row['name_agrees'] = all(cid in union.aliases.get(key(name), ()) for name in names)
        if saved:
            row['stored_target'] = saved['target']
            row['approved'] = bool(cid == saved['target'] and listed
                                   and sorted(names) == saved['names']
                                   and sorted(union.names[cid]) == saved['aliases']
                                   and row['method'] in ('normalized', 'display'))
        rows[tid] = row
    if no_id is not None:
        no_id.extend(dict(resolve("", {name}, union), names=[name]) for name in missing)
    return rows
