'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {evidence}=require('./test_v20_result184');
const M=require('./v20_match181'),L=require('./v20_live180');
const kick='2026-12-18T15:00:00Z',now=Date.parse('2026-12-18T14:00:00Z');
const f={lig:'eng.1',ev:'Arsenal',dep:'Chelsea',tarih:kick};
const p={publish:false,probabilities:{'2.5':73,'3.5':41},score:[2,1]};
const offline=(rows)=>({production:false,publication_blocked:true,rows});
const row=(id,fixture=f)=>({id,fixture,predictions:{'PUSULA X':p,'ATLAS X':p}});
const live=(motor,overrides={})=>({fixture_id:'l1',motor,home:'Arsenal',away:'Chelsea',league:'eng.1',minute:30,home_goals:0,away_goals:1,status:'LIVE',phase:'live',market:'2.5 OVER',locked_at:'2026-12-18T13:58:00Z',observed_at:'2026-12-18T13:59:00Z',...overrides});
test('same fixture combines independent sources; no score forecast/choice fabricated',()=>{
 const x=M.build({offline:offline([row('a')]),mersin:{maclar:[{id:'b',lig:f.lig,ev_sahibi:f.ev,deplasman:f.dep,tarih:kick,motorlar:{MERSIN:{'2.5':65},'RADAR X':{sapma:1}}}]}},now,L.rows);
 assert.equal(x.groups.length,1);const g=x.find('offline','a',kick);assert.equal(g.records.length,4);assert.equal(x.find('mersin','b',kick),g);assert.ok(g.records.every(r=>!r.choice&&!r.actual&&!('score' in r)));assert.deepEqual(g.records.find(r=>r.motor==='RADAR X').probabilities,{});
});
test('different teams, leagues, time or home/away never merge',()=>{
 const x=M.build({offline:offline([row('a'),row('b',{...f,ev:'Arsenal U21'}),row('c',{...f,lig:'eng.2'}),row('d',{...f,tarih:'2026-12-18T15:01:00Z'}),row('e',{...f,ev:f.dep,dep:f.ev})])});
 assert.equal(x.groups.length,5);
});
test('ambiguous source identifier cannot resolve to an incorrect match',()=>{
 const x=M.build({offline:offline([row('a'),row('a',{...f,ev:'Arsenal U21'})])});assert.equal(x.find('offline','a',kick),undefined);
});
test('live records are fresh, separate from prematch, and grouped by fixture',()=>{
 const x=M.build({offline:offline([row('a')]),live:{connected:true,predictions:[live('A'),live('B'),live('stale',{observed_at:'2026-12-18T13:50:00Z',locked_at:'2026-12-18T13:49:00Z'})]}},now,L.rows);
 assert.equal(x.groups.length,2);assert.equal(x.find('live','l1','').records.length,2);assert.equal(x.find('offline','a',kick).live,false);
 assert.equal(M.build({live:{connected:false,predictions:[live('A')]}},now,L.rows).groups.length,0);
});
test('explicit V20 lock joins correct fixture; archived unverified result remains pending',()=>{
 const r={id:'a',engine:'PUSULA X',choice:'2.5 UST',kickoff:kick,locked_at:'2026-12-18T13:00:00Z',probabilities:{'2.5':73}};
 const d={offline:offline([row('a')]),locks:{'PUSULA X|a':r},power:{day:{rows:[r]}},...evidence(r)};
 const x=M.build(d,now,L.rows);const records=x.find('lock','a',kick).records.filter(r=>r.choice);assert.equal(records.length,1);assert.equal(records[0].state,'Bekleyen');
 const y=M.build(d,Date.parse('2026-12-18T18:00:00Z'),L.rows);assert.equal(y.find('lock','a',kick).records.find(r=>r.choice).state,'Doğru');
});
test('Olympus fractions and Mersin percent units do not mix; invalid values omitted',()=>{
 assert.deepEqual(M.probabilities({'2.5':.67,'3.5':1.1},1),{'2.5':67});assert.deepEqual(M.probabilities({'2.5':67,'3.5':NaN,'4.5':-1}),{'2.5':67});
});
test('real ZIP data resolves actual source links and retains only intended record fields',()=>{
 const read=f=>JSON.parse(fs.readFileSync(f));
 const d={offline:read('v20_data/offline_motor_outputs_180.json'),olympus:read('v20_data/olympus_panel_archive179.json'),olympusTop:read('olympus_lab/reports/top_lists.json'),mersin:read('mersin_lab/mersin_panel.json'),mersinArchive:read('mersin_lab/mersin_tahmin_arsivi.json'),mersinPerf:read('mersin_lab/mersin_performans.json'),locks:read('v20_data/locks.json'),live:read('v20_data/live180.json')};
 const x=M.build(d,now,L.rows),r=d.offline.rows[0],o=d.olympus[0],m=d.mersin.maclar[0];
 assert.ok(x.find('offline',r.id,r.fixture.tarih));assert.ok(x.find('olympus',o.match_id,o.kickoff));assert.ok(x.find('mersin',m.id,m.tarih));assert.ok(x.groups.length>836);
 assert.ok(x.groups.flatMap(g=>g.records).every(r=>!('score' in r)));
 console.log('Actual match groups:',x.groups.length,'ambiguous source keys:',x.ambiguous.size,'multi-motor:',x.groups.filter(g=>new Set(g.records.map(r=>r.motor)).size>1).length);
});
