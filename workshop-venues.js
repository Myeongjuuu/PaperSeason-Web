(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else{root.PaperWorkshops=api;if(root.WORKSHOP_CATALOG&&root.CONFERENCES)root.CONFERENCES=root.CONFERENCES.concat(api.venues(root.WORKSHOP_CATALOG,root.CONFERENCES,root.STAGES));}})(typeof window==='object'?window:globalThis,function(){
 'use strict';
 const SUBMIT=['abstract','short_abstract','paper'],day=r=>(r.at||r.on||r.date||'').slice(0,10);
 const GUIDE={paper:['워크숍 논문 제출 권장일 · 공통','Suggested workshop submission date · common'],notification:['워크숍 채택 통보 기한 · 공통','Workshop notification deadline · common'],conference:['워크숍 개최','Workshop']};
 const type=stage=>stage==='conference'?'conference':stage==='notification'?'review':'submission';
 // Sites are compared by host, plus the page name on shared hosts such as Google Sites.
 function siteKey(url){try{const u=new URL(url),p=u.pathname.split('/').filter(Boolean),h=u.hostname.replace(/^www\./,'');return h==='sites.google.com'?[h,...p.slice(0,2)].join('/'):h;}catch{return '';}}
 // Workshop titles are whole sentences; organisers' own acronym or lead phrase is what people recognise.
 const CONF='NeurIPS|ICLR|ICML|AAAI|CVPR|ICCV|ECCV|ACL|EACL|NAACL|EMNLP|COLM|AISTATS|UAI|IJCAI|ICRA|IROS|CoRL|ICASSP|INTERSPEECH|Interspeech|MICCAI|ISBI|EMBC|BHI|COSYNE|CCN',NTH='\\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth';
 const HEAD=new RegExp(`^(?:the\\s+)?(?:(?:${NTH})\\s+)?(?:(?:annual|international|joint|multidisciplinary|${CONF})\\s+)*`,'i');
 function brief(title,year){
  const yy=String(year).slice(2),tail=new RegExp(`(?:\\s*[-–:@,]?\\s*(?:at\\s+)?(?:(?:${CONF})[- ]?)?(?:${year}|[’'‘]${yy})|\\s*(?:at\\s+)?(?:${CONF})-${yy}|-${yy})$`);
  const clean=s=>s.replace(new RegExp(`^(?:${CONF})\\s+20\\d\\d\\s+`),'').replace(tail,'').trim(),t=clean(title.trim()),acronymLike=s=>(s.match(/[A-Z]/g)||[]).length>1;
  const [,lead='',rest='']=t.match(/^(.{2,70}?)(?::\s| [–—-] )(.+)$/)||[],named=s=>[...s.matchAll(/\(([^()]{2,22})\)/g)].map(m=>clean(m[1])).find(x=>x.length>1&&acronymLike(x)&&!/\bACL\b|workshop|edition|formerly/i.test(x));
  const plain=s=>clean(s)&&HEAD.exec(s)[0]===''&&!/^workshop\b/i.test(s);
  if(lead&&plain(lead)&&clean(lead).length<=26)return clean(lead);
  const short=named(lead)||named(t);if(short)return short;
  if(/^[A-Z]\S{2,15}$/.test(rest)&&acronymLike(rest))return rest;
  // 'The 4th International Workshop on X' reads as 'X'; 'The 2nd X Workshop: …' too.
  const base=(lead||t).replace(HEAD,''),before=base.match(/^((?!workshop\b)\S+(?:\s\S+){0,4}?)\s+workshop(?:$|\s+on\b)/i)?.[1];
  if(before&&!/[&,]$/.test(before))return clean(before);
  const topic=clean(base.replace(/^workshop\s+(?:on|for|of)\s+(?:the\s+)?/i,''));
  const out=lead&&topic.length<8?t:topic||t;return out[0].toUpperCase()+out.slice(1);
 }
 // The full title without the part already shown as the name.
 const subtitle=(title,name)=>{const rest=title.startsWith(name)?title.slice(name.length).replace(/^\s*20\d\d/,''):title,cut=rest.replace(/^\s*[:–—-]\s+/,'');return rest===title?title:cut===rest?(rest.trim()?title:''):cut;};
 function event(r,label,labelEn){const e={stage:r.stage,label,labelEn,type:type(r.stage),source:r.source,original:r.original};
  if(r.at)e.at=r.at;else if(r.on)Object.assign(e,{date:r.on,end:r.on,dateOnly:true},r.local_time?{local_time:r.local_time}:{});else Object.assign(e,{date:r.date,end:r.end||r.date});return e;}
 function build(base,dates,names,labels){
  const count={},milestones={};for(const r of dates)count[r.stage]=(count[r.stage]||0)+1;
  for(const r of dates)if(!milestones[r.stage]){const {label,stage,...rest}=r;milestones[stage]=rest;}
  // Several tracks keep the organisers' own wording, so each deadline stays distinguishable.
  const events=dates.map(r=>{const [ko,en]=labels?.[r.stage]||[r.stage==='conference'?'워크숍 개최':names[r.stage]||r.stage],track=!labels&&count[r.stage]>1?' · '+r.label:'';return event(r,ko+track,en||(track?r.label:undefined));});
  return {...base,kind:'workshop',events,milestones};
 }
 function venues(catalog,conferences,stages){
  const names=Object.fromEntries((stages||[]).map(s=>[s.id,s.label])),curated=new Set(conferences.filter(c=>c.kind==='workshop').map(c=>`${c.parent}:${c.year}:${siteKey(c.source)}`)),out=[];
  for(const g of catalog.groups){
   const parent=conferences.find(c=>c.kind!=='workshop'&&c.name===g.parent&&c.year===g.year),location=parent?.location||g.parent+' '+g.year;
   if(g.guidance?.length)out.push(build({id:`wsg-${g.parent.toLowerCase()}-${g.year}`,name:g.parent+' Workshops',fullName:`${g.parent} ${g.year} 워크숍 공통 일정 · 실제 마감은 워크숍마다 다를 수 있습니다. / Common dates; each workshop may set its own.`,parent:g.parent,year:g.year,field:parent?.field||'ML',location,source:g.guidance[0].source,tags:['공통','common'],guidance:true},g.guidance,names,GUIDE));
   for(const i of g.items){
    if(!i.dates?.length||curated.has(`${g.parent}:${g.year}:${siteKey(i.site||i.url)}`))continue;
    out.push(build({id:'ws-'+i.id,name:brief(i.title,g.year),fullName:i.title,parent:g.parent,year:g.year,field:i.field,location,source:i.site||i.url,tags:[],submission:i.submission},i.dates,names));
   }
  }
  return out;
 }
 const passed=(r,now)=>r.at?Date.parse(r.at)<=now.getTime():day(r)<now.toISOString().slice(0,10);
 /** The deadline to act on: the next open one, otherwise the last that closed. */
 function deadline(item,now=new Date()){
  const all=(item.dates||[]).filter(r=>SUBMIT.includes(r.stage)).sort((a,b)=>day(a).localeCompare(day(b))),open=all.find(r=>!passed(r,now));
  return open?{record:open,open:true}:all.length?{record:all[all.length-1],open:false}:null;
 }
 /** How the previous edition was spread; a reference range, never a predicted date. */
 function lastEdition(catalog,parent,year){
  const g=catalog.groups.filter(g=>g.parent===parent&&g.year<year&&g.items.length).sort((a,b)=>b.year-a.year)[0];if(!g)return null;
  const days=g.items.map(i=>(i.dates||[]).filter(r=>r.stage==='paper').map(day).sort()[0]).filter(Boolean).sort();if(days.length<5)return null;
  const at=q=>days[Math.round((days.length-1)*q)];return {year:g.year,count:days.length,from:at(.1),middle:at(.5),to:at(.9)};
 }
 /** Over once the meeting has ended, or every collected date of the edition has passed. */
 function finished(g,now=new Date()){const today=now.toISOString().slice(0,10);if(g.status==='waiting')return false;if(g.over)return true;const ends=[...(g.guidance||[]),...g.items.flatMap(i=>i.dates||[])].filter(r=>r.stage==='conference').map(r=>r.end||r.date).sort();return ends.length?ends[ends.length-1]<today:g.meeting?.end?g.meeting.end<today:g.year<now.getUTCFullYear();}
 const submits=r=>SUBMIT.includes(r.stage);
 return {brief,subtitle,finished,submits,venues,deadline,lastEdition,siteKey,day};
});
