"""Read the accepted-workshop lists of venues that each publish their own page layout.

Every reader returns [(title, url)] and nothing it is unsure about. `url` is the list
page itself when the organisers name a workshop without linking a site for it.
"""
import json
import re
from html import unescape
from urllib.parse import urljoin, urlsplit

from workshop_dates import read

# Hosts that carry forms, maps, mail or social pages rather than a workshop's own site.
NOT_SITE = re.compile(r'cdn-cgi|google\.[a-z.]+/maps|maps\.app|goo\.gl/maps|openreview|easychair|cmt3|softconf|hotcrp|cmsworkshops|urldefense|overleaf|forms\.gle|docs\.google|dropbox|'
                      r'linkedin|scholar\.google|twitter\.com|//(?:www\.)?x\.com|facebook|instagram|youtube|youtu\.be|arxiv|doi\.org|wordpress\.org|\bieee\.org|embs\.org/?$|\.pdf$', re.I)
# A page heading, not the name of a workshop.
GENERIC = re.compile(r'^(?:\W|the\b|all|list of|accepted|upcoming|morning|afternoon|full.?day|half.?day|pre-?conference|satellite|previous|past|\d{4})*(?:workshops?|events?|tutorials?|sessions?|program(?:me)?|schedule|challenges?)?'
                     r'(?:\s*(?:&|and)\s*\w+)?(?:\s+(?:program(?:me)?|schedule|list|overview|details|at a glance))?\W*$|'
                     r'^(?:stay connected|contact|sponsors?|important dates|key dates|organi[sz]ers?|call for|registration|venue|about|overview|quick links|follow us|news|faqs?|submission|how to|thank|copyright|menu|search|share|subscribe|join)\b', re.I)
# Satellite programmes also announce parties and business meetings.
SOCIAL = re.compile(r'\b(?:reception|reunion|social|happy hour|dinner|luncheon|alumni|business meeting|pitch competition|announcements|stay in touch)\s*$|^(?:announcements|stay in touch)', re.I)
CALL = re.compile(r'\bcall for\b|\bproposals?\b', re.I)
# The label an official home page gives its list; calls and unrelated programmes never match.
_LABEL = re.compile(r'(?:(?:accepted|all|list of|pre-?conference|satellite|co-?located|the)\s+)*(?:workshops?|satellite (?:events?|meetings?|workshops?|symposia))(?:\s*(?:&|and|/)\s*(?:tutorials?|challenges?|satellite events?|satellites?))?(?:\s+(?:program(?:me)?|list|schedule))?', re.I)


def plain(s): return re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', s))).replace('\u200b', '').strip()


def anchors(s): return [(plain(t), unescape(u).strip()) for u, t in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', s, re.I | re.S)]


def visible(html): return re.sub(r'<(script|style|noscript|svg|nav|template)\b.*?</\1>|<!--.*?-->', ' ', html, flags=re.I | re.S)


def is_site(url, source):
    """True for a workshop's own address, not the parent's pages, mail or a form."""
    target = urlsplit(urljoin(source, url))
    return target.scheme in ('http', 'https') and target.hostname != urlsplit(source).hostname and not NOT_SITE.search(url)


def named(title): return len(title) >= 8 and not GENERIC.search(title) and not CALL.search(title) and not re.match(r'https?:', title) and not SOCIAL.search(title)


def table(html, source):
    """One workshop per row; the site link may sit in the name or in its own column."""
    out = []
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', visible(html), re.I | re.S):
        cells = re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', row, re.I | re.S)
        if len(cells) < 2 or re.fullmatch(r'tutorials?', plain(cells[0]), re.I): continue
        links = [(t, u) for t, u in anchors(row) if is_site(u, source)]
        if not links: continue
        named_links = [t for t, _ in links if named(t) and not re.match(r'(?:project|workshop)? ?(?:page|web ?site|link)\b', t, re.I)]
        texts = [plain(c) for c in cells]
        title = max(named_links or [t for t in texts if named(t) and 'http' not in t], key=len, default='')
        if title: out.append((title, links[0][1]))
    return out


def sections(html, source, level, linkless=False):
    """A heading per workshop, followed by its description and usually a link."""
    # A redirect to the venue's front page has headings too, but none of them says workshops.
    if not any(re.search(r'workshop|satellite', h, re.I) for h in read(html).headings): return []
    out = []; page = re.split(r'<footer\b', visible(html), flags=re.I)[0]
    for title, body in re.findall(rf'<h{level}\b[^>]*>(.*?)</h{level}>(.*?)(?=<h[1-{level}]\b|\Z)', page, re.I | re.S):
        name = plain(title); links = [(t, u) for t, u in anchors(title + body) if is_site(u, source)]
        # Venues and organisers are linked as well; the workshop's own link says so or shows its address.
        links = [u for _, u in sorted(links, key=lambda x: not re.match(r'https?:|(?:learn |read |find out )?more\b|details|(?:workshop |official )?(?:web ?)?(?:site|page)', x[0], re.I))]
        if named(name) and (links or linkless): out.append((name, links[0] if links else source))
    return out


def links(html, source):
    """Plain list of linked names under a workshops heading."""
    page = re.split(r'<footer\b', visible(html), flags=re.I)[0]
    start = re.search(r'<h[1-4]\b[^>]*>(?:(?!</h[1-4]>).)*(?:accepted|satellite|workshops)(?:(?!</h[1-4]>).)*</h[1-4]>\s*(?:</?(?:div|span|section)\b[^>]*>\s*)*<[uo]l\b', page, re.I | re.S)
    if not start: return []
    rows = re.findall(r'<li\b[^>]*>(.*?)</li>', page[start.end():], re.I | re.S)
    return [(t, u) for row in rows for t, u in anchors(row)[:1] if named(t) and is_site(u, source)]


def organizers(html, source):
    """COSYNE prints a title line above each 'Organizers:' line and links no sites."""
    lines = read(html).lines
    return [(lines[i - 1], source) for i, line in enumerate(lines) if i and re.match(r'organi[sz]ers?\s*:', line, re.I) and named(lines[i - 1])]


def embedded(html, source):
    """IROS renders its list from records inside the page's script."""
    out = []; reader = json.JSONDecoder()
    for m in re.finditer(r'\{\s*"id":\s*"ws-', html):
        try: record, _ = reader.raw_decode(html, m.start())
        except ValueError: continue
        title = plain(record.get('title') or ''); url = record.get('url') or ''
        if named(title) and not re.match(r'tutorial\b', title, re.I): out.append((title, url if url and is_site(url, source) else source))
    return out


def sched(html, source):
    """Sched.com programme filtered to workshops; the room is nested inside the link."""
    out = []
    for url, body in re.findall(r'<a\b[^>]*href=["\'](/?event/[^"\']+)["\'][^>]*>(.*?)</a>', visible(html), re.I | re.S):
        title = plain(re.sub(r'<span class=["\']vs["\'].*?</span>', ' ', body, flags=re.I | re.S))
        if named(title): out.append((title, urljoin(urljoin(source, '/'), url)))
    return out


def numbered(html, source):
    """ICASSP: a numbered index, then one block per workshop with its site and deadline."""
    titles = {}
    for title, url in anchors(html):
        m = re.fullmatch(r'Workshop (\d+)\s*:\s*(.+)', title, re.I)
        if m and url.startswith('#'): titles.setdefault(m[1], m[2])
    blocks = numbered_blocks(html)
    out = []
    for number, title in titles.items():
        site = next((u for _, u in anchors(blocks.get(number, '')) if is_site(u, source)), None)
        out.append((title, site or f'{source}#workshop-{number}'))
    return out


def numbered_blocks(html):
    parts = re.split(r'<(?:b|strong)>\s*Workshop\s+(\d+)\s*</(?:b|strong)>\s*:', html, flags=re.I)
    return dict(zip(parts[1::2], parts[2::2]))


def numbered_details(html, year, source):
    """(day by number, block by number, number by address), as aaai_details returns it."""
    from datetime import date
    from workshop_dates import DATE, date_of
    day = None
    for line in read(html).lines:
        if not re.search(r'\ball (?:satellite )?workshops\b.{0,40}\b(?:held|take place)', line, re.I): continue
        found = [date_of(m) for m in DATE.finditer(line)]
        if len(found) == 1 and found[0] and found[0][0].year == year: day = (found[0], line)
    items = numbered(html, source); order = [t for t in dict.fromkeys(re.fullmatch(r'Workshop (\d+)\s*:\s*.+', t, re.I)[1] for t, u in anchors(html) if u.startswith('#') and re.fullmatch(r'Workshop (\d+)\s*:\s*.+', t, re.I))]
    held = {n: {'stage': 'conference', 'label': 'Workshop', 'source': source, 'evidence': day[1][:240], 'date': day[0][0].isoformat(), 'end': day[0][1].isoformat()} for n in order} if day else {}
    return held, numbered_blocks(html), {url: n for n, (_, url) in zip(order, items)}


def auto(html, source):
    """An unknown page counts only when it clearly lists several linked workshops."""
    for rows in (table(html, source), sections(html, source, 2), sections(html, source, 3), links(html, source)):
        if len({t for t, _ in rows}) >= 2: return rows
    return []


READERS = {'table': table, 'links': links, 'organizers': organizers, 'embedded': embedded, 'sched': sched, 'numbered': numbered, 'auto': auto,
           'h2': lambda h, s: sections(h, s, 2, True), 'h3': lambda h, s: sections(h, s, 3, True)}


def is_call(html):
    """A call for workshop proposals is not a list of accepted workshops."""
    return any(CALL.search(h) for h in read(html).headings if len(h) < 120)


def list_links(html, home):
    """Where an official home page says its workshops are listed."""
    found = []
    for text, url in anchors(html):
        target = urljoin(home, url).split('#')[0]
        if _LABEL.fullmatch(text) and urlsplit(target).hostname == urlsplit(home).hostname and not re.search(r'call|propos', target, re.I) and target.rstrip('/') != home.rstrip('/') and target not in found: found.append(target)
    return found[:3]
