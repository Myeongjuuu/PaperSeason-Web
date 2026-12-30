(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.PaperSchedule=api;})(typeof window==='object'?window:globalThis,function(){
 'use strict';
 const committee=new Set(['peer','peer_end','meta_start','meta_end','reviewer_discussion_end']);
 const hasDate=r=>!!(r&&(r.at||r.on||r.date||r.month));
 function entries(c,includeCommittee=false){
  const states=c.schedule?.stages||Object.fromEntries(Object.entries(c.milestones||{}).filter(([,r])=>hasDate(r)).map(([s,r])=>[s,{state:r.conflicting_dates?'source_difference':'published',audience:committee.has(s)?'committee':'author',source:r.source||c.source}]));
  return Object.entries(states).filter(([s,p])=>includeCommittee||p.audience!=='committee'&&!committee.has(s)).map(([id,p])=>({id,publication:p,...(c.milestones||{})[id]}));
 }
 function label(state,lang='en'){
  const labels={published:['공식 일정','Published date'],source_difference:['공식 안내별 날짜','Dates in official notices'],not_announced:['일정 발표 대기','Date to be announced'],official_reference:['공식 안내 참조','See official notice'],submission_closed:['접수 종료','Submissions closed']};
  return (labels[state]||labels.official_reference)[lang==='ko'?0:1];
 }
 const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 function comparison(r,lang='en'){
  if(!r?.conflicting_dates?.length)return '';
  const rows=[],seen=new Set();for(const x of r.conflicting_dates){try{const u=new URL(x.source);if(!['https:','http:'].includes(u.protocol))continue;const key=u.origin+u.pathname.replace(/\/$/,'')+'|'+x.date;if(seen.has(key))continue;seen.add(key);rows.push(`<li><a href="${esc(u.href)}" target="_blank" rel="noopener noreferrer"><time>${esc(x.date)}</time><span>${esc(u.hostname)}</span></a></li>`);}catch{}}
  return `<details class="source-comparison"><summary>${label('source_difference',lang)}</summary><ul>${rows.join('')}</ul>${r.source==='https://aclrollingreview.org/dates'?`<p>${lang==='ko'?'표시 날짜는 ARR 회차 일정을 따릅니다.':'The displayed date follows the ARR cycle schedule.'}</p>`:''}</details>`;
 }
 /** Finished dates by year, then by month, newest first. `dayOf` gives YYYY-MM-DD. */
 function archive(items,dayOf){
  const years=new Map();
  for(const [day,item] of items.map(x=>[dayOf(x),x]).sort((a,b)=>b[0].localeCompare(a[0]))){
   const y=day.slice(0,4),m=day.slice(0,7);if(!years.has(y))years.set(y,{year:y,count:0,months:new Map()});
   const g=years.get(y);g.count++;if(!g.months.has(m))g.months.set(m,[]);g.months.get(m).push(item);
  }
  return [...years.values()].map(g=>({...g,months:[...g.months].map(([month,items])=>({month,items}))}));
 }
 return {archive,hasDate,entries,label,comparison};
});
