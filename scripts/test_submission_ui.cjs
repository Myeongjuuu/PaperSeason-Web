const test=require('node:test');
const assert=require('node:assert/strict');
const S=require('../submission-ui.js');
const now=new Date('2026-12-26T05:00:00Z'),venue={source:'https://w.org/',submission:{links:[{system:'OpenReview',kind:'commit',url:'https://openreview.net/group?id=X/2027/ARR_Commitment'},{system:'OpenReview',kind:'submit',url:'https://openreview.net/group?id=X/2027'}],items:[{type:'full',max:8,refs:'excluded'},{type:'short',min:2,max:4}],review:'double',source:'https://w.org/cfp'}};
const paper={stage:'paper',at:'2026-12-28T23:59:00-12:00'};
test('an open deadline shows what to send and where',()=>{
 const h=S.html(venue,[paper],{now});assert.match(h,/최대 8쪽 · 참고문헌 제외/);assert.match(h,/2–4쪽/);assert.match(h,/submit-go" href="https:\/\/openreview\.net\/group\?id=X\/2027"/);assert.match(h,/이중 익명/);assert.match(h,/https:\/\/w\.org\/cfp/);
 const en=S.html(venue,[paper],{now,lang:'en'});assert.doesNotMatch(en,/[가-힣]/);
});
test('nothing to submit means no panel, including after the deadline passes',()=>{
 assert.equal(S.html(venue,[{stage:'notification',on:'2027-01-20'}],{now}),'');assert.equal(S.html(venue,[paper],{now:new Date('2026-12-29T12:00:00Z')}),'');assert.notEqual(S.html(venue,[paper],{now:new Date('2026-12-29T11:00:00Z')}),'');
});
test('without a confirmed portal the reader is sent to the official page',()=>{
 const h=S.html({source:'https://w.org/'},[paper],{now});assert.match(h,/공식 제출 안내 열기/);assert.match(h,/아직 확인되지 않았습니다/);
});
test('a commitment step leads to the commitment page',()=>{assert.equal(S.links(venue,'commitment')[0].kind,'commit');assert.equal(S.links(venue,'paper')[0].kind,'submit');});
test('unsafe addresses are never linked',()=>{assert.doesNotMatch(S.html({source:'javascript:alert(1)',submission:{links:[{system:'X',kind:'submit',url:'javascript:alert(1)'}]}},[paper],{now}),/javascript:/);});
test('common dates never offer a submission button',()=>{const h=S.html({source:'https://iclr.cc/',guidance:true},[paper],{now});assert.match(h,/워크숍마다 다릅니다/);assert.doesNotMatch(h,/<a /);});
