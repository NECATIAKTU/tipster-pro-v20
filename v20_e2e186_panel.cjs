'use strict';
// Uses actual panel modules, only the isolated temporary rehearsal records.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const M=require('./v20_match181'),A=require('./v20_archive182'),R=require('./v20_result184'),C=require('./v20_coupon_source183');
const dir=process.argv[2],now=Date.parse(process.argv[3]);
const file=n=>JSON.parse(fs.readFileSync(path.join(dir,n),'utf8'));
const receipt=file('receipt.json'),state=file('daily_coupons183.json');
const d={offline:receipt.output,bindings:file('result_fixture_bindings184.json'),locks:file('locks.json'),results:file('verified_results170.json')};
for(const [k,n] of Object.entries({banko:'banko171.json',power:'power172.json',foryou:'foryou173.json'}))d[k]=C.merge(k,file(n),state);
const index=M.build(d,now),rows=A.archivedRows(index),counts=A.counts(rows);
const totals={correct:0,wrong:0,pending:0};
const byMotor={};
for(const r of Object.values(d.locks)){
 const suffix=r.id.split(':').at(-1);
 const expected=Number(suffix)%3===0?'Doğru':Number(suffix)%3===1?'Yanlış':'Bekleyen';
 const state=expected==='Doğru'?'correct':expected==='Yanlış'?'wrong':'pending';
 totals[state]++;
 byMotor[r.engine]??={correct:0,wrong:0,pending:0};byMotor[r.engine][state]++;
 const g=index.find('lock',r.id,r.kickoff);
 assert.ok(g,'Match detail missing');
 assert.equal(g,index.find('offline',suffix,r.kickoff),'Provider and research entries did not join by exact identity');
 const rec=g.records.filter(x=>x.source==='V20 • kilitli seçim'&&x.motor===r.engine);
 assert.equal(rec.length,1);assert.equal(rec[0].state,expected);
 assert.ok(g.records.some(x=>x.source==='V20 eski araştırma arşivi'&&x.motor===r.engine),'Calculated motor missing from match detail: '+r.engine+' / '+r.id);
 assert.equal(R.perfRows(d.locks,d.results,r.engine,0,now,d.bindings).find(x=>x.id===r.id).state,expected);
 assert.equal(rows.filter(x=>x.motor===r.engine&&x.state===state&&x.matchKey===g.key).length,1);
}
assert.equal(index.groups.length,receipt.output.rows.length);
assert.equal(counts.total,Object.values(d.locks).length);
for(const [key,value] of Object.entries(totals)){
 assert.ok(value>0);
 assert.equal(counts[key],value);
 assert.equal(A.filter(rows,{state:key}).length,value);
}
for(const [motor,stats] of Object.entries(byMotor))for(const [state,value] of Object.entries(stats))assert.equal(A.filter(rows,{motor,state}).length,value);
const groups=A.coupons(d,index,now);
assert.equal(groups.length,3);
for(const group of groups){
 assert.ok(group.stats&&group.rows.length===group.originalCount&&group.rows.every(r=>r.link));
 assert.equal(group.stats.total,group.rows.length);
 assert.equal(group.stats.correct+group.stats.wrong+group.stats.pending,group.rows.length);
 assert.equal(A.filterCoupons(groups,{type:group.type}).length,1);
}
const p=d.power['2026-12-14'].rows;
assert.equal(new Set(p.map(x=>x.id)).size,p.length);
assert.equal(new Set(p.map(x=>x.engine)).size,p.length);
// A changed team ID in a result must immediately remove credit from detail and performance.
const altered=structuredClone(d);
for(const result of Object.values(altered.results))if(Number(result.event_id)%3===0)result.home_team_id='999999';
const ia=M.build(altered,now),ca=A.counts(A.archivedRows(ia));
assert.equal(ca.correct,0);assert.equal(ca.pending,totals.pending+totals.correct);
console.log(JSON.stringify({match_details:index.groups.length,correct:totals.correct,wrong:totals.wrong,pending:totals.pending,motor_performance:byMotor,whole_coupon_groups:groups.length,coupon_rows:Object.fromEntries(groups.map(g=>[g.type,g.rows.length])),power_unique_matches:true,identity_conflict_removes_credit:true,actual_browser_test:false}));
