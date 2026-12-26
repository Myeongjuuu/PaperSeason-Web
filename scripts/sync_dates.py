"""Sync explicit official-table dates; monitor all other sources without guessing.

No estimated dates, no inferred midnight for date-only announcements.
Run: python scripts/sync_dates.py [--offline] [--only iclr27,icml27]
"""
import argparse
from datetime import date, datetime, timezone
from html.parser import HTMLParser
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from official_adapters import CUSTOM_SOURCES, extract_custom
from workshop_adapters import WORKSHOPS, extract_workshop
from published_time import with_clock, has_clock
from venue_fields import VENUE_FIELDS
from submission import collect as collect_details, public as public_details
from schedule_states import build_schedule
from lifecycle import (extract as extract_lifecycle, extract_arr, official_links,
                       discover, reconcile, wrong_edition, NLP, ARR_URL)

ROOT = Path(__file__).resolve().parents[1]
STAGES = [
    ('cfp', 'CFP 공개', '준비'), ('profile', 'OpenReview 프로필 등록', '준비'), ('coauthor_profile', '공저자 프로필·ORCID 등록 유예 마감', '준비'),
    ('abstract', '초록 제출', '제출'), ('short_abstract', '단문·확장 초록 제출 · 별도 트랙', '제출'), ('late_abstract', 'Late-breaking 초록 제출', '제출'), ('paper', '본논문 제출', '제출'),
    ('paper_update', '논문 수정 마감', '제출'), ('supplement', '추가 자료 제출', '제출'), ('desk', '사전 심사 / Phase 1', '심사'),
    ('reviewer_registration', '리뷰 기여자 등록', '제출'), ('reviewer_profile', '모든 저자 리뷰어 등록', '제출'), ('checklist', '윤리·Responsible NLP 체크리스트', '제출'),
    ('peer', '논문 심사 시작', '심사'), ('peer_end', '리뷰 작성 마감 · 리뷰어', '심사'), ('reviews', '리뷰 공개', '심사'),
    ('rebuttal_start', 'Rebuttal 시작', '심사'), ('rebuttal_end', 'Rebuttal 마감', '심사'),
    ('discussion_start', '저자·리뷰어 토론 시작', '심사'), ('discussion_end', '저자·리뷰어 토론 마감', '심사'),
    ('meta_start', '메타리뷰 시작', '심사'), ('meta_end', '메타리뷰 작성 마감 · AC', '심사'), ('meta', '메타리뷰 공개', '심사'),
    ('cycle_end', 'ARR 심사 회차 종료', '심사'),
    ('reviewer_discussion_end', '리뷰어·AC 토론 마감', '심사'),
    ('commitment', 'ARR 커밋', '결과'), ('notification_early', '조기 채택 결과', '결과'), ('notification', '채택 결과 발표', '결과'),
    ('camera_early', '조기 채택 논문 최종본', '결과'), ('camera', '최종 논문 제출', '결과'), ('withdrawal', '논문 철회 마감', '결과'), ('copyright', '저작권·출판 동의서', '결과'), ('early_registration', '조기 등록 마감', '발표'), ('regular_registration', '일반 등록 마감', '발표'), ('registration', '참가·저자 등록', '발표'),
    ('poster', '포스터 제출', '발표'), ('slides', '발표 슬라이드 제출', '발표'), ('video', '발표 영상 제출', '발표'), ('conference', '학회 개최', '발표'),
    ('proceedings', '논문집 출판', '발표')]

# Whole-label matches, explicitly limited to the main-paper section.
RULES = {
    'abstract': r'(?:paper )?abstract(?: submission)? deadline',
    'paper': r'(?:full )?paper(?: submission)? deadline',
    'supplement': r'(?:supplementary|supplemental) (?:materials?|material submission) deadline',
    'profile': r'suggested openreview account creation deadline',
    'desk': r'first.stage rejection notification',
    'reviews': r'reviews released(?: to authors)?',
    'discussion_start': r'author[ +\-]+reviewer(?:[ +\-]+ac)? discussion (?:period )?(?:begins|starts)',
    'discussion_end': r'author[ +\-]+reviewer(?:[ +\-]+ac)? discussion (?:period )?ends',
    'rebuttal_end': r'(?:author )?rebuttals? due|author response deadline',
    'meta_start': r'reviewer[ +\-]+a ?c discussion and meta.reviewing begins',
    'meta_end': r'reviewer[ +\-]+a ?c discussion and meta.reviewing ends',
    'reviewer_discussion_end': r'reviewer[ +\-]+ac discussion period ends|ac[ \-]+reviewer discussion ends',
    'notification': r'final decisions|author notification(?: \(final decisions\))?|paper author notifications',
    'camera': r'(?:paper )?camera[ \-]?ready(?: submission)? deadline',
}
SOURCES = {
    'iclr27': ('https://iclr.cc/Conferences/2027/Dates', 'Paper Submissions'),
    'icml27': ('https://icml.cc/Conferences/2027/Dates', 'Paper Submissions'),
    'icml26': ('https://icml.cc/Conferences/2026/Dates', 'Paper Submissions'),
    'neurips26': ('https://nips.cc/Conferences/2026/Dates', 'Main Conference Paper Submission'),
    'cvpr27': ('https://cvpr.thecvf.com/Conferences/2027/Dates', 'Paper Submissions'),
    'aistats27': ('https://virtual.aistats.org/Conferences/2027/Dates', 'Paper Submissions'),
}

class Rows(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.cells=None; self.cell=None; self.deleted=0
    def handle_starttag(self, tag, attrs):
        if tag in ('del','s','strike'): self.deleted+=1
        if tag=='tr': self.cells=[]
        if tag in ('td','th') and self.cells is not None: self.cell=[]
    def handle_data(self, data):
        if self.cell is not None and not self.deleted: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ('del','s','strike'): self.deleted=max(0,self.deleted-1)
        if tag in ('td','th') and self.cell is not None:
            self.cells.append(re.sub(r'\s+', ' ', ' '.join(self.cell)).strip()); self.cell=None
        if tag=='tr' and self.cells is not None:
            if self.cells: self.rows.append(self.cells)
            self.cells=None

MONTHS={m.lower(): i+1 for i,m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'])}
def parse_date(text):
    """Parse one explicit month/day/year; ambiguous ranges and missing zones stay dates."""
    if re.search(r'\b\d{1,2}(?:st|nd|rd|th)?\s*(?:-|–|through|to)\s*(?:[A-Za-z]|\d)',text,re.I): return None
    text=re.sub(r'\b(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(20\d{2})\b',r'\2 \1 \3',text)
    matches=list(re.finditer(r'\b([A-Za-z]{3})[a-z]*\s+(\d{1,2})(?:st|nd|rd|th)?[,\s]+[\u2019\x27]?(\d{2}|\d{4})\b', text))
    if len(matches)!=1: return None
    m=matches[0]; month=MONTHS.get(m[1].lower())
    if not month: return None
    year=int(m[3]); year=year+2000 if year<100 else year
    try: value=date(year,month,int(m[2])).isoformat()
    except ValueError: return None
    return with_clock(value,text)


def date_value(record):
    return record.get('at') or record.get('on') or record.get('date')

def apply_update(c,stage,value,source,evidence,now,changes):
    records=c.setdefault('milestones',{}); previous=records.get(stage,{})
    value=value.copy()
    # A date-only source must not erase an already verified clock for that day.
    range_start=stage.endswith('_start') and 'period' in previous.get('evidence','').lower() and not re.search(r'\d[:.]\d\d',previous.get('evidence',''))
    same_clock=not value.get('local_time') or value['local_time']==previous.get('at','')[11:16]
    if value.get('on') and previous.get('at') and value['on']==previous['at'][:10] and not range_start and same_clock:
        value={**value,'at':previous['at'],'original':previous.get('original',previous['at'])};value.pop('on')
    if value.get('date') and stage=='conference':
        for key in ('zone',):
            if key in previous:value.setdefault(key,previous[key])
    before=date_value(previous); after=date_value(value)
    keep={k:previous[k] for k in ('previous','change_kind','changed_at') if k in previous}
    def comparable(raw):
        return datetime.fromisoformat(raw.replace('Z','+00:00')) if 'T' in raw else date.fromisoformat(raw)
    changed=bool(before and after and before[:10]!=after[:10])
    if before and after and 'T' in before and 'T' in after:
        changed=comparable(before)!=comparable(after)
    if changed:
        later=comparable(after)>comparable(before) if ('T' in before)==('T' in after) else after[:10]>before[:10]
        kind='extended' if later else 'advanced'
        keep={'previous':before,'change_kind':kind,'changed_at':now}
        changes.append({'conference_id':c['id'],'stage':stage,'from':before,'to':after,'kind':kind,'detected_at':now,'source':source,'evidence':evidence})
    elif not before and after:
        changes.append({'conference_id':c['id'],'stage':stage,'from':None,'to':after,'kind':'published','detected_at':now,'source':source,'evidence':evidence})
    records[stage]={**value,**keep,'source':source,'checked':now[:10],'evidence':evidence,'auto':True}
    matching=[e for e in c['events'] if e['stage']==stage]
    if len(matching)==1:
        e=matching[0]
        if 'at' in value:
            for k in ('date','end','on','dateOnly'): e.pop(k,None)
            e.update(value);e['source']=source
        elif 'on' in value:
            for k in ('at','on'): e.pop(k,None)
            e.pop('local_time',None)
            if value.get('local_time'):e['local_time']=value['local_time']
            e.update(date=value['on'],end=value['on'],dateOnly=True,original=value.get('original',value['on']),source=source)
        elif 'date' in value:
            for k in ('at','on','dateOnly'):e.pop(k,None)
            e.update(value);e['source']=source

def infer_stage(e):
    label=e['label']
    if e['type']=='conference': return 'conference'
    if '커밋' in label: return 'commitment'
    if '초록' in label or '등록 마감' in label: return 'abstract'
    if '본논문' in label or '논문 마감' in label: return 'paper'
    return e.get('stage','paper')

_FETCH_CACHE={}

def fetch(url,attempts=3,timeout=25):
    if url in _FETCH_CACHE:return _FETCH_CACHE[url]
    for attempt in range(attempts):
        try:
            with urlopen(Request(url,headers={'User-Agent':'PaperSeason-ScheduleMonitor/1.0 (+public conference dates)'}),timeout=timeout) as r:
                result=r.read(3_000_000),r.headers.get('Content-Type','')
                _FETCH_CACHE[url]=result
                return result
        except OSError as exc:
            if isinstance(exc,HTTPError) and exc.code not in (429,500,502,503,504):raise
            if attempt==attempts-1:raise
            time.sleep(attempt+1)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--offline',action='store_true'); ap.add_argument('--only'); args=ap.parse_args()
    data=json.loads((ROOT/'data/conferences.json').read_text(encoding='utf-8'))
    for c in data:c['field']=VENUE_FIELDS.get(c['name'],c['field'])
    now=datetime.now(timezone.utc).isoformat(timespec='seconds'); report=[]
    previous_path=ROOT/'data/sync-status.json'
    previous=json.loads(previous_path.read_text(encoding='utf-8')) if previous_path.exists() else {}
    changes_path=ROOT/'data/changes.json'
    changes=json.loads(changes_path.read_text(encoding='utf-8')) if changes_path.exists() else []
    old={r['id']:r for r in previous.get('sources',[])}
    target=set(args.only.split(',')) if args.only else None
    discovery_path=ROOT/'data/discovery-status.json'
    if not args.offline and not target:
        discovery={'checked_at':now,'editions':discover(data,lambda url:fetch(url,attempts=1,timeout=8),datetime.now(timezone.utc))}
        discovery_path.write_text(json.dumps(discovery,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for c in data:
        profile=c.get('milestones',{}).get('profile',{})
        if profile.get('source')==ARR_URL and 'one week' in profile.get('derived_rule',''):
            c['milestones']['coauthor_profile']=c['milestones'].pop('profile')
        if c['name']=='CCN':
            for event in c['events']:
                if event.get('label','').startswith('2쪽'):event['stage']='short_abstract'
        # Earlier versions used the release key for an internal AC deadline.
        if 'meta' in c.get('milestones',{}) and re.search(r'meta.reviewing ends',c['milestones']['meta'].get('evidence',''),re.I):
            c['milestones']['meta_end']=c['milestones'].pop('meta')
        for e in c['events']: e.setdefault('stage',infer_stage(e))
        records=c.setdefault('milestones',{})
        for e in c['events']:
            if e.get('at') or e.get('date'):
                records.setdefault(e['stage'],{k:e[k] for k in ('at','date','end','zone','original','source','note') if k in e})
                records[e['stage']].setdefault('source',c['source'])
                records[e['stage']].setdefault('checked','2026-12-03')
        if args.offline or (target and c['id'] not in target): continue
        url,section=SOURCES.get(c['id'],(WORKSHOPS[c['id']]['pages'][0] if c['id'] in WORKSHOPS else CUSTOM_SOURCES.get(c['id'],c['source']),None))
        platform=re.match(r'(https://[^/]+/Conferences/20\d{2})/(?:Dates|CallForPapers)/?$',url,re.I)
        if not platform and c['name'] in {'ICLR','ICML','NeurIPS','CVPR','ICCV','ECCV','AISTATS'}:
            template=next((x['source'] for x in data if x['name']==c['name'] and re.search(r'/Conferences/20\d{2}/(?:Dates|CallForPapers)/?$',x['source'],re.I)),None)
            if template:
                url=re.sub(r'(?<=/Conferences/)20\d{2}',str(c['year']),template)
                platform=re.match(r'(https://[^/]+/Conferences/20\d{2})/',url,re.I)
        if not section and platform and c['name'] in {'ICLR','ICML','NeurIPS','CVPR','ICCV','ECCV','AISTATS'}:
            url=platform[1]+'/Dates';section='Main Conference Paper Submission' if c['name']=='NeurIPS' else 'Paper Submissions'
        custom=bool(c['id'] in CUSTOM_SOURCES or c['name'] in {'INTERSPEECH','ICASSP','ICRA','EMBC','ISBI','MICCAI'})
        automatic=bool(section or custom or c['id'] in WORKSHOPS)
        entry={'id':c['id'],'source':url,'checked_at':now,'mode':'automatic' if automatic else 'monitor'}
        try:
            content,kind=fetch(url)
            stable=content
            if 'html' in kind:
                visible=re.sub(r'<(script|style)\b[^>]*>.*?</\1>','',content.decode('utf-8',errors='replace'),flags=re.I|re.S)
                stable=re.sub(r'\s+',' ',unescape(re.sub(r'<[^>]+>',' ',visible))).strip().encode('utf-8')
            fingerprint=hashlib.sha256(stable).hexdigest()
            entry['fingerprint']=fingerprint
            entry['changed']=bool(old.get(c['id'],{}).get('fingerprint') and old[c['id']]['fingerprint']!=fingerprint)
            if c['id'] in WORKSHOPS:
                updates=extract_workshop(c['id'],content.decode('utf-8',errors='replace'),url,parse_date)
                for extra_url in WORKSHOPS[c['id']]['pages'][1:]:
                    extra,_=fetch(extra_url)
                    updates+=extract_workshop(c['id'],extra.decode('utf-8',errors='replace'),extra_url,parse_date)
                if not updates:raise ValueError('Workshop schedule not found; last verified dates retained')
                for stage,value,source,evidence in updates:apply_update(c,stage,value,source,evidence,now,changes)
                collected={x[0] for x in updates}
                expected=set(WORKSHOPS[c['id']]['rules'])|{'conference'}
                missing=sorted(expected-collected)
                for stage in missing:
                    if stage in records:records[stage]['needs_review']=True
                entry.update(status='needs-review' if missing else 'synced',updated_fields=len(updates),review_fields=missing)
            elif custom:
                updates=extract_custom(c['id'],content.decode('utf-8',errors='replace'),parse_date)
                if not updates: raise ValueError('Published-date structure changed; last verified values retained')
                for stage,value,evidence in updates:apply_update(c,stage,value,url,evidence,now,changes)
                collected={stage for stage,value,evidence in updates}
                missing=[stage for stage,r in records.items() if r.get('auto') and stage not in collected]
                for stage in missing:records[stage]['needs_review']=True
                entry.update(status='needs-review' if missing else 'synced',updated_fields=len(updates),review_fields=missing)
            elif not section:
                entry['status']='changed-review' if entry['changed'] or old.get(c['id'],{}).get('status')=='changed-review' else 'monitored'
                entry['message']='공식 페이지 변경 감시 · 날짜 자동 추출 규칙은 아직 미지원'
            else:
                html=content.decode('utf-8',errors='replace')
                # Restrict extraction to one named main-track table; no workshop matches.
                start=re.search(r'>\s*'+re.escape(section)+r'\s*<',html,re.I)
                if not start: raise ValueError('Main-track section not found')
                end=html.find('</table>',start.end())
                if end<0: raise ValueError('Main-track table not found')
                parser=Rows(); parser.feed(html[start.end():end+8])
                rows=[]
                for raw in parser.rows:
                    row=list(raw)
                    while row and not row[0]: row.pop(0)
                    if len(row)==1 and rows: break
                    if len(row)>=2: rows.append(row)
                found=0; missing=[]
                for stage,pattern in RULES.items():
                    candidates=[(row[1],row[0]) for row in rows if re.fullmatch(pattern,re.sub(r'\s+',' ',row[0]).strip(),re.I)]
                    parsed=[(parse_date(value),label,value) for value,label in candidates]
                    parsed=[x for x in parsed if x[0]]
                    unique={json.dumps(x[0],sort_keys=True) for x in parsed}
                    if len(unique)!=1:
                        if stage in records and records[stage].get('auto'): records[stage]['needs_review']=True; missing.append(stage)
                        continue
                    value,label,evidence=parsed[0]
                    if stage in {'reviews','discussion_start','discussion_end','meta_start','meta','reviewer_discussion_end','notification','desk'} and 'at' in value and not has_clock(evidence):
                        value={'on':value['at'][:10],'original':value['original']+' · 시각 미공개'}
                    if abs(int((value.get('at') or value['on'])[:4])-c['year'])>1: continue
                    apply_update(c,stage,value,url,label+' | '+evidence,now,changes)
                    found+=1
                    # Update pre-existing exact-time deadlines too. Bare dates do not replace known times.
                if not found: raise ValueError('No supported date rows; preserved prior values')
                entry.update(status='needs-review' if missing else 'synced',updated_fields=found,review_fields=missing)
        except Exception as exc:
            entry.update(status='error',message=str(exc)[:180])
        if c.get('kind')!='workshop':
            sync_lifecycle(c,entry,now,changes,records)
            collect_submission(c,entry.get('pages',[]),now[:10])
        report.append(entry)
    merged={**old,**{r['id']:r for r in report}}
    for c in data:c['schedule']=build_schedule(c,merged.get(c['id'],{}),now[:10])
    registry=[{'id':s,'label':label,'group':group} for s,label,group in STAGES]
    (ROOT/'data/stages.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'data/conferences.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'data/changes.json').write_text(json.dumps(changes[-250:],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if not args.offline:
        status={'last_run':now,'sources':list(merged.values())}
        previous_path.write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    else: status=previous
    js='// Generated by scripts/sync_dates.py; edit data/conferences.json.\n'
    js+='window.CONFERENCES = '+json.dumps([{**c,**public_details(c.get('submission'))} for c in data],ensure_ascii=False)+';\n'
    js+='window.STAGES = '+json.dumps(registry,ensure_ascii=False)+';\n'
    js+='window.SYNC_STATUS = '+json.dumps(status,ensure_ascii=False)+';\n'
    js+='window.DATE_CHANGES = '+json.dumps(changes[-250:],ensure_ascii=False)+';\n'
    discovery=json.loads(discovery_path.read_text(encoding='utf-8')) if discovery_path.exists() else {}
    js+='window.DISCOVERY_STATUS = '+json.dumps(discovery,ensure_ascii=False)+';\n'
    (ROOT/'conferences.js').write_text(js,encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2))

def collect_submission(c,pages,today):
    """Where and what to submit, while something can still be submitted."""
    stages={'abstract','short_abstract','late_abstract','paper','paper_update','supplement','commitment'}
    if not any((date_value(r) or '')[:10]>=today for s,r in c.get('milestones',{}).items() if s in stages):c.pop('submission',None);return
    urls=[p['source'] for p in pages if p['status']=='checked']
    if not urls:return
    found=collect_details(c,urls,lambda url:fetch(url,attempts=1,timeout=12))
    if found:c['submission']=found

def sync_lifecycle(c,entry,now,changes,records):
    """Add linked author/CFP pages and ARR, retaining failures per page/stage."""
    legacy_ok=entry.get('status') in {'synced','needs-review'}
    updates=[(s,{k:v for k,v in r.items() if k in {'at','on','date','end','zone','original'}},r['source'],r.get('evidence','Official schedule')) for s,r in records.items() if legacy_ok and r.get('auto') and r.get('checked')==now[:10] and r.get('source')==entry['source'] and not r.get('needs_review') and date_value(r)]
    legacy_stages={x[0] for x in updates}
    issues=[]; pages=[]; queue=list(dict.fromkeys([entry['source'],c['source'],*c.get('official_pages',[])]))
    seen=set(); collected=set(); generic_count=0
    while queue and len(seen)<8:
        url=queue.pop(0)
        if url in seen:continue
        seen.add(url)
        try:
            content,_=fetch(url); html=content.decode('utf-8',errors='replace')
            if c['name']=='COSYNE' and re.search(r'Abstract\s+Submissions?\s+Are\s+Closed',re.sub('<[^>]+>',' ',html),re.I):entry['publication']='submission_closed'
            if urlsplit_path_is_pdf(url):
                from pdf_dates import extract_pdf_dates
                found=extract_pdf_dates(content,c,url,parse_date)
                if not found:raise ValueError('No explicit supported author deadline in PDF')
                updates.extend(found);pages.append({'source':url,'status':'checked','format':'pdf'});continue
            if wrong_edition(html,c['name'],c['year']):
                pages.append({'source':url,'status':'error','message':'Official page identifies another edition; no dates copied'})
                continue
            # Legacy platform Dates tables already have strict main-track scope.
            if c.get('source_role')!='edition_announcement' and not re.search(r'/Conferences/\d{4}/Dates/?$',url,re.I):
                found,problems=extract_lifecycle(html,c,url,parse_date)
                updates.extend(found);issues.extend(problems);generic_count+=len(found)
            pages.append({'source':url,'status':'checked'})
            queue.extend(u for u in official_links(html,url,c['year'],venue_name=c['name']) if u not in seen and u not in queue)
        except Exception as exc:pages.append({'source':url,'status':'error','message':str(exc)[:180]})
    if c['name'] in NLP:
        try:
            content,_=fetch(ARR_URL); found,problems=extract_arr(content.decode('utf-8',errors='replace'),c,parse_date)
            updates.extend(found);issues.extend(problems);pages.append({'source':ARR_URL,'status':'checked'})
        except Exception as exc:pages.append({'source':ARR_URL,'status':'error','message':str(exc)[:180]})
    updates,conflicts=reconcile(updates);issues.extend(conflicts)
    for stage,value,source,evidence in updates:
        apply_update(c,stage,value,source,evidence,now,changes);collected.add(stage)
    # Disappearing stages, conflicting sources and partial crawls stay visible.
    problem_stages={x['stage'] for x in issues if x.get('reason')!='unannounced'}
    for issue in issues:
        if issue.get('reason')=='unannounced':
            r=records.get(issue['stage'],{})
            if not date_value(r):r.pop('needs_review',None);r.pop('review_reason',None)
            continue
        stage=issue['stage']
        if any(stage==s for s,_,_ in STAGES):
            r=records.setdefault(stage,{})
            r['needs_review']=True;r['review_reason']=issue['reason']
            if 'candidates' in issue:r['conflicting_dates']=issue['candidates']
            r.setdefault('source',issue.get('source',c['source']))
    for stage,r in records.items():
        if stage in problem_stages or (r.get('auto') and stage not in collected and r.get('source') in seen and not re.search(r'/Conferences/\d{4}/Dates/?$',r.get('source',''),re.I)):
            r['needs_review']=True
    failures=any(p['status']=='error' for p in pages)
    failed_sources={p['source'] for p in pages if p['status']=='error'}
    for r in records.values():
        if r.get('source') in failed_sources:r['needs_review']=True
    confirmed={s for s,r in records.items() if date_value(r)}
    c['coverage']={s:('needs-review' if records.get(s,{}).get('needs_review') else 'dated' if s in confirmed else 'unverified') for s,_,_ in STAGES}
    entry['pages']=pages;entry['issues']=issues;entry['coverage']={'dated':len(confirmed),'total':len(STAGES),'unverified':[s for s,_,_ in STAGES if s not in confirmed]}
    entry['mode']='automatic'
    legacy_ok=entry.get('status')=='synced'
    if updates or legacy_ok:
        entry['status']='needs-review' if failures or any(x.get('reason')!='unannounced' for x in issues) or any(r.get('needs_review') for r in records.values()) else 'synced'
        entry['updated_fields']=len(collected)
        entry.pop('message',None)
    elif entry.get('status')!='error':
        entry.update(status='needs-review',message='공식 일정 미발표 또는 수집 규칙 추가 확인 필요')
    actual_submission=any(date_value(r) for s,r in records.items() if s in {'paper','abstract','commitment'})
    edition_pending=any('another edition' in p.get('message','') for p in pages)
    planned_404=any('404' in p.get('message','') for p in pages) and c['year']>int(now[:4])
    no_released_dates=not actual_submission and (any(p['status']=='checked' for p in pages) or edition_pending or planned_404 or c.get('source_role')=='edition_announcement')
    if entry.get('publication')=='submission_closed':
        entry['status']='needs-review' if failures or any(x.get('reason')!='unannounced' for x in issues) else 'synced'
    elif no_released_dates:
        entry['publication']='awaiting_schedule'
        if not any(x.get('reason') not in {'unannounced','venue-not-listed'} for x in issues):entry['status']='awaiting-publication'
    else:entry.pop('publication',None)

def urlsplit_path_is_pdf(url):
    from urllib.parse import urlsplit
    return urlsplit(url).path.lower().endswith('.pdf')

if __name__=='__main__': main()
