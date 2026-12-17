'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {validate,load}=require('./v20_current_panel193'),M=require('./v20_match181');
const owners=JSON.parse(fs.readFileSync('motor_ulke_dagilimi.json'));
const scope=['eng.1','eng.2','ger.1','ger.2','ger.3','tur.1','tur.2','gre.1','pol.1','rsa.1','ita.1','ita.2','bel.1','swe.1','ind.1','fra.1','fra.2','ned.1','ned.2','sco.1','sco.2','sco.3','aus.1','aus.w.1','bra.1','arg.1','arg.2','arg.3','crc.1','bol.1','uru.1','esp.1','jpn.1','mex.1','col.1','usa.1','slv.1'];
const now=Date.parse('2026-12-17T12:00:00Z');
function data(){const p={publish:false,probabilities:{'1.5':90,'2.5':70,'3.5':50,'4.5':30,'5.5':15,'6.5':5}};
return {schema:193,mode:'current_offline_research',production:false,live_verified:false,publication_blocked:true,scope_version:192,daily_route_count:30,as_of:'2026-12-17T10:00:00Z',valid_until:'2026-12-18T10:00:00Z',receipt_sha256:'a'.repeat(64),calculation_sha256:'b'.repeat(64),fixture_coverage:{requested:scope,verified:scope.filter(l=>!['ger.3','pol.1'].includes(l)),held:{'ger.3':'HTTP_400','pol.1':'HTTP_400'}},fixture_count:1,counts:{'PUSULA X':1},rows:[{id:'123',owner:'PUSULA X',fixture:{lig:'eng.1',ev:'Arsenal',dep:'Chelsea',tarih:'2026-12-17T18:00:00Z'},source_identity:{event_id:'123',home_team_id:'1',away_team_id:'2'},predictions:{'PUSULA X':p}}]}}
test('current panel uses exact owner and match source; no official or live choice',()=>{
 const d=validate(data(),owners,now);
 const match=M.build({current:d},now).find('current','123',d.rows[0].fixture.tarih);
 assert.equal(match.records.length,1);assert.equal(match.records[0].motor,'PUSULA X');assert.equal(match.records[0].choice,undefined);assert.equal(match.live,false);
 assert.ok(match.records[0].source.includes('güncel'));
});
test('expired/future data fails closed and already-started matches disappear',()=>{
 assert.throws(()=>validate(data(),owners,Date.parse('2026-12-18T10:00:00Z')));
 assert.throws(()=>validate(data(),owners,Date.parse('2026-12-17T09:00:00Z')));
 assert.equal(validate(data(),owners,Date.parse('2026-12-17T18:00:00Z')).rows.length,0);
});
test('wrong motor, duplicate event, changed identity and invalid probabilities rejected',()=>{
 for(const change of [
  d=>d.rows[0].owner='HADES X',
  d=>{d.rows[0].predictions['HADES X']=d.rows[0].predictions['PUSULA X'];d.counts['HADES X']=1;},
  d=>{d.rows.push(d.rows[0]);d.fixture_count=2},
  d=>d.rows[0].source_identity.event_id='124',
  d=>d.rows[0].predictions['PUSULA X'].probabilities['3.5']=95,
  d=>d.counts['PUSULA X']=2,
  d=>d.production=true,
  d=>d.fixture_coverage.held['eng.1']='HTTP_400',
  d=>d.fixture_coverage.verified=d.fixture_coverage.verified.filter(l=>l!=='eng.1'),
  d=>d.rows[0].predictions['PUSULA X'].publish=true
 ]){const d=data();change(d);assert.throws(()=>validate(d,owners,now))}
});
test('missing current feed cannot silently substitute old archive',async()=>{
 const requests=[];
 await assert.rejects(load(async(path,options)=>{requests.push([path,options]);return {ok:false}},now));
 assert.equal(requests.length,2);assert.ok(requests.every(([p,o])=>!p.includes('offline_motor_outputs')&&o.cache==='no-store'));
});
