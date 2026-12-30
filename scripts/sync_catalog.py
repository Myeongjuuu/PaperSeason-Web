"""Find each edition's official workshop list, then read every workshop's own dates.

1. discover: the list for a new year is looked up on the parent's official site.
2. extract:  names and links come from that list.
3. guidance: the parent's common workshop schedule covers the time before a list exists.
4. crawl:    each workshop site is read with the general rules in workshop_dates.
Failures always keep the last verified values.
"""
import argparse
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from datetime import date, datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

from sync_dates import fetch
import submission
import workshop_lists
from workshop_dates import DATE, cfp_links, date_of, day_of, extract as extract_dates, read, tidy

ROOT = Path(__file__).resolve().parents[1]
# {year} addresses are the organisers' own stable patterns; blogs need a search.
FAMILIES = [
    {'parent': 'NeurIPS', 'parser': 'neurips', 'blog': 'https://blog.neurips.cc', 'dates': 'https://neurips.cc/Conferences/{year}/Dates', 'field': 'ML'},
    {'parent': 'ICLR', 'parser': 'iclr', 'blog': 'https://blog.iclr.cc', 'dates': 'https://iclr.cc/Conferences/{year}/Dates', 'field': 'ML'},
    {'parent': 'ICML', 'parser': 'icml', 'blog': 'https://blog.icml.cc', 'dates': 'https://icml.cc/Conferences/{year}/Dates', 'field': 'ML'},
    {'parent': 'AAAI', 'parser': 'aaai', 'list': 'https://aaai.org/conference/aaai/aaai-{yy}/workshop-program/', 'field': 'AI'},
    {'parent': 'CVPR', 'parser': 'cvpr', 'list': 'https://cvpr.thecvf.com/Conferences/{year}/Workshops', 'dates': 'https://cvpr.thecvf.com/Conferences/{year}/Dates', 'field': 'CV'},
    {'parent': 'ICCV', 'parser': 'cvpr', 'list': 'https://iccv.thecvf.com/Conferences/{year}/Workshops', 'dates': 'https://iccv.thecvf.com/Conferences/{year}/Dates', 'field': 'CV'},
    {'parent': 'ECCV', 'parser': 'cvpr', 'list': 'https://eccv.ecva.net/Conferences/{year}/Workshops', 'dates': 'https://eccv.ecva.net/Conferences/{year}/Dates', 'field': 'CV'},
    {'parent': 'ACL', 'parser': 'acl', 'list': 'https://{year}.aclweb.org/program/workshops/', 'field': 'NLP'},
    {'parent': 'EACL', 'parser': 'eacl', 'list': 'https://{year}.eacl.org/program/workshops/', 'field': 'NLP'},
    {'parent': 'NAACL', 'parser': 'eacl', 'list': 'https://{year}.naacl.org/program/workshops/', 'field': 'NLP'},
    {'parent': 'EMNLP', 'parser': 'eacl', 'list': 'https://{year}.emnlp.org/program/workshops/', 'field': 'NLP'},
    # `list` may name several known addresses; `home` is searched for a link when none of them answers.
    {'parent': 'COLM', 'parser': 'cvpr', 'list': 'https://colm.cc/Conferences/{year}/Workshops', 'dates': 'https://colm.cc/Conferences/{year}/Dates', 'field': 'NLP'},
    {'parent': 'AISTATS', 'parser': 'cvpr', 'list': 'https://virtual.aistats.org/Conferences/{year}/Workshops', 'dates': 'https://virtual.aistats.org/Conferences/{year}/Dates', 'field': 'ML'},
    {'parent': 'UAI', 'parser': 'h2', 'list': 'https://www.auai.org/uai{year}/workshops', 'home': 'https://www.auai.org/uai{year}/', 'field': 'ML'},
    {'parent': 'IJCAI', 'parser': 'table', 'list': 'https://{year}.ijcai.org/accepted-workshops/', 'home': 'https://{year}.ijcai.org/', 'field': 'AI'},
    {'parent': 'ICRA', 'parser': 'table', 'list': 'https://{year}.ieee-icra.org/program/workshops-and-tutorials/', 'home': 'https://{year}.ieee-icra.org/', 'field': 'Robotics'},
    {'parent': 'IROS', 'parser': 'embedded', 'list': 'https://{year}.ieee-iros.org/program/workshops-tutorials/', 'home': 'https://{year}.ieee-iros.org/', 'field': 'Robotics'},
    {'parent': 'CoRL', 'parser': 'links', 'list': 'https://www.corl.org/program/workshops', 'field': 'Robotics'},
    {'parent': 'ICASSP', 'parser': 'numbered', 'list': 'https://{year}.ieeeicassp.org/satellite-workshops/', 'home': 'https://{year}.ieeeicassp.org/', 'field': 'Speech'},
    {'parent': 'INTERSPEECH', 'parser': 'auto', 'list': ['https://interspeech{year}.org/program/satellite-events/', 'https://interspeech{year}.org/program/satellite_events/'], 'home': 'https://interspeech{year}.org/', 'field': 'Speech'},
    {'parent': 'MICCAI', 'parser': 'table', 'list': 'https://conferences.miccai.org/{year}/en/workshops.asp', 'home': 'https://conferences.miccai.org/{year}/en/', 'field': 'BiomedicalImaging'},
    {'parent': 'ISBI', 'parser': 'h2', 'list': 'https://biomedicalimaging.org/{year}/workshops/', 'home': 'https://biomedicalimaging.org/{year}/', 'field': 'BiomedicalImaging'},
    {'parent': 'EMBC', 'parser': 'h3', 'list': 'https://embc.embs.org/{year}/pre-conference-workshops/', 'home': 'https://embc.embs.org/{year}/', 'field': 'BiomedicalEngineering'},
    {'parent': 'BHI', 'parser': 'h3', 'list': 'https://bhi.embs.org/{year}/program/workshops-1/', 'home': 'https://bhi.embs.org/{year}/', 'field': 'BiomedicalEngineering'},
    {'parent': 'COSYNE', 'parser': 'organizers', 'list': 'https://www.cosyne.org/workshops-program', 'field': 'ComputationalNeuroscience'},
    {'parent': 'CCN', 'parser': 'h2', 'list': 'https://{year}.ccneuro.org/satellite-events/', 'home': 'https://{year}.ccneuro.org/', 'field': 'ComputationalNeuroscience'},
    {'parent': 'CNS*', 'parser': 'sched', 'list': 'https://cns{year}.sched.com/overview/type/Workshop', 'field': 'ComputationalNeuroscience'},
    {'parent': 'OHBM', 'parser': 'auto', 'home': 'https://humanbrainmapping.org/ohbm-{year}/', 'field': 'Neuroscience'},
    {'parent': 'SfN', 'parser': 'auto', 'home': 'https://www.sfn.org/meetings/neuroscience-{year}', 'field': 'Neuroscience'},
    {'parent': 'BCI Meeting', 'parser': 'auto', 'home': 'https://bcisociety.org/bci-meeting/', 'field': 'BCI'},
    {'parent': 'Winter BCI', 'parser': 'auto', 'home': 'https://brain.korea.ac.kr/bci{year}/', 'field': 'BCI'},
]
TOPICS = [
    ('Speech', r'speech|spoken|audio|music|acoustic|\bvoice'),
    ('BCI', r'brain.computer|\bBCI\b|\bEEG\b'),
    ('ComputationalNeuroscience', r'\bneuro(?!-?symbolic)|\bbrain|cognitive (?:model|science|neuro)'),
    ('BiomedicalImaging', r'medical (?:imag|vision)|biomedical (?:imag|vision)|radiolog|patholog|surg(?:ery|ical)|imaging.{0,20}clinical'),
    ('Robotics', r'\brobot|embodied|physical ai|manipulation|autonomous driving|\bdriving\b|humanoid'),
    ('Science', r'\bai (?:for|4) ?science|ai4science|ai4mat|climate|material|chemi|molecul|protein|genom|drug|physics|weather|earth|remote sensing|ecolog|astro|scientific discovery'),
    ('NLP', r'\bNLP\b|natural language|computational linguistic|language model|\bLLMs?\b|translation|multilingual|low.resource language'),
    ('CV', r'computer vision|\bvision\b|visual|\bimage|\bvideo|\b3D\b|segmentation|pixel|rendering'),
]
BROAD = {'ML', 'AI'}


def topic(title, field):
    """A filter category from the workshop's own title; otherwise its parent's field."""
    for name, pattern in TOPICS:
        # Language and vision are the norm inside NLP and vision venues, not a separate topic.
        if name in ('NLP', 'CV') and field not in BROAD: continue
        if re.search(pattern, title, re.I): return name
    return field


def plain(s): return re.sub(r'\s+', ' ', unescape(re.sub('<[^>]+>', ' ', s))).strip()


def anchors(s): return [(plain(t), unescape(u)) for u, t in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', s, re.I | re.S)]


def _announced(html, marker):
    """List or table entries after the announcement's own heading."""
    start = re.search(marker, html, re.I)
    part = html[start.end():] if start else ''
    part = re.split(r'Related Posts|id="comments"|<footer\b', part, maxsplit=1, flags=re.I)[0]
    rows = []
    for tag in ('table', 'ol', 'ul'):
        for block in re.findall(rf'<{tag}\b[^>]*>(.*?)</{tag}>', part, re.I | re.S):
            # Menus link inside the same site; workshops have their own.
            rows += [(t, u) for t, u in anchors(block) if len(t) >= 8 and not re.search(r'blog\.|/(?:category|tag|author)/|mailto:', u)]
        if len(rows) >= 3: break
    return rows


def extract(config, html):
    """[{id, title, url}] from one official list page."""
    mode = config['parser']; items = []; source = config['source']
    if mode in workshop_lists.READERS: items = [] if workshop_lists.is_call(html) else workshop_lists.READERS[mode](html, source)
    elif mode == 'neurips':
        start = html.find('Accepted workshops'); part = html[start:] if start >= 0 else ''
        for block in re.findall(r'<ol\b[^>]*>(.*?)</ol>', part, re.I | re.S): items += anchors(block)
        items = items or _announced(html, r'accepted workshops|<h[12][^>]*>[^<]*workshops')
    elif mode == 'iclr':
        start = html.find('Accepted Workshops at ICLR'); part = html[start:] if start >= 0 else ''
        block = re.search(r'<table\b[^>]*>(.*?)</table>', part, re.I | re.S)
        if block: items = anchors(block[1])
        items = items or _announced(html, r'<h[12][^>]*>[^<]*workshops')
    elif mode == 'icml':
        start = re.search(r'<h[23][^>]*>\s*(?:<[^>]+>)*Workshops(?:</[^>]+>)*\s*</h[23]>', html, re.I)
        part = html[start.end():] if start else ''
        end = part.find('Related Posts'); part = part[:end] if end >= 0 else part
        for block in re.findall(r'<(?:ol|ul)\b[^>]*>(.*?)</(?:ol|ul)>', part, re.I | re.S):
            for row in re.findall(r'<li\b[^>]*>(.*?)</li>', block, re.I | re.S):
                links = anchors(row); items.append((plain(row), links[0][1] if links else source))
        items = items or _announced(html, r'<h[12][^>]*>[^<]*workshops')
    elif mode == 'cvpr':
        for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', html, re.I | re.S):
            cells = re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.I | re.S)
            if len(cells) < 3: continue
            title = re.search(r'<strong[^>]*>(.*?)</strong>', cells[0], re.I | re.S)
            if not title: continue
            links = anchors(cells[0]); items.append((plain(title[1]), links[0][1] if links else source))
    elif mode == 'aaai':
        for title, url in anchors(html):
            name = re.match(r'W\d+:\s*(.+)', title)
            if name: items.append((re.sub(r'\s+(?:AM|PM) Half Day Workshop$', '', name[1]), url))
    else:
        level = '5' if mode == 'acl' else '3'
        for body in re.findall(r'<h' + level + r'\b[^>]*>(.*?)</h' + level + r'>', html, re.I | re.S):
            links = anchors(body); title = plain(body)
            if title and 'workshop' in title.lower() or (title and mode == 'eacl'): items.append((title, links[0][1] if links else source))
        if not items:
            # Early lists are a plain title/duration table without sites.
            for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', html, re.I | re.S):
                cells = re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.I | re.S)
                if len(cells) >= 2 and re.fullmatch(r'(?:\d+(?:\.5)?|half|full|one|two)[ -]?days?', plain(cells[1]), re.I):
                    links = anchors(cells[0]); items.append((plain(cells[0]), links[0][1] if links else source))
    result = []; seen = set()
    for title, url in items:
        url = urljoin(source, url.strip())
        if not url.startswith(('https://', 'http://')) or len(title) < 3: continue
        identity = f"{config['parent']}:{config['year']}:{url}:{title}"
        if identity in seen: continue
        seen.add(identity); result.append({'id': hashlib.sha256(identity.encode()).hexdigest()[:16], 'title': title, 'url': url})
    return result


def announcement(posts, year):
    """The accepted-workshop post of one year among an official blog's search results."""
    for post in posts:
        title = plain(post['title']['rendered'])
        if not re.search(rf'\b{year}\b', title) or not re.search(r'\bworkshops\b', title, re.I): continue
        core = re.sub(r'\s+(?:and|&)\s+affinity workshops', '', title, flags=re.I)
        if re.search(r'affinity|proposal|guidance|call for|newsletter|mentor|tutorial|review', core, re.I): continue
        return post['link']
    return None


def names_edition(html, parent, year):
    headings = ' '.join(read(html).headings)
    return bool(re.search(rf'\b{re.escape(parent)}\b.{{0,8}}\b(?:20)?{year % 100}\b|\b{year} (?:accepted )?workshops', headings, re.I)) and not re.search(rf'\b{re.escape(parent)}[ -]*(?!{year})20\d\d\b', headings, re.I)


def confirms_edition(html, family, year):
    """names_edition, or for sites that name the edition only in the running text, that text."""
    parent = family['parent']
    if names_edition(html, parent, year): return True
    page = read(html); headings = ' '.join(page.headings)
    if family['parser'] not in workshop_lists.READERS or re.search(rf'\b(?!{year})20\d\d\b', headings): return False
    # The address of one edition, whose title gives the same year, needs no venue name.
    known = family.get('list', family.get('home', '')); known = known if isinstance(known, str) else known[0]
    return '{year}' in known and str(year) in headings or bool(re.search(rf'\b{re.escape(parent)}\W{{0,3}}{year}', ' '.join(page.lines), re.I))


def matched(old, items, source):
    """Give each listed workshop the id it already had, even after its address or title changed.

    Readers save workshops by id, so a new id would drop their star and the date history.
    Only an unambiguous match counts; two candidates mean a separate workshop.
    """
    def key(title): return re.sub(r'\W+', ' ', title.lower()).strip()
    def address(i): return None if i['url'].split('#')[0] == source else re.sub(r'^https?://(?:www\.)?', '', i['url']).rstrip('/').lower()
    ids = {i['id'] for i in old}; left = [i for i in old if i['id'] not in {n['id'] for n in items}]; out = {}
    waiting = [n for n in items if n['id'] not in ids]
    def pair(same):
        for n in list(waiting):
            hits = [o for o in left if same(o, n)]
            if len(hits) == 1 and sum(same(hits[0], m) for m in waiting) == 1:
                out[n['id']] = hits[0]['id']; left.remove(hits[0]); waiting.remove(n)
    pair(lambda o, n: key(o['title']) == key(n['title']))
    pair(lambda o, n: address(o) is not None and address(o) == address(n))
    pair(lambda o, n: SequenceMatcher(None, key(o['title']), key(n['title'])).ratio() >= .9)
    return [{**n, 'id': out.get(n['id'], n['id'])} for n in items]


def copied(items, groups, parent):
    """True when a 'new' list is still last year's page under a new address."""
    urls = {i['url'].rstrip('/') for i in items}; titles = {i['title'].lower() for i in items}
    for g in groups:
        if g['parent'] != parent or not g['items']: continue
        same = sum(i['url'].rstrip('/') in urls and i['url'] != g['source'] or i['title'].lower() in titles for i in g['items'])
        if same >= max(2, len(items) * .4): return True
    return False


def text(url, get): return get(url)[0].decode('utf-8', errors='replace')


def find_list(family, year, get):
    """(address, page) of the first official address that holds this edition's list."""
    if 'blog' in family: url = find_source(family, year, get); return url, text(url, get)
    known = family.get('list', []); known = [known] if isinstance(known, str) else known
    tried = []; problem = None
    def attempt(url):
        nonlocal problem
        if url in tried: return None
        tried.append(url)
        try:
            html = text(url, get)
            if not confirms_edition(html, family, year): raise ValueError('Page does not name this edition')
            if extract({**family, 'year': year, 'source': url}, html): return url, html
            raise LookupError('Official list has no workshops yet')
        except Exception as exc: problem = problem or exc
    for url in known:
        found = attempt(url.format(year=year, yy=year % 100))
        if found: return found
    if 'home' in family:
        home = family['home'].format(year=year)
        try: page = text(home, get)
        except Exception as exc: page = ''; problem = problem or exc
        for url in workshop_lists.list_links(page, home):
            found = attempt(url)
            if found: return found
    raise problem or LookupError('No workshop list linked from the official site yet')


def find_source(family, year, get):
    posts = json.loads(text(f"{family['blog']}/wp-json/wp/v2/posts?search=workshops+{year}&per_page=30&_fields=date,link,title", get))
    link = announcement(posts, year)
    if not link: raise LookupError('Accepted-workshop announcement not published yet')
    if urlsplit(link).hostname != urlsplit(family['blog']).hostname: raise ValueError('Announcement is not on the official blog')
    return link


_GUIDE = [('paper', r'suggested submission (?:date|deadline) for workshop contributions'),
          ('notification', r'(?:workshop )?mandatory (?:accepted paper|accept ?/ ?reject) notification(?: date)?|universal notification deadline for all submissions to individual \w+ workshops')]
_SPAN = re.compile(r'^(?:(?:mon|tue|wed|thu|fri|sat|sun)\w*\s+)?([a-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?'
                   r'(?:\s*(?:-|–|through|to)\s*(?:(?:mon|tue|wed|thu|fri|sat|sun)\w*\s+)?(?:the\s+)?(?:([a-z]{3,9})\s+)?(\d{1,2})(?:st|nd|rd|th)?)?(?:,?\s*(20\d\d))?$', re.I)


def guidance(html, year, url):
    """The parent's own common workshop dates, never a workshop's individual deadline."""
    from workshop_dates import MONTHS, value_of
    lines = read(html).lines; found = {}
    title = ' '.join(read(html).headings)
    for line in lines:
        cells = [c.strip() for c in line.split('|')]
        for stage, label in _GUIDE:
            if re.fullmatch(label, cells[0], re.I):
                days = {date_of(m) for m in DATE.finditer(line)} - {None}
                if len(days) == 1:
                    first, last = days.pop(); value = value_of(stage, first, last, line)
                    if value and abs(first.year - year) <= 1: found[stage] = {'stage': stage, 'label': cells[0], 'source': url, 'evidence': line[:240], **value}
        # Meeting tables omit the year only because the page heading states it.
        if re.fullmatch(r'workshops?(?: ?(?:and|&) ?(?:tutorials|competitions))?', cells[0], re.I) and len(cells) >= 2:
            m = _SPAN.match(cells[1])
            if not m or not (m[5] or re.search(rf'\b{year}\b', title)): continue
            try:
                first = date(int(m[5] or year), MONTHS[m[1][:3].lower()], int(m[2]))
                last = date(first.year, MONTHS[(m[3] or m[1])[:3].lower()], int(m[4])) if m[4] else first
            except (KeyError, ValueError): continue
            days = {'stage': 'conference', 'label': 'Workshops', 'source': url, 'evidence': line[:240], 'date': first.isoformat(), 'end': last.isoformat()}
            if first.year == year and first <= last: found.setdefault('conference', days)
        m = re.search(r'workshops?[^:]{0,40}\bdates?\s*:\s*(.+)', line, re.I)
        found_dates = [date_of(d) for d in DATE.finditer(m[1])] if m else []
        if len(found_dates) == 1 and found_dates[0] and found_dates[0][0].year == year:
            found.setdefault('conference', {'stage': 'conference', 'label': 'Workshops', 'source': url, 'evidence': line[:240], 'date': found_dates[0][0].isoformat(), 'end': found_dates[0][1].isoformat()})
    if 'paper' in found and 'notification' in found and day_of(found['notification']) <= day_of(found['paper']): return []
    return [found[s] for s in ('paper', 'notification', 'conference') if s in found]


def aaai_details(program, details, year, url):
    """AAAI publishes each workshop's day on one page and its CFP on another."""
    days = {}; day = None; numbers = {}
    for title, link in anchors(program):
        w = re.match(r'W(\d+):', title)
        if w: numbers[urljoin(url, link)] = w[1]
    for heading, body in re.findall(r'<h2\b[^>]*>(.*?)</h2>(.*?)(?=<h2\b|\Z)', program, re.I | re.S):
        m = re.fullmatch(r'(\w+day),\s+(\w+)\s+(\d{1,2})', plain(heading))
        if not m: continue
        try: day = datetime.strptime(f'{m[2]} {m[3]} {year}', '%B %d %Y').date()
        except ValueError: continue
        # The weekday confirms that a heading without a year belongs to this edition.
        if day.strftime('%A').lower() != m[1].lower(): continue
        for title, _ in anchors(body):
            w = re.match(r'W(\d+):', title)
            if w: days[w[1]] = {'stage': 'conference', 'label': 'Workshop', 'source': url, 'evidence': f'{plain(heading)} · {title}'[:240], 'date': day.isoformat(), 'end': day.isoformat()}
    parts = re.split(r'<h1\b[^>]*>\s*(?:<[^>]+>\s*)*W(\d+):', re.split(r'<footer\b|<aside\b', details)[0])
    return days, dict(zip(parts[1::2], parts[2::2])), numbers


def merge(old, new, now):
    """Replace stages that are published now; keep the rest and remember every move."""
    if not new: return old
    stages = {r['stage'] for r in new}; out = [r for r in old if r['stage'] not in stages]
    for stage in stages:
        before = [r for r in old if r['stage'] == stage]; after = [r for r in new if r['stage'] == stage]
        for r in after:
            same = [b for b in before if b['label'].lower() == r['label'].lower()] or (before if len(before) == len(after) == 1 else [])
            if len(same) == 1:
                b = same[0]
                if day_of(b) != day_of(r):
                    r = {**r, 'previous': day_of(b), 'change_kind': 'extended' if day_of(r) > day_of(b) else 'advanced', 'changed_at': now}
                else:
                    r = {**r, **{k: b[k] for k in ('previous', 'change_kind', 'changed_at') if k in b}}
                    if b.get('at') and r.get('on'): r['at'] = b['at']; r['original'] = b['original']; r.pop('on')
            out.append(r)
    return sorted(out, key=day_of)


def crawl(item, year, meeting, get, parent='', guide=None):
    """(status, dates, message, why no deadline) from a workshop site and, if needed, its CFP pages.

    `guide` collects what each page says about submitting.
    """
    notes = set()
    try: page = text(quote(item['url'], safe=":/?&=#%~+@!$,;'()*"), get)
    except Exception as exc: return 'error', [], str(exc)[:120], 'unreachable'
    found = extract_dates(page, item['url'], year, meeting, notes); have = {r['stage'] for r in found}
    parts = [submission.find(page, item['url'], parent, year)] if guide is not None else []
    complete = guide is None or {'links', 'items'} <= set(parts[0])
    if not complete or not {'paper', 'notification', 'conference'} <= have:
        for link in cfp_links(page, item['url']):
            try: more_page = text(link, get); more = extract_dates(more_page, link, year, meeting, notes)
            except Exception: continue
            if guide is not None: parts.append(submission.find(more_page, link, parent, year))
            new = [r for r in more if r['stage'] not in have]
            found += new; have |= {r['stage'] for r in new}
    if guide is not None: guide.append(submission.combine(parts))
    first = lambda s: min((day_of(r) for r in found if r['stage'] == s), default=None)
    # Pages of one site can lag behind each other; an impossible order is not a schedule.
    if first('paper') and first('notification') and first('notification') < first('paper'): return 'unclear', [r for r in found if r['stage'] == 'conference'], '', 'conflict'
    why = 'conflict' if 'conflict' in notes else 'unreadable' if 'unreadable' in notes else 'not_stated'
    return ('published' if have - {'conference'} else 'partial' if have else 'not_found'), sorted(found, key=day_of), '', why


def waiting_page(family, year):
    known = family.get('dates') or family.get('home') or family.get('list') or family.get('blog')
    return (known if isinstance(known, str) else known[0]).format(year=year, yy=year % 100)


def mark_over(groups, meetings):
    """An edition without known days is over once only a later one is registered."""
    for g in groups:
        later = any(name == g['parent'] and year > g['year'] for name, year in meetings)
        if g['items'] and not g.get('meeting') and later and (g['parent'], g['year']) not in meetings: g['over'] = True
        else: g.pop('over', None)


def finished(group, today):
    if group.get('over'): return True
    end = (group.get('meeting') or {}).get('end') or f"{group['year']}-12-31"
    return end < today.isoformat()


def refresh(old, venues, get, now, workers=12):
    """Build the next catalog from the previous one. `get(url) -> (bytes, type)`."""
    today = date.fromisoformat(now[:10]); groups = [g for g in old.get('groups', []) if g['year'] >= today.year - 1]; report = []
    meetings = {(v['name'], v['year']): v.get('milestones', {}).get('conference', {}) for v in venues if v.get('kind') != 'workshop'}
    known = {(g['parent'], g['year']): g for g in groups}
    jobs = [(f, y) for f in FAMILIES for y in (today.year, today.year + 1)]

    def lookup(job):
        family, year = job; prior = known.get((family['parent'], year)); entry = {'parent': family['parent'], 'year': year}
        meeting = {k: v for k, v in meetings.get((family['parent'], year), {}).items() if k in ('date', 'end')}
        meeting = meeting or (prior or {}).get('meeting') or {}
        group = {**(prior or {'items': []}), 'parent': family['parent'], 'year': year, 'parser': family['parser'], 'meeting': meeting}
        common = []
        if 'dates' in family and not finished(group, today):
            url = family['dates'].format(year=year)
            try: common = guidance(text(url, get), year, url)
            except Exception: pass
        source = (prior or {}).get('source'); details = None
        if prior and prior['items'] and finished(group, today): return {**entry, 'status': 'finished'}, group, common, details
        try:
            had = prior['items'] if prior else []
            if source and had: html = text(source, get)
            else: source, html = find_list(family, year, get)
            config = {**family, 'year': year, 'source': source}
            # An address without a year moves on to the next edition; its list then belongs to that one.
            if (not had or str(year) not in source and f'{year % 100}' not in urlsplit(source).path) and not confirms_edition(html, family, year): raise ValueError('Page does not name this edition')
            items = extract(config, html); common = common or guidance(html, year, source)
            if family['parser'] == 'aaai' and items: details = aaai_details(html, text(urljoin(source, 'list/'), get), year, source)
            if family['parser'] == 'numbered' and items: details = workshop_lists.numbered_details(html, year, source)
            entry.update(source=source)
            if not items: raise LookupError('Official list has no workshops yet')
            # Half a list is a page that failed to load, not half the workshops withdrawn.
            if len(had) >= 6 and len(items) * 2 < len(had): raise ValueError('Official list is suddenly much shorter')
            items = matched(had, items, source)
            ids = {i['id']: i for i in had}
            group.update(source=source, checked_at=now, status='synced', added=len({i['id'] for i in items} - set(ids)), removed=len(set(ids) - {i['id'] for i in items}),
                         items=[{**ids.get(i['id'], {}), **i} for i in items])
            group.pop('message', None)
            entry['status'] = 'listed'
        except Exception as exc:
            entry.update(status='error' if group['items'] else 'waiting', message=str(exc)[:180])
            if group['items']: group.update(status='error', message=str(exc)[:180], checked_at=now)
            else: group.update(source=waiting_page(family, year), checked_at=now, status='waiting')
        return entry, group, common, details

    with ThreadPoolExecutor(workers) as pool: results = list(pool.map(lookup, jobs))
    for entry, group, common, details in results:
        key = (group['parent'], group['year'])
        if key not in known and group['items'] and copied(group['items'], groups, group['parent']):
            entry.update(status='waiting', message='New address still shows another edition\'s list'); group.update(items=[], status='waiting'); common = []
        group['guidance'] = merge(group.get('guidance', []), common, now)
        # The parent's workshop days are a better edition check than its main programme.
        report.append(entry)
        # A registered edition is shown as awaited, so readers see that it is being watched.
        if not group['items'] and not group['guidance'] and (key not in meetings or finished(group, today)):
            if key in known: groups.remove(known[key])
            continue
        group['_details'] = details
        if key in known: groups[groups.index(known[key])] = group
        else: groups.append(group)

    mark_over(groups, meetings)
    work = []
    for g in groups:
        details = g.pop('_details', None); field = next((f['field'] for f in FAMILIES if f['parent'] == g['parent']), 'ML')
        days = [r for r in g.get('guidance', []) if r['stage'] == 'conference']
        spans = [x for x in (g.get('meeting') or {}, days[0] if days else {}) if x.get('date')]
        meeting = {'date': min(x['date'] for x in spans), 'end': max(x.get('end', x['date']) for x in spans)} if spans else None
        for i in g['items']:
            i['field'] = topic(i['title'], field)
            if i.get('site_checked') and finished(g, today): continue
            work.append((g, i, meeting, details))

    def one(job):
        g, i, meeting, details = job; guide = None if finished(g, today) else []
        answer = visit(g, i, meeting, details, guide)
        return (*answer, submission.combine(guide or []))

    def visit(g, i, meeting, details, guide):
        if details:
            days, sections, numbers = details; number = numbers.get(i['url'])
            section = sections.get(number, ''); base = extract_dates(section, i['url'], g['year'], meeting) if section else []
            base = [r for r in base if r['stage'] != 'conference'] + ([days[number]] if number in days else [])
            # The workshop's own site can carry a later extension than the parent's copy.
            site = i['url'] if number and workshop_lists.is_site(i['url'], g['source']) else next((u for t, u in reversed(anchors(section)) if urlsplit(u).scheme in ('http', 'https') and not re.search(r'aaai\.org|wordpress\.org|openreview|easychair|cmt3|overleaf|google\.com/maps|cmsworkshops|cdn-cgi|forms\.gle|docs\.google|linkedin|scholar|twitter|x\.com|github\.com|arxiv|doi\.org', u)), None)
            why = 'not_stated'
            copy = submission.find(section, i['url'], g['parent'], g['year']) if section and guide is not None else None
            if site:
                i['site'] = site; status, own, message, why = crawl({'url': site}, g['year'], meeting, get, g['parent'], guide); stages = {r['stage'] for r in own if r['stage'] != 'conference'}
                base = [r for r in base if r['stage'] not in stages] + [r for r in own if r['stage'] in stages]
            # The parent's copy of the call fills only what the workshop's own site leaves out.
            if copy: guide.append(copy)
            return ('published' if {r['stage'] for r in base} - {'conference'} else 'partial' if base else 'not_found'), sorted(base, key=day_of), '', why
        if i['url'].split('#')[0] == g['source']: return 'no_site', [], '', 'no_site'
        return crawl(i, g['year'], meeting, get, g['parent'], guide)

    with ThreadPoolExecutor(workers) as pool: answers = list(pool.map(one, work))
    for (g, i, _, _), (status, dates, message, why, guide) in zip(work, answers):
        i['dates'] = merge(i.get('dates', []), dates, now)
        i.update(site_status='retained' if i['dates'] and not dates else status, site_checked=now[:10])
        i.pop('site_message', None); i.pop('missing', None)
        if not any(r['stage'] in ('abstract', 'short_abstract', 'paper') for r in i['dates']): i['missing'] = why
        if message: i['site_message'] = message
        # An unreachable site keeps what was read last time.
        if guide: i['submission'] = guide
        elif status != 'error': i.pop('submission', None)
    order = [f['parent'] for f in FAMILIES]
    groups.sort(key=lambda g: (-g['year'], order.index(g['parent']) if g['parent'] in order else 99))
    return {'checked_at': now, 'groups': groups, 'discovery': report}


def browser_copy(data):
    """What the page needs; evidence and diagnostics stay in the JSON file."""
    def slim(r): return {k: v for k, v in r.items() if k != 'evidence'}
    recent = (date.fromisoformat(data['checked_at'][:10]) - timedelta(days=2)).isoformat()
    def ahead(g, i):
        # Links are useful while something can be sent; deadlines late in the day may still be open.
        due = [day_of(r) for r in i.get('dates', []) if r['stage'] in ('abstract', 'short_abstract', 'paper')]
        return max(due) >= recent if due else not finished(g, date.fromisoformat(data['checked_at'][:10]))
    groups = []
    for g in data['groups']:
        items = [{k: v for k, v in i.items() if k in ('id', 'title', 'url', 'site', 'field', 'missing')} | {'dates': [slim(r) for r in i.get('dates', [])]} | submission.public(i.get('submission') if ahead(g, i) else None) for i in g['items']]
        groups.append({k: v for k, v in g.items() if k in ('parent', 'year', 'source', 'checked_at', 'status', 'meeting', 'over')} | {'guidance': [slim(r) for r in g.get('guidance', [])], 'items': items})
    return {'checked_at': data['checked_at'], 'groups': groups}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--render', action='store_true', help='rewrite catalog.js without any network access'); args = ap.parse_args()
    path = ROOT / 'data/workshop-catalog.json'; data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'groups': []}
    if not args.render:
        venues = json.loads((ROOT / 'data/conferences.json').read_text(encoding='utf-8')); now = datetime.now(timezone.utc).isoformat(timespec='seconds')
        data = refresh(data, venues, lambda url: fetch(url, attempts=1, timeout=15), now)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (ROOT / 'catalog.js').write_text('window.WORKSHOP_CATALOG = ' + json.dumps(browser_copy(data), ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
    for g in data['groups']:
        dated = [i for i in g['items'] if any(r['stage'] != 'conference' for r in i.get('dates', []))]
        print(f"{g['parent']} {g['year']}: {len(g['items'])} workshops, {len(dated)} with deadlines, guidance {[r['stage'] + ' ' + day_of(r) for r in g.get('guidance', [])]}, {g.get('status')}")
    for e in data.get('discovery', []):
        if e['status'] not in ('listed', 'finished'): print('  -', e['parent'], e['year'], e['status'], e.get('message', ''))


if __name__ == '__main__': main()
