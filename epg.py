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
EDITION = ("east", "west", "eastern", "western", "mountain", "pacific", "alternate", "alt", "plus1", "plus2")
# `@` qualifiers that name an edition, spelled as the marker identity() appends.
# The marker is kept in the identity (`Bravo.us@East` -> `bravoeast`) so an East
# feed never silently matches a national id; resolve() falls back to the
# edition-free identity and then forces `review`.
QUALIFIER_EDITION = {'east': 'east', 'easthd': 'east', 'eastern': 'east',
                     'west': 'west', 'western': 'west', 'pacific': 'pacific',
                     'mountain': 'mountain'}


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
    """Reduce a tvg-id to its channel name, dropping platform, country and quality tags.

    Every `@` qualifier is dropped; an edition qualifier (`@East`, `@Mountain`)
    survives as a trailing marker. Non-plain qualifiers (`@LiveEvent`, `@EN`) are
    not identity, but resolve() still treats them as unsafe, so they cannot
    auto-target. Any two-letter country suffix is dropped; resolve() compares it
    separately via country().
    """
    base = re.sub(r'^(?:plex\.tv|plex)\.', '', cid, flags=re.I)
    base, _, qualifier = base.partition('@')
    base = re.sub(r'\.(us2|us_locals1|us_sports1|us_distritv1|plex|[a-z]{2})$', '', base, flags=re.I)
    return key(base) + QUALIFIER_EDITION.get(qualifier.casefold(), '')


def country(cid):
    """Country tag of a tvg-id: 'us' for `.us`/`.us2`/`.us_locals1`..., 'latam' for
    hyphenated `-LatAm` ids, None when the id carries none (e.g. Plex ids)."""
    if re.search(r'-latam(?:-[a-z]{2})?$', cid, re.I):
        return 'latam'
    tag = re.search(r'\.([a-z]{2})(?:\d|_[a-z]+\d)?(?:@.*)?$', cid, re.I)
    return tag[1].lower() if tag else None


def unedition(n):
    """Identity with one trailing edition marker removed, or None if it has none."""
    for marker in EDITION:
        if n.endswith(marker) and len(n) > len(marker):
            return n[:-len(marker)]
    return None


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


def resolve(tid, names, guide, prefer=(), compatible=()):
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
                   non-plain, a country tag disagrees or is unknown (foreign
                   feed, untagged target, no confirmed playback), an edition suffix
                   disagrees (`east`/`west`/`plus1`...) or the name is very
                   short. Candidates only, no `target`: a human must confirm.
      ambiguous    several candidates with different identities; `candidates`
                   lists them all. When every candidate shares one `identity()`
                   (the same channel defined by several guides) and exactly one
                   is in `prefer` (the primary guide's ids), that one is kept
                   and the usual checks run on it, so a tie-break can still end
                   in `review` or `prefix`.
      unmatched    nothing to go on.

    Identity evidence outranks name evidence (editions change more often than
    display names), which is why `ids or aliases` wins and why `display` and
    `normalized` share the auto-target branch while `review` does not.
    """
    def narrow(hits):
        """Primary-guide tie-break for one channel defined by several guides."""
        if len(hits) > 1 and len({identity(c) for c in hits}) == 1:
            preferred = hits & set(prefer)
            if len(preferred) == 1:
                return preferred
        return hits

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
    # An edition feed with no edition id in the guide: offer the national id,
    # which the EDITION check below always sends to `review`.
    if not ids and unedition(n):
        ids = guide.ids.get(unedition(n), set())
    keys = {key(name) for name in names} - {''}
    aliases = {cid for k in keys for cid in guide.aliases.get(k, ())}
    # Identity evidence outranks name evidence: editions vary more often than display names.
    hits = narrow(ids or aliases)
    if len(hits) > 1:
        return result('ambiguous', hits)
    if hits:
        cid, = hits
        qualifier = tid.partition('@')[2].casefold()
        # Edition qualifiers are judged by the EDITION check below instead.
        unsafe = bool(qualifier) and qualifier not in PLAIN and qualifier not in QUALIFIER_EDITION
        tag = country(tid)
        # With no identity hit, a foreign tag and a shared name is a guess.
        if not ids and tag and tag != "us" and qualifier not in PLAIN:
            unsafe = True
        # A foreign feed matched to an id tagged for another country is a
        # different channel (`ESPN-BR.br` is not `ESPN.HD.us2`), unless a
        # US-distribution qualifier pairs with a US-tagged target
        # (`MediasetItalia.it@USA` -> `Mediaset.Italia.us2`, but not
        # `RedBullTV.at@US` -> `Red.Bull.TV.in`).
        target = country(cid)
        if (tag and tag != "us" and target not in (None, tag)
                and not (qualifier in PLAIN[3:] and target == "us")):
            unsafe = True
        # The reverse: a US or untagged feed matched to a foreign-tagged id
        # (`CrimePlusInvestigation.us@SD` is not `CRIME.+.INVESTIGATION.de`,
        # `redbull_tv` is not `Red.Bull.TV.in`). This playlist is US-filtered.
        if tag in (None, "us") and target not in (None, "us"):
            unsafe = True
        # An untagged target (every Plex id) has an unknown region, not a
        # compatible one: PLEX1 is the US Plex lineup, while feeds such as
        # `RealWild.uk@SD` play Samsung AU or Rakuten GB schedules. Promote only
        # when playback validation confirmed the schedule (`compatible`).
        if tag and tag != "us" and country(cid) is None and tid not in compatible:
            unsafe = True
        # A short alias can hide a distinct edition in either ID.
        for marker in EDITION:
            if n.endswith(marker) != identity(cid).endswith(marker):
                unsafe = True
        if not ids and tag and n and not any(n.startswith(k) or k.startswith(n) for k in keys):
            unsafe = True
        if unsafe or len(keys) > 1 or (not ids and max(map(len, keys)) < 4):
            return result('review', hits)
        return result('normalized' if ids else 'display', {cid})

    prefixes = {cid for k, group in guide.ids.items()
                if min(len(n), len(k)) >= 5 and (k.startswith(n) or n.startswith(k))
                for cid in group}
    prefixes = narrow(prefixes)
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


# Playback validation classes, strongest first. Coverage counts a listed target
# as "available"; only these say whether the listing is accurate for the stream.
VALIDATION = ('Confirmed', 'Likely', 'Inconclusive', 'Failed')


def validation_status(tid, target, validations):
    """Validation class for a tid->target pair; 'Unverified' if never checked or
    checked against a different target (a stale record proves nothing)."""
    record = validations.get(tid)
    if record and record.get('target') == target and record.get('status') in VALIDATION:
        return record['status']
    return 'Unverified'


def evaluate(channels, guides, mappings, missing=(), no_id=None, validations=None):
    """Prefer primary identities. Search all fallback guides together.

    `guides` is keyed by whatever label the caller uses (checker.py passes
    paths, spot-checks pass short names); `row['source']` is that key, so it is
    only a path when the caller's keys are paths. Dict order is precedence:
    the first guide is primary and wins identity ties in the merged search.
    """
    validations = validations or {}
    primary = next(iter(guides.values()))
    prefer = set(primary.names)
    # Regional compatibility is supported only by confirmed playback.
    compatible = {t for t, v in validations.items() if v.get('status') == 'Confirmed'}
    union = combine(guides.values())
    fallback = combine(list(guides.values())[1:])
    rows = {}
    for tid, names in sorted(channels.items()):
        saved = mappings.get(tid)
        row = resolve(tid, names, primary, compatible=compatible)
        if tid in union.names or not row.get('target'):
            row = resolve(tid, names, union, prefer, compatible)
        cid = row.get('target')
        if cid and not union.listed.get(cid):
            alt = resolve(tid, names, fallback, compatible=compatible)
            if fallback.listed.get(alt.get('target')):
                alt['unlisted_target'] = cid
                row, cid = alt, alt['target']
        sources = [path for path, g in guides.items() if cid in g.names]
        listed = [path for path in sources if guides[path].listed.get(cid)]
        row.update(names=sorted(names), source=next(iter(listed or sources), None),
                   listed=bool(listed), alternative=bool(listed and not primary.listed.get(cid)))
        row['evidence'] = {c: sorted(union.names.get(c, ())) for c in row['candidates']}
        row['validation'] = validation_status(tid, cid or next(iter(row['candidates']), None), validations)
        if cid:
            row['name_agrees'] = all(cid in union.aliases.get(key(name), ()) for name in names)
        if saved:
            row['stored_target'] = saved['target']
            row['approved'] = bool(cid == saved['target'] and listed
                                   and sorted(names) == saved['names']
                                   and sorted(union.names[cid]) == saved['aliases']
                                   and row['method'] in ('normalized', 'display')
                                   and row['validation'] != 'Failed')
        rows[tid] = row
    if no_id is not None:
        no_id.extend(dict(resolve("", {name}, union), names=[name]) for name in missing)
    return rows
