"""Read deadlines from any workshop site without a per-site adapter.

Every rule here prefers no date over a wrong one: a date needs an explicit year,
a recognised label and a place inside the edition it is listed under. Pages that
still describe another edition therefore yield nothing instead of last year's dates.
"""
from datetime import date, timedelta
from html.parser import HTMLParser
import re
from urllib.parse import urljoin, urlsplit

from published_time import has_clock, with_clock

MONTHS = {m: i + 1 for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}
_MONTH = (r'(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|'
          r'sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?')
_DAY = r'\d{1,2}(?:\s?(?:st|nd|rd|th)\b)?'
_JOIN = r'\s*(?:-|–|—|to|through|and|&)\s*'
_YEAR = r"(?:20\d{2}|[’'‘]\d{2})\b"
DATE = re.compile(
    rf'\b(?P<m1>{_MONTH})\s*(?P<d1>{_DAY})(?:{_JOIN}(?:(?P<m1b>{_MONTH})\s*)?(?P<d1b>{_DAY}))?\s*,?\s*(?P<y1>{_YEAR})'
    rf'|\b(?P<d2>{_DAY})(?:{_JOIN}(?P<d2b>{_DAY}))?\s*(?:of\s+)?(?P<m2>{_MONTH})\s*,?\s*(?P<y2>{_YEAR})'
    r'|\b(?P<y3>20\d{2})[-/.](?P<m3>\d{1,2})[-/.](?P<d3>\d{1,2})\b', re.I)
# A date whose day or year is still open must not be read as a deadline.
_LOOSE = re.compile(rf'\b{_MONTH}\s*\d{{1,2}}|\b\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}', re.I)

_AUTHOR_EXCLUDE = (r'challenge|competition|shared.?task|leader.?board|evaluation|test.?(?:set|phase|data)|data.?set|training data|'
                   r'\bdemos?\b|tutorial|mentor|travel|financial|scholarship|visa\b|hotel|registration|early.?bird|review|'
                   r'proposals?\b|\bopens?\b|opening|\bstarts?\b|\bbegins?\b|nominat|hackathon|\btalks?\b|slides|posters?\b|videos?\b|'
                   r'volunteer|main conference|recommended|rebuttal|\bspecial\b|journal|award|results|solution|\bcode\b|'
                   r'openreview (?:account|profile)|create|sponsor|expression of interest|\bphase\b|\bsystems?.?(?:submission|paper|desc)|\btrack launch|q ?& ?a|question|^\d+ (?:papers|submissions)')
STAGES = [
    ('camera', re.compile(r'camera.?ready|final (?:version|manuscript)s?\b|final papers? (?:due|version|upload)', re.I),
     re.compile(r'challenge|competition|shared.?task|system.?(?:paper|desc)|\bopens?\b|instructions|journal|special issue', re.I)),
    ('notification', re.compile(r'notif|\bdecisions?\b|acceptance|accept ?/ ?reject|author.{0,12}informed', re.I),
     re.compile(r'challenge|competition|shared.?task|system.?(?:paper|desc)|winner|\brate\b|demos?\b|tutorial|mentor|travel|financial|scholarship|proposal|task selection|award|journal|special issue|review(?:er)? (?:due|deadline)', re.I)),
    ('short_abstract', re.compile(r'(?:extended|short|non.?archival|1.page|one.page|2.page|two.page).{0,12}abstract', re.I),
     re.compile(_AUTHOR_EXCLUDE + r'|\bpapers?\b.{0,20}(?:and|&|/)|(?:and|&|/).{0,12}\bpapers?\b', re.I)),
    ('abstract', re.compile(r'abstracts?\b', re.I), re.compile(_AUTHOR_EXCLUDE + r'|papers?\b', re.I)),
    ('paper', re.compile(r'(?:papers?|submissions?|manuscripts?|contributions?|proceedings|archival|articles?)\b.{0,60}(?:deadlines?|due|close[sd]?|ends?|submissions?)\b|'
                         r'(?:deadlines?|due)\b.{0,40}(?:papers?|submissions?|submit|manuscripts?|contributions?)|'
                         r'^(?:papers? |full |long |workshop )*(?:submissions?|submission date|papers? submissions?|deadline)$|submit by', re.I),
     re.compile(_AUTHOR_EXCLUDE, re.I)),
    ('conference', re.compile(r'^(?:the )?(?:(?:main|in.?person|half.?day|full.?day|one.?day|neurips|icml|iclr|cvpr|eccv|iccv|acl|eacl|naacl|emnlp|aaai|colm|aistats|uai|ijcai|icra|iros|corl|icassp|interspeech|miccai|isbi|embc|bhi|ccn|cosyne)\s+)*'
                              r'workshops?(?:\s+(?:dates?|days?|event|takes place|held|will (?:be held|take place))){0,2}(?:\s+(?:on|at|in|@).{0,25})?$|'
                              r'^(?:dates? of (?:the )?workshops?|event dates?)$|workshop (?:will be held|will take place|is scheduled|takes place)', re.I),
     re.compile(r'proposal|application|submission|paper|deadline|registration|series|previous|past', re.I)),
]
_NEWS = re.compile(r'\b(?:is|are|was|were|has|have|had|been|now|announc\w*|available|online|updated?|posted|published|live|sent|welcome|congrat\w*|thanks?|due to|because|please|should)\b|!', re.I)
_WEEKDAY = r'(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*'
# Any milestone name, including those that are not collected; it only tells labels from notes.
_MILESTONE = re.compile(r'deadline|submission|submit|notif|decision|accept|camera|workshop|review|regist|call for|releas|\bopens?\b|\bstarts?\b|\bends?\b|\bdue\b|launch|competition|challenge', re.I)
_HEADINGS = re.compile(r'^(?:important|key|submission)?\s*(?:dates|timeline|schedule|deadlines)(?:\s+(?:and|&)\s+(?:dates|deadlines))?$', re.I)
_AOE_ALL = re.compile(r'\b(?:all|every|each)\b[^.]{0,60}\b(?:deadlines?|dates?|times?|submissions?)\b[^.]{0,80}(?:\bAoE\b|anywhere on earth)', re.I)
_GUIDES = re.compile(r'\b(?:submission|review(?:er)?|camera-ready|workshop)\s+(?:details|guidelines?|instructions?|information|format|policy|topics|overview|description)$', re.I)
_CHANGED = re.compile(r'extend|new\b|updated?|revised|moved|→|➜|->|=>', re.I)
ORDER = ['abstract', 'short_abstract', 'paper', 'notification', 'camera', 'conference']


class Lines(HTMLParser):
    """Visible text lines, one per block or table row, as (text, struck) runs."""
    BLOCKS = set('p div li tr h1 h2 h3 h4 h5 h6 br section article table ul ol dl dt dd header footer main aside figure'.split())
    SKIP = {'script', 'style', 'noscript', 'svg', 'template'}
    VOID = set('area base br col embed hr img input link meta source track wbr'.split())

    def __init__(self):
        super().__init__()
        self.rows = [[]]; self.links = []; self.skip = 0; self.struck = 0; self.open = []; self.anchor = None; self.row = 0; self.headings = []; self.heading = None

    def newline(self):
        if any(t.strip() for t, _ in self.rows[-1]): self.rows.append([])
        else: self.rows[-1] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in self.SKIP: self.skip += 1
        if self.skip: return
        if tag not in self.VOID:
            struck = tag in ('del', 's', 'strike') or 'line-through' in (attrs.get('style') or '')
            self.open.append((tag, struck)); self.struck += struck
        if tag == 'tr': self.row += 1
        if tag == 'tr' or tag in self.BLOCKS and not self.row: self.newline()
        if tag in ('td', 'th'): self.rows[-1].append((' | ', False))
        if tag == 'a': self.anchor = [attrs.get('href') or '', '']
        if tag in ('title', 'h1', 'h2'): self.heading = ''

    def handle_endtag(self, tag):
        if tag in self.SKIP: self.skip = max(0, self.skip - 1); return
        if self.skip: return
        if any(name == tag for name, _ in self.open):
            while True:
                name, struck = self.open.pop(); self.struck -= struck
                if name == tag: break
        if tag == 'a' and self.anchor: self.links.append(tuple(self.anchor)); self.anchor = None
        if tag in ('title', 'h1', 'h2') and self.heading is not None: self.headings.append(clean(self.heading)); self.heading = None
        if tag == 'tr': self.row = max(0, self.row - 1); self.newline()
        elif tag == 'table': self.row = 0; self.newline()
        elif tag in self.BLOCKS and not self.row: self.newline()

    def handle_data(self, data):
        if self.skip: return
        if self.anchor: self.anchor[1] += data
        if self.heading is not None: self.heading += data
        if data: self.rows[-1].append((data, self.struck > 0))


def join(parts):
    """Editors split '28' or '2026' across inline tags; other neighbours are separate words."""
    out = ''
    for part in parts:
        a, b = re.search(r'\d+$', out), re.match(r'\d+', part)
        whole = a[0] + b[0] if a and b else ''
        out += part if whole and (len(whole) <= 2 or re.fullmatch(r'20\d\d', whole)) else ' ' + part
    return out


def clean(text):
    return re.sub(r'\s+', ' ', text.replace('\u200b', '').replace('\xa0', ' ')).strip()


def read(html):
    page = Lines(); page.feed(html); page.close()
    lines = []
    for runs in page.rows:
        whole = clean(join(t for t, _ in runs)).strip('| ')
        # Struck text is a superseded date only while a current one stands beside it;
        # many sites strike the entire line once the milestone has passed.
        kept = clean(join(t for t, struck in runs if not struck)).strip('| ')
        # 'January 7 (Thu), 2027' is one complete date.
        whole, kept = (re.sub(rf'\s*\({_WEEKDAY}\.?\)\s*(?=,?\s*20\d\d)', '', x, flags=re.I) for x in (whole, kept))
        if whole: lines.append(kept if DATE.search(kept) or not DATE.search(whole) and kept else whole)
    page.lines = lines
    return page


def tidy_gap(text):
    return re.sub(rf'{_WEEKDAY}\.?,?\s*$', '', text.rstrip(' (:'), flags=re.I).rstrip()


def _month(text):
    return MONTHS[text[:3].lower()]


def _number(text):
    return int(re.match(r'\d+', text)[0])


def date_of(match):
    """(first day, last day) of one matched date, or None when impossible."""
    g = match.groupdict()
    try:
        if g['y3']: first = date(int(g['y3']), int(g['m3']), int(g['d3'])); return first, first
        year = _number(g['y1'] or g['y2']) if (g['y1'] or g['y2'])[0].isdigit() else 2000 + int((g['y1'] or g['y2'])[1:])
        if g['m1']:
            first = date(year, _month(g['m1']), _number(g['d1']))
            last = date(year, _month(g['m1b'] or g['m1']), _number(g['d1b'])) if g['d1b'] else first
        else:
            last = date(year, _month(g['m2']), _number(g['d2b'] or g['d2']))
            first = last.replace(day=_number(g['d2']))
    except ValueError:
        return None
    return (first, last) if first <= last else None


def tidy(label):
    """The label as published, without the date's punctuation, clock or weekday."""
    label = re.sub(r'\([^)]*(?:AoE|anywhere|UTC|GMT|EST|PST|CET|\d:\d\d|extended|tentative|confirmed|closed|passed)[^)]*\)', ' ', label, flags=re.I)
    label = re.sub(r'\b(?:mon|tues?|wed(?:nes)?|thur?s?|fri|sat(?:ur)?|sun)(?:day)?\b\.?,?', ' ', label, flags=re.I)
    label = re.sub(r'\b\d{1,2}[:.]\d{2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?|\bAoE\b|anywhere on earth|\b(?:UTC|GMT)(?:\s*[-+−]\s*\d+)?', ' ', label, flags=re.I)
    label = re.sub(r'[^\w\s&/()\-,.+’\']', ' ', label)
    label = re.sub(r'\s+(?:is|on|by|at|of|the|extended(?: to)?|\d{1,2}(?:\s+' + _MONTH + r')?)$', '', clean(label).strip(' -,.&/'), flags=re.I).strip(' -,.')
    if label.count('(') != label.count(')'): label = clean(re.sub(r'\([^()]*$|^[^()]*\)', ' ', label)) if label.count('(') < label.count(')') else label + ')'
    return clean(label.replace('()', ' ')).strip(' -,.')


def rank_of(label, line):
    """0: a named milestone, 1: running prose, 2: a bare "Deadline", 3: one inside a paragraph (never used)."""
    if re.fullmatch(r'(?:the )?deadline', label, re.I): return 2 if len(line) < 80 else 3
    return 1 if _NEWS.search(label) or len(line) > 260 else 0


def stage_of(label):
    if not label or len(label) > 110: return None
    label = re.sub(r'papers? (?:&|and|/) posters?', 'paper', label, flags=re.I)
    for stage, include, exclude in STAGES:
        if include.search(label): return None if exclude.search(label) else stage
    return None


_OLD_BEFORE = re.compile(r'(?:(?:extended|moved|changed|postponed|revised)\s+from|originally|previously|original(?: deadline)?:?|not)\s*(?:on\s+)?$', re.I)
_OLD_AFTER = re.compile(r'^\W*(?:\(?AoE\)?\W*)?(?:original|previous|old|superseded)\b', re.I)


def _pairs(lines, meeting=None):
    """Yield (label, first, last, evidence) for each unambiguous label/date pair."""
    singles = []
    for i, line in enumerate(lines):
        found = list(DATE.finditer(line))
        if not found or len(line) > 700: continue
        found = [m for m in found if not re.match(r'\W*(?:\w+\s)?(?:submissions? )?(?:sites? |portals? )?opens?\b', line[m.end():], re.I)]
        # A date introduced as the former one is never the current deadline.
        found = [m for m in found if not _OLD_BEFORE.search(tidy_gap(line[:m.start()])) and not _OLD_AFTER.search(line[m.end():])]
        if not found or re.match(rf'\W*{_MONTH}\s*20\d\d', line, re.I): continue
        # Only the sentence that carries the date can label it.
        before = tidy(re.split(r'(?<=[a-z)])[.!?]\s+(?=[A-Z])', line[:found[0].start()])[-1]); after = tidy(line[found[-1].end():])
        if stage_of(before) and (len(before) <= 70 or stage_of(before) and not _NEWS.search(before)):
            # Label first. Later dates either revise the same milestone or belong to the next label.
            label, dates = before, [(found[0], line[found[0].end():])]
            groups = []
            for prev, cur in zip(found, found[1:]):
                gap = line[prev.end():cur.start()]; text = tidy(gap)
                if stage_of(text) and not re.search('extend', gap, re.I): groups.append((label, dates)); label, dates = text, [(cur, '')]
                else: dates.append((cur, gap))
            groups.append((label, dates))
            for label, dates in groups:
                days = [date_of(m) for m, _ in dates]
                if None in days: continue
                if len(set(days)) > 1:
                    # '<old date> <new date>' side by side is a revision; '/', '-' or 'or' is a choice.
                    beside = all(not tidy(gap) and not re.search(r'[/|–—-]|\bor\b', gap) for _, gap in dates[1:]) and days == sorted(days) and stage_of(label) != 'conference'
                    if not _CHANGED.search(line) and not beside: continue
                    pick = max(days)
                else: pick = days[0]
                yield label, *pick, line
        elif len(found) == 2 and not before and re.search('extended from|originally|previously', line, re.I) and stage_of(tidy(re.sub(r'\(.*', '', line[found[0].end():found[1].start()]))):
            days = [date_of(m) for m in found]
            if None not in days: yield tidy(re.sub(r'\(.*', '', line[found[0].end():found[1].start()])), *max(days), line
        elif len(found) == 1 and not before and stage_of(after) and len(after) <= 70 and not _NEWS.search(after):
            yield after, *(date_of(found[0]) or (None, None)), line
        elif len(found) == 1 and len(before) <= 3 and len(after) <= 25 and not stage_of(after) and not re.search(r'original|previous|supersed|\bold\b', after, re.I):
            singles.append((i, found[0], line))
    # Label and date in separate blocks. Inside 'label, date, label, date' every date touches two
    # labels, so only the ends of a run tell whether labels come before or after their dates.
    def near(j):
        if not 0 <= j < len(lines) or len(lines[j]) > 90 or DATE.search(lines[j]): return None
        text = tidy(lines[j])
        # 'Aug 2 / Deadline extended to Aug 10' is dated news about another day.
        if re.search(r'\b(?:extended|moved|postponed|changed)\s+(?:to|until|till)\b', lines[j], re.I): return None
        return text if text and not _HEADINGS.match(text) and not _GUIDES.search(text) and _MILESTONE.search(text) and not re.search(r'[.!?]$', lines[j]) else None
    runs = []
    for single in singles:
        if runs and single[0] == runs[-1][-1][0] + 2: runs[-1].append(single)
        else: runs.append([single])
    for run in runs:
        before, after = near(run[0][0] - 1), near(run[-1][0] + 1)
        step = -1 if before and not after else 1 if after and not before else 0
        if before and after and meeting:
            # Labels at both ends: a reading that puts the workshop outside the meeting is wrong.
            fits = []
            for side in (-1, 1):
                held = [date_of(m) for i, m, _ in run if stage_of(near(i + side) or '') == 'conference']
                fits.append(None if not held else all(x and meeting[0] <= x[0] <= meeting[1] for x in held))
            step = -1 if fits in ([True, None], [True, False], [None, False]) else 1 if fits in ([None, True], [False, True], [False, None]) else 0
        if not step: continue
        for i, m, line in run:
            label = near(i + step)
            if label and stage_of(label) and date_of(m): yield label, *date_of(m), f'{label}: {line}'


_BARE = re.compile(rf'\b(?:(?P<m>{_MONTH})\s*(?P<d>\d{{1,2}})(?:st|nd|rd|th)?|(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?\s+(?P<m2>{_MONTH}))(?!\s*(?:-|–|—|to\b|or\b|and\b|&|\d|,?\s*[’\'‘]?\d))', re.I)

def complete_year(line, meeting):
    """Add the only year a date can have before a known meeting; the page must name the edition."""
    if DATE.search(line) or re.search(r'20\d\d', line): return line
    start = date.fromisoformat(meeting['date']); end = date.fromisoformat(meeting.get('end') or meeting['date'])
    def fill(m):
        for year in (end.year, end.year - 1):
            try: day = date(year, _month(m['m'] or m['m2']), int(m['d'] or m['d2']))
            except ValueError: continue
            if start - timedelta(days=330) <= day <= end:
                named = re.search(rf'\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\b', line, re.I)
                return m[0] if named and named[1].lower() != day.strftime('%a').lower() else f'{m[0]}, {year}'
        return m[0]
    return _BARE.sub(fill, line)


def value_of(stage, first, last, text, aoe_all=False):
    if stage == 'conference': return {'date': first.isoformat(), 'end': last.isoformat()}
    if first != last: return None
    # The shared clock reader expects hh:mm; seconds would hide the AM/PM marker.
    text = re.sub(r'(\d{1,2}[:.]\d{2}):\d{2}\b', r'\1', text)
    text = re.sub(r'anywhere on earth|\bA\.?O\.?E\.?\b', 'AoE', text, flags=re.I)
    if aoe_all and stage != 'notification' and not has_clock(text): text += ' AoE'
    value = with_clock(first.isoformat(), text)
    if value is None: return None
    if stage == 'notification' and 'at' in value and not has_clock(text):
        value = {'on': first.isoformat(), 'original': first.isoformat() + ' · 시각 미공개'}
    return value


def window(year, meeting=None):
    """Accepted day range for an edition; the parent meeting narrows it when known."""
    if meeting and meeting.get('date'):
        start = date.fromisoformat(meeting['date']); end = date.fromisoformat(meeting.get('end') or meeting['date'])
        return start - timedelta(days=330), start - timedelta(days=4), end + timedelta(days=4)
    return date(year - 1, 7, 1), date(year, 1, 1), date(year, 12, 31)


def day_of(item):
    return (item.get('at') or item.get('on') or item.get('date'))[:10]


def extract(html, url, year, meeting=None, notes=None):
    """Published milestones of one edition: [{stage, label, source, evidence, at|on|date}].

    `notes` collects why a submission deadline was left out, for the reader's benefit.
    """
    notes = notes if notes is not None else set()
    page = read(html); earliest, opens, closes = window(year, meeting)
    aoe_all = any(_AOE_ALL.search(x) for x in page.lines); rows = []
    titles = ' '.join(page.headings)
    if meeting and meeting.get('date') and re.search(rf'\b{year}\b|\D-?{year % 100}\b', titles) and not re.search(rf'\b(?!{year})20\d\d\b', titles):
        page.lines = [complete_year(x, meeting) for x in page.lines]
    if sum(map(len, page.lines)) < 400: notes.add('unreadable')
    for label, first, last, text in _pairs(page.lines, (opens, closes) if meeting and meeting.get('date') else None):
        if first is None: continue
        # 'TBD Author notification Test phase opens: 26 Feb' dates the other milestone of the row.
        if re.match(r'\W*TB[ADC]\b', label, re.I): continue
        stage = stage_of(label)
        # 'In the week of 9-14 March (TBD)' is an intention, not a workshop day.
        if stage == 'conference' and ((last - first).days > 3 or re.search(r'\bTB[ADC]\b|to be (?:confirmed|announced|determined)|tentative|in the week', text, re.I)): continue
        if rank_of(label, text) == 2:
            # An unnamed deadline counts only inside the list of submission dates.
            at = page.lines.index(text) if text in page.lines else 0
            if not re.search(r'important dates|key dates|submissions? open|call for papers', ' '.join(page.lines[max(0, at - 3):at]), re.I): continue
        rows.append((stage, label, first, last, text))
    # After the decisions, or beside an earlier deadline, a 'final paper' is the accepted version.
    final = lambda r: r[0] == 'paper' and re.search(r'\bfinal (?:papers?|manuscripts?|submissions? of accepted)\b', r[1], re.I)
    before = min((r[2] for r in rows if r[0] == 'notification' or r[0] == 'paper' and not final(r)), default=None)
    rows = [('camera', *r[1:]) if final(r) and before and r[2] > before else r for r in rows]
    for stage in ORDER:
        ranks = [rank_of(r[1], r[4]) for r in rows if r[0] == stage]
        if ranks: rows = [r for r in rows if r[0] != stage or rank_of(r[1], r[4]) == min(ranks) < 3]
    # A meeting day outside this edition means the site shows another year.
    meetings = [r for r in rows if r[0] == 'conference']
    if meetings and not any(opens <= r[2] <= closes for r in meetings): return []
    out = []
    for stage, label, first, last, text in rows:
        if not (opens <= first and last <= closes if stage == 'conference' else earliest <= first <= closes): continue
        value = value_of(stage, first, last, text, aoe_all)
        if value: out.append({'stage': stage, 'label': label[:110], 'source': url, 'evidence': text[:240], **value})
    return settle(out, notes)


def settle(rows, notes):
    """Merge repeats, keep separate tracks, and drop dates a site states inconsistently."""
    out = []
    for stage in ORDER:
        group = [r for r in rows if r['stage'] == stage]; by_label = {}
        for r in group: by_label.setdefault(re.sub(r'\W+', ' ', r['label'].lower()).strip(), []).append(r)
        kept = []
        for same in by_label.values():
            days = {day_of(r) for r in same}
            if len(days) > 1:
                if stage in ('abstract', 'short_abstract', 'paper'): notes.add('conflict')
                continue
            kept.append(next((r for r in same if r.get('at')), same[0]))
        days = {}
        for r in kept:
            best = days.get(day_of(r))
            if not best or (bool(r.get('at')), -len(r['label'])) > (bool(best.get('at')), -len(best['label'])): days[day_of(r)] = r
        kept = sorted(days.values(), key=day_of)
        # Beside a named paper deadline, a later unnamed one belongs to a challenge or demo.
        named = [r for r in kept if re.match(r'(?:workshop |regular |proceedings? |full )*papers? submissions? deadline', r['label'], re.I)]
        if named: kept = [r for r in kept if r in named or day_of(r) <= day_of(named[0]) or not re.fullmatch(r'(?:final )?submissions? (?:deadline|due)', r['label'], re.I)]
        # Dates this far apart come from two editions on one page; the window keeps the later one honest.
        if stage != 'conference' and kept and (date.fromisoformat(day_of(kept[-1])) - date.fromisoformat(day_of(kept[0]))).days > 100:
            kept = [r for r in kept if (date.fromisoformat(day_of(kept[-1])) - date.fromisoformat(day_of(r))).days <= 100]
        # One workshop has one meeting; several unlabelled candidates are not a schedule.
        if stage == 'conference' and len(kept) > 1 or len(kept) > 4: continue
        out += kept
    first = lambda s: min((day_of(r) for r in out if r['stage'] == s), default=None)
    paper, notice, meeting = first('paper') or first('abstract') or first('short_abstract'), first('notification'), first('conference')
    if paper and notice and notice < paper:
        notes.add('conflict'); out = [r for r in out if r['stage'] == 'conference']
    full = first('paper')
    if full: out = [r for r in out if r['stage'] != 'abstract' or day_of(r) <= full]
    if meeting:
        out = [r for r in out if r['stage'] in ('conference', 'camera') or day_of(r) <= meeting]
        # Nobody can submit in the last days before a meeting; such a match is a demo or a program note.
        limit = (date.fromisoformat(meeting) - timedelta(days=7)).isoformat()
        out = [r for r in out if r['stage'] not in ('abstract', 'short_abstract', 'paper') or day_of(r) <= limit]
    return out


_CFP = re.compile(r'call.?for|\bcfp\b|submission|submit|important.?dates|\bdates\b|deadlines?|\bpapers?\b|participat', re.I)

def cfp_links(html, url, limit=2):
    """Pages of the same workshop site that are likely to hold its dates."""
    root = urlsplit(url); parts = [p for p in root.path.split('/') if p]
    own = root.hostname.endswith(('.github.io', '.gitlab.io')) and not parts
    base = '/' if own or not parts else '/' + '/'.join(parts[:2] if root.hostname == 'sites.google.com' else parts[:-1] if '.' in parts[-1] else parts)
    found = []
    for href, text in read(html).links:
        try: target = urlsplit(urljoin(url, href.strip()))
        except ValueError: continue
        if target.scheme not in ('http', 'https') or target.hostname != root.hostname or not target.path.startswith(base): continue
        if re.search(r'\.(?:pdf|zip|png|jpe?g|docx?|pptx?|ics|mp4)$', target.path, re.I) or target.path.rstrip('/') == root.path.rstrip('/'): continue
        words = clean(text) + ' ' + target.path.rsplit('/', 1)[-1]
        if not _CFP.search(words) or re.search(r'accepted|previous|past|20[01]\d|202[0-4]', words, re.I): continue
        link = target._replace(fragment='').geturl()
        rank = 0 if re.search(r'call.?for.?(?:papers|contrib)|cfp|dates|deadline', words, re.I) else 1
        if link not in [x for _, x in found]: found.append((rank, link))
    return [x for _, x in sorted(found, key=lambda x: x[0])[:limit]]
