"""Read where and what to submit from official pages.

Only links to known submission systems are kept, and only for the edition at hand: sites often keep
last year's portal. When a page is unclear the link is left out and readers are sent to the page itself.
"""
import re
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

from workshop_dates import clean, read

SYSTEMS = [('OpenReview', r'(?:^|\.)openreview\.net$'), ('Microsoft CMT', r'^cmt3?\.research\.microsoft\.com$'), ('Softconf', r'(?:^|\.)softconf\.com$'),
           ('EasyChair', r'(?:^|\.)easychair\.org$'), ('HotCRP', r'(?:^|\.)hotcrp\.com$'), ('EDAS', r'(?:^|\.)edas\.info$'), ('PaperCept', r'(?:^|\.)papercept\.net$'),
           ('Google Forms', r'^(?:forms\.gle|docs\.google\.com)$')]
VENUES = 'neurips|iclr|icml|aaai|cvpr|iccv|eccv|eacl|naacl|emnlp|acl|colm|coling|corl'
_OTHER = re.compile(r'shared[_ -]?task|challenge|competition|proposal|reviewer|tutorial|volunteer|sign[- ]?up|feedback|interest|travel|award|nominat|dissemination|mentor|regist|attend', re.I)
_URL = re.compile(r'https?://[^\s<>"\'|)\]]+')


def unwrap(url):
    """The real target behind a Google redirect."""
    parts = urlsplit(url)
    if parts.hostname in ('www.google.com', 'google.com') and parts.path == '/url': return (parse_qs(parts.query).get('q') or [''])[0]
    return url


def portal(url, text='', parent='', year=0):
    """{'system', 'kind', 'url'} when the link is a submission page of this edition, else None."""
    try: parts = urlsplit(unwrap(url.strip()))
    except ValueError: return None
    host = (parts.hostname or '').lower(); system = next((n for n, p in SYSTEMS if re.search(p, host)), None)
    if parts.scheme not in ('http', 'https') or not system or parts.username or parts.port: return None
    words = clean(text); target = f'https://{host}{parts.path}' + (f'?{parts.query}' if parts.query else '')
    name = unquote(unquote(parts.path + '?' + parts.query))
    if system == 'OpenReview':
        group = (parse_qs(parts.query).get('id') or [''])[0]; group = unquote(group).split('&')[0].strip('/')
        if parts.path.rstrip('/') != '/group' or not re.fullmatch(r'[\w./-]+', group) or '/' not in group: return None
        name = group; target = 'https://openreview.net/group?id=' + group
        named = re.search(rf'\b({VENUES})\b', group.split('/20')[0], re.I)
        if parent and named and named[1].lower() != parent.lower() and not re.search(r'/ARR\b', group): return None
        if re.search(r'proposals?$|/(?:reviewers|authors|area_chairs|program_chairs)$', group, re.I): return None
    elif system == 'Google Forms':
        if host == 'docs.google.com' and not parts.path.startswith('/forms/'): return None
        if not re.search(r'submi', words, re.I): return None
    elif system == 'Microsoft CMT':
        if parts.path.startswith('/docs') or not parts.path.strip('/'): return None
    elif not (parts.path.strip('/') or parts.query or system == 'HotCRP'): return None
    if _OTHER.search(name) or _OTHER.search(words): return None
    if system == 'EasyChair' and parse_qs(parts.query).get('conf'): target = 'https://easychair.org/conferences/?conf=' + parse_qs(parts.query)['conf'][0]
    years = {int(y) for y in re.findall(r'(?<!\d)20[12]\d(?!\d)', name)} | {2000 + int(y) for y in re.findall(rf'(?:{VENUES})[-_]?([12]\d)(?!\d)', name, re.I)}
    if host.endswith('hotcrp.com'): years |= {int(y) for y in re.findall(r'20[12]\d', host)}
    cycle = re.search(r'/ARR(?:/|$)', name)
    if years and year not in years and not (cycle and year - 1 in years): return None
    # ACL venues take papers through ARR; their own OpenReview group receives the reviewed paper.
    commit = re.search(r'commit', name + ' ' + words, re.I) or re.search(r'/(?:ACL|EACL|NAACL|EMNLP|AACL)/20\d\d/Conference$', name)
    return {'system': system, 'kind': 'commit' if commit else 'submit', 'url': target, 'dated': bool(years)}


_NUM = {w: n for n, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve'.split())}
_N = r'(?:\d{1,2}|' + '|'.join(list(_NUM)[1:]) + ')'
_PAGES = re.compile(rf'(?<![\w.+])(?P<a>{_N})(?:\s*\(\d+\))?(?:\s*(?:-|–|—|to)\s*(?P<b>{_N}))?(?:\s*\(\d+\))?[\s-]*pages?\b(?!\s*(?:of|for)\s+(?:references|ethic|limitations|appendi|supplement))', re.I)
_PAPER = r'(?:papers?|submissions?|contributions?|articles?)'
TYPES = [('nonarchival', rf'non-archival {_PAPER}'), ('extended', r'extended abstracts?'), ('tiny', rf'tiny {_PAPER}'), ('wip', r'works?[- ]in[- ]progress(?: papers?)?|(?:in-progress|early-stage) papers?'),
         ('position', rf'(?:position|perspective|vision)(?:\s*/\s*\w+)? {_PAPER}|\bposition(?=\s*\((?:max|up|\d))'), ('demo', r'demo(?:nstration)?s?(?: papers?)?|system demonstrations?'),
         ('short', rf'short(?:er)?[\s/-]*(?:(?:archival|research|technical|workshop|\(\w+\)|/)\s*)*{_PAPER}|\(short\b[^)]*\)|\bshort(?=\s*\((?:max|up|\d))'),
         ('full', rf'(?:full|long)(?:-length)?(?:\s+(?:archival|research|technical|workshop|original))*\s+{_PAPER}|\((?:long|full)\b[^)]*\)|\b(?:long|full)(?=\s*\((?:max|up|\d))'),
         ('regular', rf'regular(?:\s+(?:research|technical))? {_PAPER}|\(regular\b[^)]*\)'),
         ('poster', r'posters?(?: papers?| abstracts?)?'), ('abstract', r'abstracts?'), ('paper', r'(?:papers?|submissions?|manuscripts?)')]
_TYPE = re.compile('|'.join(rf'(?P<{k}>(?<!\w)(?:{p})(?!\w))' for k, p in TYPES), re.I)
_SKIP = re.compile(r'camera[- ]ready|final version|accepted (?:papers|submissions)|will be (?:given|allowed|granted)|(?:one|an) (?:\w+ )?(?:additional|extra) (?:content )?page|proceedings version|reviewers? (?:will|are)|20[12]\d edition|publication fee|over-?length', re.I)


_SENTENCE = re.compile(r'(?<=[a-z) ])[.!?]\s+(?=[A-Z])')


def _least(text, m):
    """'at least 5 pages' is not a limit."""
    return bool(re.search(r'\b(?:min(?:imum)?\.?|at least)(?: of)?\s*$', text[:m.start()], re.I))


def items(lines):
    """[{'type', 'max', 'min'?, 'refs'?, 'evidence'}] — page limits stated next to a kind of paper."""
    out = {}
    def add(kind, m, sentence):
        value = [int(x) if x.isdigit() else _NUM[x.lower()] for x in (m['a'], m['b']) if x]
        if not 1 <= max(value) <= 30 or value != sorted(value): return
        refs = 'excluded' if re.search(r'exclu\w+ (?:of )?(?:\w+,? ){0,3}(?:references|bibliograph)|not includ\w+ (?:the )?references|(?:unlimited|additional|extra)[^.]{0,30}references|references (?:do not|are not|don.t)|plus references|\+ references|no (?:page )?limit[^.]{0,30}references', sentence, re.I) else 'included' if re.search(r'includ\w+ (?:\w+,? ){0,4}references', sentence, re.I) else None
        if re.match(r'\s*(?:in total|total|overall)\b', sentence.split(m[0], 1)[-1], re.I): refs = 'included'
        # '7 pages of main content & 9 pages including references': the smaller number is content only.
        if refs == 'included' and re.match(r'\s*(?:of\s+)?(?:\w+\s+)?(?:content|text)\b', sentence[m.end():] if sentence[m.start():m.end()] == m[0] else sentence.split(m[0], 1)[-1], re.I): refs = None
        row = {'type': kind, 'max': value[-1], **({'min': value[0]} if len(value) > 1 and value[0] < value[1] else {}), **({'refs': refs} if refs else {}), 'evidence': sentence[:180]}
        out.setdefault(kind, []).append(row)
    before = []
    joined = re.compile(r'[\s/,&+]*(?:(?:and|or)\b(?:\s+an?\b)?)?[\s/,&+]*', re.I)
    for line in lines:
        # 'Short papers: research or position papers of up to 4 pages' is about short papers.
        head, at = [], len(line) - len(line.lstrip(' +•*–-'))
        while m := _TYPE.match(line, at):
            head.append(m.lastgroup); gap = joined.match(line, m.end())
            if gap.end() == m.end() or not _TYPE.match(line, gap.end()): at = m.end(); break
            at = gap.end()
        titled = bool(head) and head != ['paper'] and bool(re.match(r'\s*(?:[:—–|·]|\((?!max|up|\d)[^)]*\)\s*[:—–]|\s-\s|$)', line[at:]))
        if titled:
            first = next((m for m in _PAGES.finditer(line) if not _least(line, m)), None)
            limits = [m for m in _PAGES.finditer(line) if not _least(line, m)]
            # 'abstracts (2-page) or papers (up to 8-page)' states two limits; '7 pages & 9 pages including references' one.
            extra = [m for m in limits[1:] if (m['b'] or m['a']) != (first['b'] or first['a']) and not re.match(r'\W*(?:\w+\W+){0,2}(?:includ|total)', line[m.end():], re.I) and not re.search(r'(?:plus|additional|extra)\W+(?:\w+\W+){0,3}$', line[:m.start()], re.I)]
            if first and extra and not any(_TYPE.search(line[first.end():m.start()]) for m in extra): continue
            if first and not _SKIP.search(line[:first.end()]) and not extra:
                scope = next((x for x in _SENTENCE.split(line) if first[0] in x), line)
                for kind in head: add(kind, first, scope)
                before = []; continue
            if first is None: before = head if len(line) <= 60 else []; continue
        for sentence in _SENTENCE.split(line):
            if len(sentence) > 600 or _SKIP.search(sentence): continue
            tokens = sorted([(m.start(), m.end(), 'P', m) for m in _PAGES.finditer(sentence) if not _least(sentence, m)] + [(m.start(), m.end(), m.lastgroup, m) for m in _TYPE.finditer(sentence)], key=lambda t: t[0])
            used = set()
            # 'A short paper or a demo, which presents work in progress, may have up to 4 pages.'
            lead = re.match(r'(?:an?|the)\s+', sentence, re.I); limits = [t for t in tokens if t[2] == 'P']; kinds = []
            if lead and tokens and tokens[0][0] == lead.end() and re.search(r'\bwhich\b|\bthat\b|\s[–—-]\s', sentence):
                kinds = [tokens[0][2]]
                for a, b in zip(tokens, tokens[1:]):
                    if b[2] == 'P' or not joined.fullmatch(sentence, a[1], b[0]): break
                    kinds.append(b[2])
            if kinds and limits:
                for kind in kinds: add(kind, limits[0][3], sentence)
                continue
            for k, t in enumerate(tokens):
                if t[2] != 'P' or re.search(r'(?:plus|additional|extra|appendi\w+|references?)\W+(?:\w+\W+){0,3}$', sentence[:t[0]], re.I): continue
                after = tokens[k + 1] if k + 1 < len(tokens) else None
                # 'Full papers · up to 8 pages Short papers · …': the kind right before owns the limit.
                if k and tokens[k - 1][2] != 'P' and k - 1 not in used and re.fullmatch(r'[\s·:–—(]*(?:(?:of )?(?:up to|max(?:imum)?\.?(?: of)?))?\s*', sentence[tokens[k - 1][1]:t[0]], re.I): after = None
                if after and after[2] != 'P' and re.fullmatch(r'\s*(?:(?:original|double-blind)\s)?', sentence[t[1]:after[0]]) and (after[2] != 'paper' or re.match(r'\d', t[3][0])):
                    if k + 2 >= len(tokens) or tokens[k + 2][2] != 'P' or not re.fullmatch(r'\W*', sentence[after[1]:tokens[k + 2][0]]): add(after[2], t[3], sentence); used.add(k + 1); continue
                j = k - 1; kinds = []
                while j >= 0 and tokens[j][2] != 'P' and j not in used:
                    if kinds and not joined.fullmatch(sentence, tokens[j][1], tokens[j + 1][0]): break
                    kinds.append(tokens[j][2]); j -= 1
                if kinds:
                    gap = sentence[tokens[k - 1][1]:t[0]]
                    if len(gap) > 80 or re.search(r'appendi|supplement|excluding', gap, re.I): continue
                    # Something else is listed between the kind and its limit: the limit is for all of them.
                    if re.search(r',| and ', gap := re.sub(r'\bup to\b', '', gap, flags=re.I)) and not re.search(r'\b(?:be|have|of|to|is|are|with|consist|contain|not)\b', gap): kinds = ['paper']
                    for kind in kinds: add(kind, t[3], sentence)
                elif k == 0 and before and sentence is not None and line.startswith(sentence):
                    for kind in before: add(kind, t[3], sentence)
        before = []
    result = []
    for kind, rows in out.items():
        # The same limit may be repeated with more or less detail; different limits are not guessed.
        if len({r['max'] for r in rows}) > 1 or len({r['min'] for r in rows if 'min' in r}) > 1: continue
        best = max(rows, key=lambda r: ('min' in r) + ('refs' in r))
        if len({r['refs'] for r in rows if 'refs' in r}) > 1: best = {k: v for k, v in best.items() if k != 'refs'}
        result.append(best)
    return [r for r in result if r['type'] != 'paper' or len(result) == 1]


def stale(page, url, year):
    """A page that names only other editions."""
    named = {int(y) for y in re.findall(r'(?<!\d)20[12]\d(?!\d)', ' '.join(page.headings) + ' ' + urlsplit(url).path)}
    return bool(named) and year not in named and not re.search(rf'\D{year % 100}\b', ' '.join(page.headings))


def find(html, url, parent, year):
    """{'links', 'items', 'template', 'review', 'source'} stated on one official page; absent keys were not stated."""
    page = read(html); found = {}
    links = [(href, text) for href, text in page.links] + [(m[0].rstrip('.,;'), '') for line in page.lines for m in _URL.finditer(line)]
    portals = {}
    for href, text in links:
        try: hit = portal(urljoin(url, href), text, parent, year)
        except ValueError: hit = None
        if hit: portals.setdefault(hit['url'].lower(), hit)
    if portals: found['links'] = list(portals.values())
    if not stale(page, url, year):
        kinds = items(page.lines)
        if kinds: found['items'] = kinds
        text = ' '.join(page.lines); double, single = re.search(r'double[- ]blind', text, re.I), re.search(r'single[- ]blind', text, re.I)
        if bool(double) != bool(single): found['review'] = 'double' if double else 'single'
        for href, words in page.links:
            target = urljoin(url, href.strip()) if href else ''
            if not re.search(r'author[- ]?kit|templates?\b|style files?|latex', clean(words), re.I) or not target.startswith('https://') or re.search(r'poster|slide|reviewer|figma|faq|program/?$|github\.com/[^/]+/?$', words + target, re.I): continue
            near = {int(y) for y in re.findall(r'(?<!\d)20[12]\d(?!\d)', re.sub(r'/uploads/20\d\d/', '/', target) + ' ' + words)} | {2000 + int(y) for y in re.findall(r'(?:kit|' + VENUES + r')[-_]?([12]\d)(?!\d)', target + ' ' + words, re.I)}
            if near and year not in near: continue
            found['template'] = target; break
    if found: found['source'] = url
    return found


def combine(parts):
    """Join pages of one venue; the first page that states something wins, portals are pooled."""
    parts = [p for p in parts if p]; out = {}
    if not parts: return out
    pool = {}
    for p in parts:
        for link in p.get('links', []): pool.setdefault(link['url'].lower(), link)
        for key in ('items', 'template', 'review'):
            if key in p and key not in out:
                out[key] = p[key]
                if key == 'items': out['source'] = p['source']
    links = []
    for kind in ('submit', 'commit'):
        same = [x for x in pool.values() if x['kind'] == kind]
        # A link that names the edition beats a general one.
        links += [x for x in same if x.get('dated')] or same
    if links: out['links'] = links[:4]
    out.setdefault('source', parts[0]['source'])
    return out


_GUIDE = re.compile(r'submit (?:a |your )?(?:paper|abstract)|submission (?:process|instructions?|guidelines?|site|system|information)|(?:paper|abstract)s?[ -]submissions?|prepare a submission|author (?:instructions|guidelines)|call for (?:papers|abstracts)', re.I)
_ELSEWHERE = re.compile(r'workshop|tutorial|demo|industry|challenge|special[ -]session|show and tell|award|journal|satellite|competition|proposal|review|faq|camera|policy|video|social|rules|\bevents?\b|sponsor', re.I)


def guides(html, url, year, limit=3):
    """Same-site pages explaining how to submit to the main programme."""
    root = urlsplit(url); out = []
    for href, words in read(html).links:
        try: target = urlsplit(urljoin(url, href.strip()))
        except ValueError: continue
        name = clean(words) + ' ' + re.sub(r'[-_/.]', ' ', target.path)
        if target.scheme != 'https' or (target.hostname or '').removeprefix('www.') != (root.hostname or '').removeprefix('www.') or target.path.rstrip('/') == root.path.rstrip('/'): continue
        if not _GUIDE.search(name) or _ELSEWHERE.search(name) or re.search(r'\.(?:pdf|zip|docx?|png|jpe?g)$', target.path, re.I): continue
        if any(int(y) != year for y in re.findall(r'(?<!\d)20[12]\d(?!\d)', target.path)): continue
        link = target._replace(fragment='').geturl()
        rank = 0 if re.search(r'submit|submission (?:process|instruct|guide|system|site|information)', name, re.I) else 1 if re.search('submission', name, re.I) else 2
        if link not in [x for _, x in out]: out.append((rank, link))
    return [x for _, x in sorted(out, key=lambda x: x[0])[:limit]]


def collect(venue, urls, fetch):
    """Submission details of a main conference from its checked official pages and their author pages."""
    parts = []; queue = [u for u in urls if not urlsplit(u).path.lower().endswith('.pdf')]; seen = set(); extra = []
    for follow in (True, False):
        for url in queue:
            if url in seen: continue
            seen.add(url)
            try: html = fetch(url)[0].decode('utf-8', errors='replace')
            except Exception: continue
            if stale(read(html), url, venue['year']): continue
            found = find(html, url, venue['name'], venue['year'])
            # Page limits on overview pages can belong to another track.
            if not re.search(r'call|cfp|submi|author|instruct', url, re.I): found.pop('items', None)
            parts.append(found)
            if follow: extra += [u for u in guides(html, url, venue['year']) if u not in extra]
        queue = extra[:4]
    out = combine(parts)
    if extra: out['guide'] = extra[0]
    return out


def public(found):
    """The browser copy: evidence stays in the data file."""
    if not found: return {}
    return {'submission': {k: [{a: b for a, b in x.items() if a not in ('evidence', 'dated')} for x in v] if k in ('items', 'links') else v for k, v in found.items()}}
