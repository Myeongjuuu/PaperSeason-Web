const test=require('node:test');
const assert=require('node:assert/strict');
const W=require('../workshop-venues.js');
const stages=[{id:'paper',label:'본논문 제출'},{id:'notification',label:'채택 결과 발표'}];
const parent={id:'eacl27',name:'EACL',year:2027,field:'NLP',location:'Athens',kind:'conference'};
const item=(id,dates,extra={})=>({id,title:'Workshop '+id,url:`https://${id}.org/`,field:'NLP',dates,...extra});
const catalog=(items,extra={})=>({groups:[{parent:'EACL',year:2027,items,...extra}]});
const at=d=>d+'T23:59:00-12:00';
test('a dated workshop joins the board with its own dates and its parent location',()=>{
 const [v]=W.venues(catalog([item('a',[{stage:'paper',label:'Submission deadline',at:at('2026-12-28'),source:'https://a.org/cfp'},{stage:'conference',label:'Workshop',date:'2027-03-13',end:'2027-03-13',source:'https://a.org/'}])]),[parent],stages);
 assert.equal(v.kind,'workshop');assert.equal(v.location,'Athens');assert.deepEqual(v.events.map(e=>e.label),['본논문 제출','워크숍 개최']);assert.equal(v.milestones.paper.at,at('2026-12-28'));assert.equal(v.events[0].source,'https://a.org/cfp');
});
test('workshops without published dates are never put on the calendar',()=>{assert.deepEqual(W.venues(catalog([item('a',[])]),[parent],stages),[]);});
test('separate tracks keep distinguishable labels',()=>{
 const [v]=W.venues(catalog([item('a',[{stage:'paper',label:'Archival papers',on:'2026-12-01'},{stage:'paper',label:'Non-archival papers',on:'2027-01-10'}])]),[parent],stages);
 assert.deepEqual(v.events.map(e=>e.label),['본논문 제출 · Archival papers','본논문 제출 · Non-archival papers']);
});
test('a workshop with its own adapter is not listed twice',()=>{
 const own={id:'x',kind:'workshop',parent:'EACL',year:2027,source:'https://www.a.org/index.html'};
 assert.deepEqual(W.venues(catalog([item('a',[{stage:'paper',label:'d',on:'2026-12-01'}])]),[parent,own],stages),[]);
});
test('common dates are labelled as the parent recommendation, not a workshop deadline',()=>{
 const [v]=W.venues(catalog([],{guidance:[{stage:'paper',label:'Suggested',at:at('2027-02-01'),source:'https://iclr.cc/'}]}),[parent],stages);
 assert.match(v.events[0].label,/권장일/);assert.match(v.events[0].labelEn,/Suggested/);
});
test('the actionable deadline is the next open one, honouring AoE',()=>{
 const i=item('a',[{stage:'paper',label:'x',at:at('2026-12-25')},{stage:'paper',label:'y',on:'2027-01-17'}]);
 assert.equal(W.deadline(i,new Date('2026-12-26T06:00:00Z')).record.label,'x');
 assert.equal(W.deadline(i,new Date('2026-12-26T13:00:00Z')).record.label,'y');
 assert.equal(W.deadline(i,new Date('2027-02-01T00:00:00Z')).open,false);
 assert.equal(W.deadline(item('b',[{stage:'conference',date:'2027-03-13'}])),null);
});
test('the previous edition is a reference only when enough workshops published dates',()=>{
 const past=n=>({parent:'EACL',year:2026,items:Array.from({length:n},(_,k)=>item('p'+k,[{stage:'paper',label:'d',on:`2026-01-${String(k+1).padStart(2,'0')}`}]))});
 assert.equal(W.lastEdition({groups:[past(4)]},'EACL',2027),null);
 const r=W.lastEdition({groups:[past(11)]},'EACL',2027);assert.deepEqual([r.year,r.count,r.from,r.middle,r.to],[2026,11,'2026-01-02','2026-01-06','2026-01-10']);
});
test('long titles become the name people use, keeping the full title',()=>{
 for(const [title,name] of [
  ['CHOMPS: Second Workshop on Confabulations, Hallucinations and Overgenerations','CHOMPS'],
  ['The 1st Multidisciplinary Workshop on NLP for Democracies (MultiDems)','MultiDems'],
  ['VarDial 2027: The Fourteenth Workshop on NLP for Similar Languages','VarDial'],
  ['The 23rd Workshop on Multiword Expressions (MWE 2027)','MWE'],
  ['The Third Workshop on Ancient Language Processing','Ancient Language Processing'],
  ['The Fourth NeusymBridge Workshop on Bridging Neurons and Symbols','NeusymBridge'],
  ['Eighth Workshop on Privacy in Natural Language Processing: PrivateNLP','PrivateNLP'],
  ['3rd Social Simulation with LLMs Workshop: From Proxies to Populations','Social Simulation with LLMs'],
  ['The First Workshop on Medical World Models at AAAI-27','Medical World Models'],
  ['DiffuLM – Diffusion Language Models: Foundations','DiffuLM'],['Slavic NLP 2027','Slavic NLP']])assert.equal(W.brief(title,2027),name);
 const [v]=W.venues(catalog([item('a',[{stage:'paper',label:'d',on:'2027-01-02'}],{title:'ORACLE: Second Workshop on Open Reasoning'})]),[parent],stages);assert.deepEqual([v.name,v.fullName],['ORACLE','ORACLE: Second Workshop on Open Reasoning']);
});
test('an edition is past only after its last meeting day; an unannounced list is not past',()=>{
 const g={year:2027,items:[item('a',[{stage:'conference',date:'2027-03-13',end:'2027-03-14'}])]};
 assert.equal(W.finished(g,new Date('2027-03-14T10:00:00Z')),false);assert.equal(W.finished(g,new Date('2027-03-15T10:00:00Z')),true);assert.equal(W.finished({year:2027,status:'waiting',items:[]},new Date('2026-12-26')),false);
});
test('the second line does not repeat the name',()=>{
 assert.equal(W.subtitle('CHOMPS: Second Workshop on X','CHOMPS'),'Second Workshop on X');assert.equal(W.subtitle('VarDial 2027: The Fourteenth Workshop','VarDial'),'The Fourteenth Workshop');
 assert.equal(W.subtitle('Slavic NLP 2027','Slavic NLP'),'');assert.equal(W.subtitle('The 23rd Workshop on Multiword Expressions (MWE 2027)','MWE'),'The 23rd Workshop on Multiword Expressions (MWE 2027)');
});
