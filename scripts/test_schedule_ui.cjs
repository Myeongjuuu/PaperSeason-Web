const test=require('node:test'),assert=require('node:assert/strict');
const ui=require('../schedule-ui.js'),time=require('../time-format.js');
test('committee tasks are optional and no generic missing-stage list is synthesized',()=>{
 const c={milestones:{paper:{on:'2027-01-01'},meta_end:{on:'2027-02-01'}}};
 assert.deepEqual(ui.entries(c).map(x=>x.id),['paper']);assert.equal(ui.entries(c,true).length,2);
});
test('pending notices and official-reference states remain different',()=>{
 assert.equal(ui.label('not_announced','ko'),'일정 발표 대기');assert.equal(ui.label('official_reference','ko'),'공식 안내 참조');
});
test('real conflicting dates use neutral source comparisons with safe links',()=>{
 const html=ui.comparison({source:'https://aclrollingreview.org/dates',conflicting_dates:[{date:'2026-12-17',source:'https://a.org/'},{date:'2026-12-18',source:'https://b.org/'},{date:'bad',source:'javascript:alert(1)'}]},'ko');
 assert.match(html,/2026-12-17/);assert.match(html,/2026-12-18/);assert.doesNotMatch(html,/javascript:|수집|오류/);
});
test('month-only dates never acquire an invented day',()=>{
 assert.equal(time.format({month:'2027-02'},{lang:'ko'}),'2027년 2월 · 일자 미발표');assert.equal(time.format({month:'2027-02'}),'February 2027 · day to be announced');
});
test('finished dates are grouped by year and month, newest first, without losing any',()=>{
 const days=['2026-11-02','2027-01-05','2026-12-25','2026-12-03'],years=ui.archive(days,d=>d);
 assert.deepEqual(years.map(y=>[y.year,y.count]),[['2027',1],['2026',3]]);
 assert.deepEqual(years[1].months,[{month:'2026-12',items:['2026-12-25','2026-12-03']},{month:'2026-11',items:['2026-11-02']}]);
 assert.deepEqual(ui.archive([],d=>d),[]);
});
