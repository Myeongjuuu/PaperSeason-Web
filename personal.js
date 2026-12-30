(() => {
'use strict';
const root=document.querySelector('#research'),workshops=document.body.dataset.page==='workshops',venues=window.CONFERENCES.filter(c=>document.body.dataset.page==='all'||(c.kind==='workshop')===workshops),stages=Object.fromEntries(window.STAGES.map(s=>[s.id,s]));
const model={officialStages:v=>window.PaperSchedule.entries(v).filter(window.PaperSchedule.hasDate).sort((a,b)=>String(a.at||a.on||a.date||a.month).localeCompare(b.at||b.on||b.date||b.month))};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let lang=document.documentElement.lang,zone='original',saved=[],pickerQuery='',pickerField='all';
const bi=(a,b)=>lang==='ko'?a:b,venue=id=>venues.find(c=>c.id===id),scoped=ids=>Array.isArray(ids)?ids.filter(id=>venue(id)):[];
try{saved=scoped(JSON.parse(localStorage.getItem('paper-season-stars')||'[]'));}catch{}
function field(c){return (window.PAPER_FIELDS[c.field]||[c.field,c.field])[lang==='ko'?0:1];}
function stageName(id,c){if(id==='paper_update'&&venue(c?.venue)?.name==='SfN')return bi('초록 수정 마감','Abstract update deadline');if(id==='conference'&&venue(c?.venue)?.kind==='workshop')return bi('워크숍 개최','Workshop');return lang==='ko'?(stages[id]?.label||id):(window.PAPER_STAGE_EN[id]||id);}
function officialDate(r){return window.PaperTime.format(r,{lang,zone});}

function frame(){
 root.classList.add('saved-workspace');
 root.innerHTML=`<div class="research-heading"><div><h2 id="research-title">${workshops?bi('관심 워크숍','Saved workshops'):bi('관심 학회','Saved conferences')}</h2><p>${bi('선택한 학회의 마감과 다음 준비를 모아봅니다.','Your deadlines and next steps, together.')}</p></div><button class="venue-add" type="button" data-open-venues><span aria-hidden="true">＋</span>${workshops?bi('워크숍 추가','Add workshop'):bi('학회 추가','Add conference')}</button></div>
 <div id="saved-chips" class="saved-chips"></div><div id="saved-plans" class="saved-plans"></div>
 <div id="saved-empty" class="saved-empty"><span class="saved-empty-mark" aria-hidden="true">☆</span><div><h3>${workshops?bi('관심 워크숍을 골라보세요','Choose your workshops'):bi('어느 학회를 준비하고 있나요?','Which conferences are you preparing for?')}</h3><p>${bi('학회와 연도를 추가하면 주요 마감과 준비 순서가 여기에 나타납니다.','Add a venue and edition to see its key deadlines and preparation order.')}</p></div></div>
 <div class="saved-footnote"><p>${bi('관심 설정은 이 브라우저에 저장됩니다.','Saved venues stay in this browser.')}</p><a href="#process">${bi('공식 투고 과정 보기','Explore the submission journey')}</a></div>
 <dialog id="venue-picker" class="venue-picker" aria-labelledby="venue-picker-title"><div class="picker-shell"><div class="picker-heading"><div><h3 id="venue-picker-title">${workshops?bi('워크숍 추가','Add workshops'):bi('학회 추가','Add conferences')}</h3><p>${bi('학회 이름을 찾고 준비할 연도를 선택하세요.','Find a venue and choose the editions you are preparing for.')}</p></div><button type="button" data-close-venues aria-label="${bi('닫기','Close')}">×</button></div>
 <div class="picker-toolbar"><label><span>${bi('학회 검색','Search venues')}</span><input id="venue-picker-search" type="search" placeholder="${bi('예: NAACL, EMBC, BCI','e.g. NAACL, EMBC, BCI')}"></label><label><span>${bi('분야','Research field')}</span><select id="venue-picker-field"><option value="all">${bi('전체 분야','All fields')}</option>${Object.entries(window.PAPER_FIELDS).filter(([id])=>venues.some(c=>c.field===id)).map(([id,names])=>`<option value="${esc(id)}">${esc(names[lang==='ko'?0:1])}</option>`).join('')}</select></label></div>
 <div id="venue-picker-list" class="picker-list"></div><div class="picker-footer"><span id="venue-picker-count" aria-live="polite"></span><button type="button" class="picker-done" data-close-venues>${bi('선택 완료','Done')}</button></div></div></dialog>`;
 drawSaved();
}
function drawPicker(){
 const list=root.querySelector('#venue-picker-list');if(!list)return;
 const focus=document.activeElement?.dataset.personalStar;
 const matches=venues.filter(c=>(pickerField==='all'||c.field===pickerField)&&(!pickerQuery||`${c.name} ${c.fullName||''} ${c.parent||''} ${c.year} ${field(c)} ${(c.tags||[]).join(' ')}`.toLowerCase().includes(pickerQuery)));
 const groups=new Map();for(const c of matches){if(!groups.has(c.name))groups.set(c.name,[]);groups.get(c.name).push(c);}
 list.innerHTML=[...groups].sort(([a],[b])=>a.localeCompare(b)).map(([name,editions])=>{const c=editions[0];return `<div class="picker-venue"><div><strong>${esc(name)}</strong><small><i style="background:${esc(window.PAPER_FIELDS[c.field]?.[2]||'#788796')}"></i>${esc(field(c))}${workshops?' · '+esc(c.parent):''}</small></div><div class="picker-editions">${editions.sort((a,b)=>b.year-a.year).map(c=>`<button type="button" data-personal-star="${esc(c.id)}" aria-pressed="${saved.includes(c.id)}" aria-label="${esc(c.name+' '+c.year+' '+(saved.includes(c.id)?bi('관심 해제','Remove saved venue'):bi('관심 추가','Save venue')))}">${c.year}<span aria-hidden="true">${saved.includes(c.id)?'✓':'＋'}</span></button>`).join('')}</div></div>`;}).join('')||`<div class="picker-no-results">${bi('검색 결과가 없습니다. 이름이나 분야를 바꿔보세요.','No matching venues. Try another name or field.')}</div>`;
 root.querySelector('#venue-picker-count').textContent=bi(`${saved.length}개 선택됨`,`${saved.length} selected`);
 if(focus&&root.querySelector('#venue-picker').open)list.querySelector(`[data-personal-star="${CSS.escape(focus)}"]`)?.focus({preventScroll:true});
}
function drawSaved(){
 root.querySelector('#saved-chips').innerHTML=saved.map(id=>venue(id)).map(c=>`<button type="button" class="saved-chip" data-personal-star="${esc(c.id)}" aria-label="${esc(c.name+' '+c.year+' '+bi('관심 해제','Remove saved venue'))}"><i style="background:${esc(window.PAPER_FIELDS[c.field]?.[2]||'#788796')}"></i>${esc(c.name)} <span>${c.year}</span><b aria-hidden="true">×</b></button>`).join('');
 root.querySelector('#saved-empty').hidden=saved.length>0;drawPlans();drawPicker();
}
const preparation={
 coauthor_profile:['공저자의 프로필·ORCID 등록을 유예 마감 전까지 완료하세요. 제출 저자 프로필은 논문 제출 때 필요합니다.','Complete coauthor profiles and ORCID before the grace deadline. The submitting author needs a working profile at submission.'],
 meta:['메타리뷰와 최종 평가를 확인하고 커밋·재투고를 준비하세요.','Read meta-reviews and prepare commitment or resubmission.'],
 reviewer_registration:['지정 리뷰 기여자의 자격과 등록 상태를 확인하세요.','Check the designated review contributor’s eligibility and registration.'],
 reviewer_profile:['모든 저자의 리뷰어 등록 상태를 확인하세요.','Check reviewer registration for all authors.'],
 checklist:['공식 윤리·Responsible NLP 체크리스트를 제출하세요.','Submit the official ethics / Responsible NLP checklist.'],
 copyright:['출판·저작권 동의와 저자 정보를 확인하세요.','Check the publication agreement and author details.'],
 slides:['학회 규격에 맞춰 발표 슬라이드를 제출하세요.','Submit presentation slides in the required format.'],
 video:['발표 영상 규격과 업로드 안내를 확인하세요.','Check presentation video specifications and upload instructions.'],
 profile:['계정·프로필과 공저자 정보를 미리 확인하세요.','Check account, profile and coauthor details early.'],
 abstract:['제목·초록·저자 정보를 정리하고 등록하세요.','Prepare and register the title, abstract and author details.'],
 paper:['본문 PDF, 익명성, 페이지 수와 제출 형식을 점검하세요.','Check the paper PDF, anonymity, page limit and submission format.'],
 supplement:['추가 실험과 부록·코드 등 제출 자료를 정리하세요.','Organize supplementary experiments, appendices and supporting files.'],
 paper_update:['수정 가능한 범위와 최종 업로드 파일을 확인하세요.','Check allowed changes and the final uploaded version.'],
 reviews:['리뷰를 읽고 쟁점과 보완할 근거를 정리하세요.','Read the reviews and organize issues and supporting evidence.'],
 rebuttal_start:['질문별 답변과 필요한 실험 근거를 준비하세요.','Prepare responses and evidence for each reviewer question.'],
 rebuttal_end:['답변 분량·형식을 확인하고 최종 제출하세요.','Check response length and format, then submit the final response.'],
 notification:['채택 결과와 후속 제출·등록 안내를 확인하세요.','Check the decision and follow-up submission and registration instructions.'],
 commitment:['리뷰된 논문의 커밋 자격과 제출 대상을 확인하세요.','Check eligibility and the target venue for your reviewed paper.'],
 camera:['수정 원고, 저자 정보와 출판용 최종 파일을 준비하세요.','Prepare revisions, author details and final publication files.'],
 registration:['저자 등록 요건과 참가 일정을 확인하세요.','Check author registration requirements and attendance plans.'],
 poster:['포스터·영상·슬라이드 등 요구되는 발표 자료를 준비하세요.','Prepare the presentation materials requested by your venue.'],
 conference:['발표 순서와 현지·온라인 참가 일정을 확인하세요.','Check the presentation schedule and attendance arrangements.']
};
function drawPlans(){
 const el=root.querySelector('#saved-plans');if(!el)return;const expanded=new Set([...el.querySelectorAll('details[open][data-plan-venue]')].map(x=>x.dataset.planVenue)),today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul'}).format(new Date());
 el.innerHTML=saved.map(id=>venue(id)).filter(Boolean).map(v=>{
  const rs=model.officialStages(v),scope=new Map(window.PaperSchedule.entries(v).map(x=>[x.id,x])),pending=v.schedule?.state==='schedule_pending';
  const past=r=>r.at?Date.parse(r.at)<Date.now():r.month?r.month<today.slice(0,7):(r.end||r.on||r.date)<today;
  const upcoming=pending?null:rs.find(r=>!past(r)),hint=upcoming?(preparation[upcoming.id]||['학회의 공식 안내에 맞춰 준비하세요.','Prepare according to the official instructions.'])[lang==='ko'?0:1]:pending?bi('투고 일정이 공개되면 다음 준비를 안내합니다.','Your next steps will appear when the submission schedule is announced.'):bi('이 회차의 공식 일정과 다음 회차 안내를 살펴보세요.','See the official schedule and announcements for the next edition.');
  const main=scope.has('abstract')&&!scope.has('paper')?'abstract':'paper',last=scope.has('camera')?'camera':scope.has('registration')?'registration':'conference',name=r=>stageName(r.id,{venue:v.id});
  return `<article class="saved-plan"><div class="saved-plan-heading"><div><h3>${esc(v.name)} <small>${v.year}</small></h3><p>${esc(field(v))}${v.kind==='workshop'?' · '+esc(v.parent):''}</p></div><a href="${esc(v.source)}" target="_blank" rel="noopener noreferrer">${bi('공식 안내','Official details')}</a></div>
  <div class="plan-key-dates">${[main,'notification',last].map(id=>{const r=rs.find(x=>x.id===id),pub=scope.get(id)?.publication;return `<div class="plan-key-date ${id} ${r&&past(r)?'elapsed':''}"><span>${esc(stageName(id,{venue:v.id}))}</span><strong>${esc(r?officialDate(r):window.PaperSchedule.label(pub?.state||'not_announced',lang))}</strong>${window.PaperSchedule.comparison(r,lang)}</div>`;}).join('')}</div>
  <div class="plan-next"><strong>${upcoming?bi('다음 준비','Prepare next')+' · '+esc(name(upcoming)):bi('다음 일정','Next dates')}</strong><p>${esc(hint)}</p>${window.PaperSchedule.comparison(upcoming,lang)}</div>
  <details class="plan-sequence" data-plan-venue="${esc(v.id)}" ${expanded.has(v.id)?'open':''}><summary>${bi('준비 순서와 전체 일정','Preparation order and all dates')} <small>${rs.length} ${bi('개 공개 일정','published dates')}</small></summary><ol>${rs.map(r=>`<li class="${past(r)?'elapsed':''} ${r.id===upcoming?.id?'next-stage':''}"><strong>${esc(name(r))}</strong><time>${esc(officialDate(r))}</time><p>${esc((preparation[r.id]||['학회의 공식 안내를 확인하세요.','See the official instructions.'])[lang==='ko'?0:1])}</p>${window.PaperSchedule.comparison(r,lang)}<a href="${esc(r.source||v.source)}" target="_blank" rel="noopener noreferrer">${bi('출처','Source')}</a></li>`).join('')}</ol>${!rs.length?`<p>${bi('일정 발표를 기다리고 있습니다.','The schedule has not been announced yet.')}</p>`:''}</details></article>`;
 }).join('');
}

root.addEventListener('click',e=>{
 const picker=root.querySelector('#venue-picker'),button=e.target.closest('button');
 if(e.target===picker){picker.close();return;}
 if(!button)return;
 if(button.hasAttribute('data-open-venues')){pickerQuery='';pickerField='all';root.querySelector('#venue-picker-search').value='';root.querySelector('#venue-picker-field').value='all';drawPicker();picker.showModal();root.querySelector('#venue-picker-search').focus();}
 if(button.hasAttribute('data-close-venues')){picker.close();root.querySelector('[data-open-venues]').focus();}
 if(button.dataset.personalStar){const wasPicker=picker.open;document.dispatchEvent(new CustomEvent('paper-season:star',{detail:button.dataset.personalStar}));if(!wasPicker)root.querySelector('[data-open-venues]').focus();}
});
root.addEventListener('keydown',e=>{const picker=root.querySelector('#venue-picker');if(e.key==='Escape'&&picker.open){e.preventDefault();picker.close();root.querySelector('[data-open-venues]').focus();}},true);
root.addEventListener('input',e=>{if(e.target.id==='venue-picker-search'){pickerQuery=e.target.value.trim().toLowerCase();drawPicker();}});
root.addEventListener('change',e=>{if(e.target.id==='venue-picker-field'){pickerField=e.target.value;drawPicker();}});

document.addEventListener('paper-season:render',e=>{const change=lang!==e.detail.lang||zone!==e.detail.zone;lang=e.detail.lang;zone=e.detail.zone;saved=scoped(e.detail.saved);if(change)frame();else drawSaved();});
frame();
})();
