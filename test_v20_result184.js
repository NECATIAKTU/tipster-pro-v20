'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),R=require('./v20_result184');
function evidence(r,home='Arsenal',away='Chelsea',league='eng.1',score=[2,1],verified_at='2026-12-18T17:00:00Z'){
 const b={match_id:r.id,provider:'ESPN',event_id:'401234567',league,home,away,kickoff:r.kickoff,bound_at:r.locked_at,binding_sha256:'a'.repeat(64)};
 return {bindings:{schema_version:1,bindings:{[r.id]:b}},results:{[r.id]:{verification_version:184,status:'FINISHED',regulation_time:true,match_id:r.id,provider:b.provider,event_id:b.event_id,league,home,away,kickoff:r.kickoff,verified_at,score,proof_sha256:'b'.repeat(64),binding_sha256:b.binding_sha256}}};
}
module.exports={evidence};
if(require.main===module){
 const r={engine:'PUSULA X',id:'a',choice:'2.5 UST',kickoff:'2026-12-18T15:00:00Z',locked_at:'2026-12-18T13:00:00Z',probabilities:{'2.5':70}},now=Date.parse('2026-12-18T18:00:00Z');
 test('proved final score accepted, absent or contradictory binding stays pending',()=>{
  const {results,bindings}=evidence(r);assert.deepEqual(R.scoreFor(r,results,bindings,now),[2,1]);assert.equal(R.scoreFor(r,results,{},now),null);
  for(const v of [{...results.a,score:[2,1.5]},{...results.a,kickoff:'2026-12-18T15:01:00Z'},{...results.a,event_id:'999'},{...results.a,home:'Arsenal U21'},{...results.a,regulation_time:false},{...results.a,verified_at:'2026-12-19T00:00:00Z'},{...results.a,proof_sha256:''}])assert.equal(R.scoreFor(r,{a:v},bindings,now),null);
 });
 test('stage 185 provider team IDs must agree at final settlement',()=>{
  const {results,bindings}=evidence(r);Object.assign(bindings.bindings.a,{home_team_id:'1',away_team_id:'2'});
  assert.equal(R.scoreFor(r,results,bindings,now),null);
  Object.assign(results.a,{home_team_id:'1',away_team_id:'2'});assert.deepEqual(R.scoreFor(r,results,bindings,now),[2,1]);
  results.a.away_team_id='3';assert.equal(R.scoreFor(r,results,bindings,now),null);
 });
 test('coupon must agree exactly with official lock, legacy result not credited',()=>{
  const {results,bindings}=evidence(r),l={'PUSULA X|a':r};
  assert.equal(R.perfRows(l,results,r.engine,0,now,bindings)[0].state,'Doğru');
  assert.equal(R.perfRows(l,results,r.engine,0,now,bindings,{})[0].state,'Bekleyen');
  assert.equal(R.perfRows(l,{a:{status:'FINISHED',score:[2,1],verified_at:'2026-12-18T17:00:00Z'}},r.engine,0,now,bindings)[0].state,'Bekleyen');
 });
}
