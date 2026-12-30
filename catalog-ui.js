(() => {
'use strict';
const el=document.querySelector('#workshops'),data=window.WORKSHOP_CATALOG||{groups:[]},W=window.PaperWorkshops,esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let lang=document.documentElement.lang,zone='original',q='',shown=new Set(),pastOpen=false,awaitedOpen=false;
const bi=(a,b)=>lang==='ko'?a:b,open=i=>!!W.deadline(i)?.open,opens=g=>g.items.filter(open).length,LIMIT=12;
// Start where something can still be submitted.
let index=data.groups.map((g,i)=>[opens(g),i]).sort((a,b)=>b[0]-a[0]||a[1]-b[1])[0]?.[1]??0;
// Same calendar as the board: exact deadlines count down in Korean time.
const seoul=d=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(d),left=r=>Math.round((Date.parse(r.at?seoul(new Date(r.at)):W.day(r))-Date.parse(seoul(new Date())))/86400000);
const when=r=>window.PaperTime.format(r,{lang,zone});
const badge=r=>r.change_kind?`<em class="change-badge">${r.change_kind==='extended'?bi('연장됨','Extended'):bi('일정 변경','Date revised')}</em>`:'';
// Why a deadline is absent, said once per reason instead of on every line.
const MISSING={
 no_site:['워크숍 사이트가 아직 공개되지 않았습니다. 공개되면 마감일이 자동으로 채워집니다.','The workshop site is not published yet. Its deadline appears here once it is.'],
 not_stated:['공식 사이트에서 제출 마감일을 찾지 못했습니다.','No submission deadline was found on the official site.'],
 conflict:['공식 사이트에 날짜가 서로 다르게 적혀 있어 표시하지 않았습니다.','The official site gives dates that disagree, so none is shown.'],
 unreadable:['자동으로 읽을 수 없는 사이트입니다. 눌러서 직접 확인해 주세요.','This site cannot be read automatically. Open it to check.'],
 unreachable:['지금 사이트에 연결되지 않습니다. 다음 갱신 때 다시 확인합니다.','The site cannot be reached right now. It is checked again at the next update.']};
function row(g,i){
 const d=W.deadline(i),meet=(i.dates||[]).find(r=>r.stage==='conference'),name=W.brief(i.title,g.year),sub=W.subtitle(i.title,name),n=d?.open?left(d.record):null;
 const line=(label,r,strong)=>r?`<span class="${strong?'due':''}"><i>${label}</i>${esc(when(r))}${badge(r)}</span>`:'';
 const go=d?.open?window.PaperSubmission.links(i,d.record.stage)[0]:null;
 return `<div class="catalog-row${d||meet?'':' undated'}"><a class="catalog-name" href="${esc(i.site||i.url)}" target="_blank" rel="noopener noreferrer">${q?`<small>${esc(g.parent)} ${g.year}</small>`:''}<strong>${esc(name)}</strong>${sub?`<span>${esc(sub)}</span>`:''}</a>${d||meet?`<span class="catalog-dates">${line(bi('제출','Submit'),d?.record,d?.open)}${line(bi('개최','Held'),meet)}</span>`:''}${d?.open?`<span class="catalog-act"><b class="catalog-state open">${n<=0?bi('오늘 마감','Due today'):'D−'+n}</b>${go?`<a class="catalog-submit" href="${esc(go.url)}" target="_blank" rel="noopener noreferrer" aria-label="${esc(name+' · '+window.PaperSubmission.name(go,lang,true))}">${bi('제출하기','Submit')} ↗</a>`:`<a class="catalog-submit" href="${esc(i.submission?.source||i.site||i.url)}" target="_blank" rel="noopener noreferrer" aria-label="${esc(name+' · '+bi('공식 제출 안내','Official instructions'))}">${bi('제출 안내','How to')} ↗</a>`}</span>`:''}</div>`;
}
function rows(key,list){const all=shown.has(key)||list.length<=LIMIT+3;return `<div class="catalog-rows">${(all?list:list.slice(0,LIMIT)).map(([g,i])=>row(g,i)).join('')}</div>${all?'':`<button class="catalog-more" data-more="${key}">${bi(`나머지 ${list.length-LIMIT}개 보기`,`Show ${list.length-LIMIT} more`)}</button>`}`;}
function common(g){
 const names={paper:bi('논문 제출 권장일','Suggested submission'),notification:bi('채택 통보 기한','Notification deadline'),conference:bi('워크숍 개최','Workshop days')},last=!g.items.length||!g.items.some(i=>W.deadline(i))?W.lastEdition(data,g.parent,g.year):null;
 if(!g.guidance?.length&&!last)return '';
 return `<div class="catalog-common"><h3>${esc(g.parent)} ${g.year} ${bi('워크숍 공통 일정','common workshop dates')}</h3>${g.guidance?.length?`<dl>${g.guidance.map(r=>`<div><dt>${names[r.stage]||r.stage}</dt><dd>${esc(when(r))}${badge(r)}</dd></div>`).join('')}</dl><p>${bi('학회가 공지한 공통 기준입니다. 실제 마감은 워크숍마다 다를 수 있습니다.','Set by the parent conference. Each workshop may choose its own deadline.')} <a href="${esc(g.guidance[0].source)}" target="_blank" rel="noopener noreferrer">${bi('공식 안내','Official notice')}</a></p>`:''}${last?`<p class="catalog-reference">${bi(`지난 회차 참고 · ${g.parent} ${last.year} 워크숍 ${last.count}곳의 논문 마감은 대부분 ${last.from} ~ ${last.to} 사이였습니다. ${g.year}년 일정이 아닙니다.`,`For reference · most paper deadlines of ${last.count} ${g.parent} ${last.year} workshops fell between ${last.from} and ${last.to}. These are not ${g.year} dates.`)}</p>`:''}</div>`;
}
function tab(x,i){return `<button data-catalog="${i}" aria-pressed="${!q&&i===index}">${esc(x.parent)} ${x.year}${opens(x)?`<span>${bi(`제출 가능 ${opens(x)}`,`${opens(x)} open`)}</span>`:''}</button>`;}
function render(){
 const g=data.groups[index];if(!g){el.hidden=true;return;}
 const words=q.toLowerCase().split(/\s+/).filter(Boolean),pool=(q?data.groups:[g]).flatMap(g=>g.items.map(i=>[g,i])).filter(([g,i])=>words.every(w=>`${i.title} ${g.parent} ${g.year}`.toLowerCase().includes(w)));
 const due=([,i])=>W.day(W.deadline(i).record),ready=pool.filter(([,i])=>open(i)).sort((a,b)=>due(a).localeCompare(due(b))),closed=pool.filter(([,i])=>W.deadline(i)&&!open(i)).sort((a,b)=>due(b).localeCompare(due(a))),none=pool.filter(([,i])=>!W.deadline(i));
 const reasons=Object.keys(MISSING).map(k=>[k,none.filter(([,i])=>(MISSING[i.missing]?i.missing:'not_stated')===k)]).filter(([,l])=>l.length);
 const fold=(key,title,count,body,first)=>count?`<details class="catalog-fold" data-fold="${key}" ${q||first?'open':''}><summary>${title}<span>${count}</span></summary>${body}</details>`:'';
 const tabs=data.groups.map((x,i)=>[x,i]),old=tabs.filter(([x])=>W.finished(x)),live=tabs.filter(([x])=>!W.finished(x)),bare=x=>!x.items.length&&!x.guidance?.length,current=live.filter(([x])=>!bare(x)),awaited=live.filter(([x])=>bare(x));
 const empty=q?bi('검색어에 맞는 워크숍이 없습니다.','No workshops match your search.'):bi('채택된 워크숍 목록이 아직 발표되지 않았습니다. 발표되면 자동으로 추가됩니다.','The accepted workshops have not been announced yet. They are added automatically once published.');
 el.innerHTML=`<div class="workshop-browser-heading"><div><h2 id="workshop-browser-title">${bi('학회별로 워크숍 찾기','Find workshops by conference')}</h2><p>${bi('학회를 고르거나 연구 주제로 검색하세요. 이름을 누르면 공식 사이트, ‘제출하기’를 누르면 제출 시스템이 열립니다.','Pick a conference or search a topic. A name opens the official site; Submit opens the submission system.')}</p></div></div>
 <div class="catalog-controls"><label><span>${bi('모든 학회에서 주제로 검색','Search a topic across all conferences')}</span><input id="catalog-query" type="search" value="${esc(q)}" placeholder="${bi('예: brain, robotics, language','e.g. brain, robotics, language')}"></label></div>
 <div class="catalog-tabs" role="group" aria-label="${bi('상위 학회와 연도','Parent conference and edition')}">${current.map(x=>tab(...x)).join('')}</div>${old.length?`<details class="catalog-past" ${pastOpen||!q&&W.finished(g)?'open':''}><summary>${bi('지난 회차 보기','Past editions')}</summary><div class="catalog-tabs">${old.map(x=>tab(...x)).join('')}</div></details>`:''}
 ${awaited.length?`<details class="catalog-past" data-awaited ${awaitedOpen||!q&&bare(g)?'open':''}><summary>${bi(`목록 발표를 기다리는 학회 ${awaited.length}곳`,`${awaited.length} conferences yet to announce workshops`)}</summary><div class="catalog-tabs">${awaited.map(x=>tab(...x)).join('')}</div></details>`:''}
 ${q?'':common(g)}${ready.length?`<h3 class="catalog-section">${bi('지금 낼 수 있는 워크숍','Open for submission')}<span>${ready.length}</span></h3>${rows('open',ready)}`:''}
 ${fold('closed',bi('제출이 끝난 워크숍','Submission closed'),closed.length,rows('closed',closed),!ready.length)}
 ${fold('none',bi('마감일이 확인되지 않은 워크숍','Deadline not confirmed'),none.length,reasons.map(([k,l])=>`<p class="catalog-reason">${bi(...MISSING[k])}</p>${rows(k,l)}`).join(''),!ready.length&&!closed.length)}
 ${pool.length?'':`<p class="catalog-empty">${empty}</p>`}<p class="catalog-checked">${g.status==='error'&&!q?bi('목록 갱신을 확인 중이며 마지막 확인 내용을 표시합니다. ','This list could not be refreshed; the last verified copy is shown. '):''}${bi('날짜는 각 공식 사이트에서 자동으로 읽었습니다. 제출 전에 공식 안내를 한 번 더 확인하세요.','Dates are read automatically from each official site. Check the site before submitting.')} ${g.items.length&&!q?`<a href="${esc(g.source)}" target="_blank" rel="noopener noreferrer">${bi('공식 채택 목록','Official accepted list')}</a> · `:''}${bi('확인','Checked')} ${esc(g.checked_at?.slice(0,10)||'')}</p>`;
}
el.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.catalog!==undefined){pastOpen=!!el.querySelector('.catalog-past:not([data-awaited])')?.open;awaitedOpen=!!el.querySelector('[data-awaited]')?.open;index=Number(b.dataset.catalog);q='';shown=new Set();render();el.querySelector(`[data-catalog="${index}"]`).focus({preventScroll:true});}if(b.dataset.more){shown.add(b.dataset.more);const folds=[...el.querySelectorAll('.catalog-fold[open]')].map(x=>x.dataset.fold);render();for(const k of folds)el.querySelector(`[data-fold="${k}"]`).open=true;}});
el.addEventListener('input',e=>{if(e.target.id!=='catalog-query')return;const start=e.target.selectionStart;q=e.target.value;shown=new Set();render();const input=el.querySelector('#catalog-query');input.focus();input.setSelectionRange(start,start);});
document.addEventListener('paper-season:render',e=>{if(lang!==e.detail.lang||zone!==e.detail.zone){lang=e.detail.lang;zone=e.detail.zone;render();}});render();
})();
