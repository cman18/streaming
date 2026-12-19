"""XMLTV identity and schedule evidence for playlist review."""
from collections import defaultdict
import io
import gzip
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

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


# Stream hosts that name a non-US playout region (FAST platform edge names).
# Such a feed may run a different schedule from a US guide.
ORIGIN = re.compile(r"samsung-?(au|nz|gb|uk|ca|de|se|in)\b|rakuten-?(gb|uk|de|fr|es|it|nl)\b"
                    r"|(?:^|[-.])(au|gb|uk|nz)(?=[-.]|\d)|emea", re.I)


def origin_region(url):
    """Non-US playout region named by a stream URL's host, or None."""
    host = url.split("/")[2] if "://" in url else url
    m = ORIGIN.search(host)
    return next((g for g in m.groups() if g), "emea").lower() if m else None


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
        # Channels whose schedule is a placeholder (see PLACEHOLDER_*).
        self.placeholder = set()
        # Health evidence (see guides.health()): programme time span and the
        # channels with a titled programme overlapping [now, now + 24 h).
        self.first = self.last = None
        self.upcoming = set()

    def add(self, cid, names):
        self.names[cid].update(names)
        if identity(cid):
            self.ids[identity(cid)].add(cid)
        for name in names:
            if key(name):
                self.aliases[key(name)].add(cid)


# A placeholder schedule carries no programme information: few distinct
# entries, and most programmes inside long runs of identical entries. Cheddar
# (5% distinct, 60% in runs) and MTV Live (9%, 91%) qualify; re-air blocks on
# NHL Network (40%, 30%) or GSN (64%, 20%) do not. Measured 2026-12-19.
PLACEHOLDER_DISTINCT = 0.10
PLACEHOLDER_IN_RUNS = 0.50
PLACEHOLDER_RUN = 4
PLACEHOLDER_MIN = 12   # too few programmes to judge below this


def when(stamp):
    """XMLTV time ('20261219150000 +0000') as an aware datetime, or None."""
    try:
        stamp = stamp.strip()
        return datetime.strptime(stamp[:14] + (stamp[14:].strip() or '+0000'), '%Y%m%d%H%M%S%z')
    except (ValueError, AttributeError):
        return None


def scan(stream, day, now=None):
    guide = Guide()
    horizon = now + timedelta(hours=24) if now else None
    # Per channel: [programmes, distinct entries, last entry, run, in long runs]
    runs = {}
    events = ET.iterparse(stream, events=('start', 'end'))
    _, root = next(events)
    for event, elem in events:
        if event != 'end':
            continue
        if elem.tag == 'channel':
            guide.add(elem.attrib['id'], [n.text.strip() for n in elem.findall('display-name') if n.text])
        elif elem.tag == 'programme':
            guide.total += 1
            cid = elem.get('channel')
            start = elem.get('start', '')
            title = (elem.findtext('title') or '').strip()
            if start[:8] == day and title:
                guide.listed[cid] += 1
            this = hash((title, (elem.findtext('sub-title') or '').strip(), (elem.findtext('desc') or '').strip()))
            st = runs.setdefault(cid, [0, set(), None, 0, 0])
            st[0] += 1
            st[1].add(this)
            st[3] = st[3] + 1 if this == st[2] else 1
            st[2] = this
            # Count a run once it reaches PLACEHOLDER_RUN, then each extra entry.
            st[4] += PLACEHOLDER_RUN if st[3] == PLACEHOLDER_RUN else 1 if st[3] > PLACEHOLDER_RUN else 0
            a, b = when(start), when(elem.get('stop', ''))
            if a and b:
                guide.first = min(guide.first or a, a)
                guide.last = max(guide.last or b, b)
                if now and title and a < horizon and b > now:
                    guide.upcoming.add(cid)
        else:
            continue
        root.clear()
    for cid, (n, distinct, _, _, in_runs) in runs.items():
        if n >= PLACEHOLDER_MIN and len(distinct) <= PLACEHOLDER_DISTINCT * n and in_runs >= PLACEHOLDER_IN_RUNS * n:
            guide.placeholder.add(cid)
    return guide


def read(path, day, now=None):
    with (urllib.request.urlopen(path, timeout=120) if '://' in path else open(path, 'rb')) as src:
        with io.BufferedReader(src) as buf:
            if buf.peek(2).startswith(b'\x1f\x8b'):
                with gzip.GzipFile(fileobj=buf) as data:
                    return scan(data, day, now)
            return scan(buf, day, now)


def resolve(tid, names, guide, prefer=(), compatible=(), rank=None):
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
                   in `review` or `prefix`. The same applies when the candidates
                   come from different guides with opaque ids but share a
                   display name (`plex.tv.Antiques.Roadshow.UK.plex` and a
                   Samsung id both named "Antiques Roadshow UK"): `rank` (guide
                   priority) picks one, but only if no two candidates disagree
                   on country tag or edition. Priority never overrides identity
                   or region.
      unmatched    nothing to go on.

    Identity evidence outranks name evidence (editions change more often than
    display names), which is why `ids or aliases` wins and why `display` and
    `normalized` share the auto-target branch while `review` does not.
    """
    order = rank if rank is not None else {c: 0 for c in prefer}

    def marker(cid):
        """Edition marker in a candidate's id or display names, '' if none."""
        for k in (identity(cid), *(key(n) for n in guide.names.get(cid, ()))):
            for m in EDITION:
                if k.endswith(m) and len(k) > len(m):
                    return m
        return ''

    def narrow(hits):
        """Guide-priority tie-break for one channel defined by several guides."""
        if len(hits) < 2 or not order:
            return hits
        same_id = len({identity(c) for c in hits}) == 1
        named = [{key(n) for n in guide.names.get(c, ())} - {''} for c in hits]
        same_name = bool(set.intersection(*named))
        regions = {country(c) for c in hits} - {None}
        if not (same_id or same_name) or len(regions) > 1 or len({marker(c) for c in hits}) > 1:
            return hits
        best = min(order.get(c, len(order) + 1) for c in hits)
        top = {c for c in hits if order.get(c, len(order) + 1) == best}
        return top if len(top) == 1 and best <= len(order) else hits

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


def originals(entries, mappings):
    """Trace each playlist entry back to the original id a mapping was keyed by.

    `entries` is [(tvg-id, name)]. After deployment the playlist carries mapped
    target ids; without this, the next run would see them as plain exact
    matches and never revalidate, suspend or revert them. An entry is traced
    back only when a mapping targets its id and that mapping's stored names
    include the entry's name, so a native entry sharing the id (a second
    Newsmax feed) is left alone. When several originals fit one entry (two ids
    once mapped to the same target under the same name) the first in sorted
    order is used. -> {(tvg-id, name): original id}; untraced entries absent.
    """
    back = defaultdict(list)
    for orig, m in sorted(mappings.items()):
        back[m['target']].append(orig)
    out = {}
    for tid, name in entries:
        cands = [o for o in back.get(tid, ()) if o != tid and name in mappings[o].get('names', ())]
        if cands:
            out[(tid, name)] = cands[0]
    return out


def combine(guides):
    union = Guide()
    real = set()
    for guide in guides:
        for cid, aliases in guide.names.items():
            union.add(cid, aliases)
            union.listed[cid] += guide.listed.get(cid, 0)
            if guide.listed.get(cid) and cid not in guide.placeholder:
                real.add(cid)
        union.placeholder |= guide.placeholder
    # A channel is a placeholder only if no guide has a real schedule for it.
    union.placeholder -= real
    return union


# Playback validation classes, strongest first. Coverage counts a listed target
# as "available"; only these say whether the listing is accurate for the stream.
VALIDATION = ('Confirmed', 'Likely', 'Inconclusive', 'Failed')


def records(validations, tid):
    """A tid's validation records: one dict, or a list when several targets were checked."""
    found = validations.get(tid) or []
    return found if isinstance(found, list) else [found]


def validation_status(tid, target, validations):
    """Validation class for a tid->target pair; 'Unverified' if never checked or
    checked against a different target (a stale record proves nothing)."""
    for record in records(validations, tid):
        if record.get('target') == target and record.get('status') in VALIDATION:
            return record['status']
    return 'Unverified'


def evaluate(channels, guides, mappings, missing=(), no_id=None, validations=None, origins=None):
    """Prefer primary identities. Search all fallback guides together.

    `guides` is keyed by whatever label the caller uses (checker.py passes
    paths, spot-checks pass short names); `row['source']` is that key, so it is
    only a path when the caller's keys are paths. Dict order is precedence:
    the first guide is primary and wins identity ties in the merged search.
    """
    validations = validations or {}
    origins = origins or {}
    primary = next(iter(guides.values()))
    # Guide priority for tie-breaks: index of the first guide defining the id.
    rank = {}
    for i, g in enumerate(guides.values()):
        for cid in g.names:
            rank.setdefault(cid, i)
    # Regional compatibility is supported only by confirmed playback.
    compatible = {t for t in validations if any(r.get('status') == 'Confirmed' for r in records(validations, t))}
    union = combine(guides.values())
    fallback = combine(list(guides.values())[1:])
    rows = {}
    for tid, names in sorted(channels.items()):
        saved = mappings.get(tid)
        row = resolve(tid, names, primary, compatible=compatible)
        if tid in union.names or not row.get('target'):
            row = resolve(tid, names, union, compatible=compatible, rank=rank)
        cid = row.get('target')
        if cid and not union.listed.get(cid):
            alt = resolve(tid, names, fallback, compatible=compatible, rank=rank)
            if fallback.listed.get(alt.get('target')):
                alt['unlisted_target'] = cid
                row, cid = alt, alt['target']
        elif cid in union.placeholder:
            # A placeholder schedule never beats a real one for the same feed.
            alt = resolve(tid, names, fallback, compatible=compatible, rank=rank)
            other = alt.get('target')
            if other and other != cid and fallback.listed.get(other) and other not in fallback.placeholder:
                alt['placeholder_target'] = cid
                row, cid = alt, other
        sources = [path for path, g in guides.items() if cid in g.names]
        listed = [path for path in sources if guides[path].listed.get(cid)]
        real = [path for path in listed if cid not in guides[path].placeholder]
        row.update(names=sorted(names), source=next(iter(real or listed or sources), None),
                   listed=bool(listed), placeholder=bool(listed and not real),
                   alternative=bool(listed and not primary.listed.get(cid)))
        row['evidence'] = {c: sorted(union.names.get(c, ())) for c in row['candidates']}
        row['validation'] = validation_status(tid, cid or next(iter(row['candidates']), None), validations)
        if cid:
            row['name_agrees'] = all(cid in union.aliases.get(key(name), ()) for name in names)
        if origins.get(tid):
            row['origin_region'] = origins[tid]
        if saved:
            row['stored_target'] = saved['target']
            # Every reason a stored mapping is not applied this run.
            reasons = [why for failed, why in (
                (cid != saved['target'], f"resolves to {cid or 'nothing'}"),
                (not listed, "target has no listings"),
                (sorted(names) != saved['names'], "playlist names changed"),
                (bool(cid) and sorted(union.names.get(cid, ())) != saved['aliases'], "guide aliases changed"),
                # An exact self-mapping changes nothing, so it is not a reason to refuse.
                (row['method'] not in ('normalized', 'display') and saved['target'] != tid, f"method is {row['method']}"),
                (row['validation'] == 'Failed', "playback validation Failed"),
            ) if failed]
            # A feed played from a non-US region needs confirmed playback before a
            # US schedule is applied to it; otherwise the mapping is suspended.
            if not reasons and origins.get(tid) and row['validation'] != 'Confirmed':
                row['suspended'] = (f"non-US playout origin ({origins[tid]}) without Confirmed playback; "
                                    f"validation {row['validation']}")
            row['approved'] = not reasons and 'suspended' not in row
            if reasons:
                row['rejected'] = reasons
        rows[tid] = row
    if no_id is not None:
        no_id.extend(dict(resolve("", {name}, union), names=[name]) for name in missing)
    return rows
