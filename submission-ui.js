(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.PaperSubmission=api;})(typeof window==='object'?window:globalThis,function(){
 'use strict';
 // Stages that are completed by sending something to the venue's submission system.
 const SENDS=['abstract','short_abstract','late_abstract','paper','paper_update','supplement','commitment'],PROFILE=['profile','coauthor_profile'];
 const TYPES={full:['본논문 (Full·Long)','Full / long paper'],regular:['정규 논문 (Regular)','Regular paper'],short:['단문 (Short)','Short paper'],extended:['확장 초록','Extended abstract'],abstract:['초록','Abstract'],tiny:['타이니 페이퍼','Tiny paper'],position:['포지션 페이퍼','Position paper'],demo:['데모','Demo paper'],poster:['포스터','Poster'],wip:['진행 중인 연구','Work in progress'],nonarchival:['비수록(Non-archival) 논문','Non-archival paper'],paper:['논문','Paper']};
 const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),web=u=>/^https?:\/\//i.test(u||'')?u:'';
 const passed=(e,now)=>e.at?Date.parse(e.at)<=now.getTime():(e.on||e.date||'')<new Date(now.getTime()+9*36e5).toISOString().slice(0,10);
 /** The next thing that still has to be sent to this venue. */
 function due(events,now=new Date()){return events.filter(e=>SENDS.includes(e.stage)&&(e.at||e.on||e.date)&&!passed(e,now)).sort((a,b)=>String(a.at||a.on||a.date).localeCompare(String(b.at||b.on||b.date)))[0]||null;}
 function pages(x,lang){const ko=lang==='ko',n=x.min?`${x.min}–${x.max}`:x.max,refs=x.refs==='excluded'?(ko?'참고문헌 제외':'excluding references'):x.refs==='included'?(ko?'참고문헌 포함':'including references'):'';return (ko?`${x.min?'':'최대 '}${n}쪽`:`${x.min?'':'up to '}${n} page${x.max>1?'s':''}`)+(refs?' · '+refs:'');}
 /** Links in the order they are needed: reviewed papers go to the commitment page once that is the next step. */
 function links(venue,stage){const all=(venue.submission?.links||[]).filter(l=>web(l.url)),commit=l=>l.kind==='commit',only=stage==='commitment'?all.filter(commit):all;return [...only].sort((a,b)=>commit(a)-commit(b));}
 function name(l,lang,first){const ko=lang==='ko';if(l.kind==='commit')return ko?'ARR 심사받은 논문 커밋':'Commit an ARR-reviewed paper';return ko?`${l.system}에서 ${first?'제출하기':'제출'}`:`Submit on ${l.system}`;}
 /** Panel body; empty when nothing is left to submit. */
 function html(venue,events,{lang='ko',selected=null,now=new Date()}={}){
  const next=due(events,now);if(!next)return '';
  // Common dates of a parent conference: every workshop there takes its own submissions.
  if(venue.guidance)return `<h3>${lang==='ko'?'제출 안내':'How to submit'}</h3><p>${lang==='ko'?'제출 사이트와 분량은 워크숍마다 다릅니다. 워크숍 목록이 발표되면 각 워크숍의 제출 링크가 추가됩니다.':'Each workshop has its own submission site and page limits. Links are added once the workshops are announced.'}</p>`;
  const ko=lang==='ko',s=venue.submission||{},ls=links(venue,next.stage),guide=web(s.guide)||web(s.source)||web(next.source)||web(venue.source),out=(u,cls,text)=>`<a class="${cls}" href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(text)}<span aria-hidden="true"> ↗</span></a>`;
  const facts=(s.items||[]).filter(x=>TYPES[x.type]).map(x=>`<div><dt>${TYPES[x.type][ko?0:1]}</dt><dd>${pages(x,lang)}</dd></div>`).join('');
  const profile=selected&&PROFILE.includes(selected.stage)?out('https://openreview.net/signup','submit-more',ko?'OpenReview 프로필 만들기':'Create an OpenReview profile'):'';
  return `<h3>${ko?'제출 안내':'How to submit'}</h3>${facts?`<dl>${facts}</dl>`:`<p>${ko?'제출물 형식과 분량은 공식 안내에서 확인하세요.':'See the official instructions for formats and page limits.'}</p>`}${s.review?`<p>${s.review==='double'?(ko?'이중 익명 심사: 저자 이름을 가리고 제출합니다.':'Double-blind review: submit without author names.'):(ko?'단일 익명 심사':'Single-blind review')}</p>`:''}
   <div class="submit-actions">${ls.map((l,i)=>out(l.url,i?'submit-more':'submit-go',name(l,lang,!i))).join('')||out(guide,'submit-go',ko?'공식 제출 안내 열기':'Open the official instructions')}${profile}</div>
   <p class="submit-links">${ls.length&&guide?out(guide,'',ko?'공식 제출 안내':'Official instructions'):''}${web(s.template)?out(s.template,'',ko?'논문 양식':'Paper template'):''}</p>
   ${ls.length||facts?`<p class="submit-note">${ko?'공식 사이트에서 자동으로 읽은 정보입니다. 제출 전에 공식 안내를 확인하세요.':'Read automatically from the official site. Check it before submitting.'}</p>`:`<p class="submit-note">${ko?'제출 사이트 링크가 아직 확인되지 않았습니다.':'No submission link has been confirmed yet.'}</p>`}`;
 }
 return {due,html,links,name,pages,SENDS};
});
