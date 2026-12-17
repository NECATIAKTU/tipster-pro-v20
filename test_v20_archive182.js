'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),M=require('./v20_match181'),A=require('./v20_archive182');
const {evidence}=require('./test_v20_result184');
const k='2026-12-14T20:00:00Z',now=Date.parse('2026-12-16T12:00:00Z');
const f={lig:'eng.1',ev:'Arsenal',dep:'Chelsea',tarih:k};
const r={id:'a',engine:'PUSULA X',choice:'2.5 UST',kickoff:k,locked_at:'2026-12-14T12:00:00Z',probabilities:{'2.5':70}};
const q={...r,engine:'ATLAS X',choice:'3.5 UST',probabilities:{'3.5':70}};
function data(){return {offline:{production:false,publication_blocked:true,rows:[{id:'a',fixture:f,predictions:{'PUSULA X':{publish:false,probabilities:{'2.5':70}}}}]},locks:{'PUSULA X|a':r,'ATLAS X|a':q},...evidence(r,'Arsenal','Chelsea','eng.1',[2,1],'2026-12-14T23:00:00Z'),mersinArchive:{maclar:[{id:'b',lig:f.lig,ev_sahibi:f.ev,deplasman:f.dep,tarih:k,motorlar:{MERSIN:{'2.5':68}}}]},mersinPerf:{modeller:{MERSIN:{kayitlar:[{id:'b',lig:f.lig,ev_sahibi:f.ev,deplasman:f.dep,tarih:k,secim:'2.5',sonuc:'DOGRU',skor:'2-1',yuzde:68}]}}},olympus:[{match_id:'a',engine:'ZEUS X',league:f.lig,home:f.ev,away:f.dep,kickoff:k,probabilities:{'2.5':.7},status:'TAMAMLANDI',actual_score:[2,1]}],power:{'2026-12-14':{rows:[r]}},banko:{'2026-12-14':{rows:[r,q]}},foryou:{'2026-12-14':{rows:[r,q]}}}}
const index=d=>M.build(d,now);
test('research outputs not counted as saved history; laboratory statuses isolated',()=>{
 const d=data(),rows=A.archivedRows(index(d)),c=A.counts(rows);
 assert.equal(c.total,5);assert.equal(c.correct,1);assert.equal(c.wrong,1);assert.equal(c.labCorrect,1);assert.equal(c.model,2);assert.equal(c.matchedFixtures,1);
 assert.ok(rows.every(r=>r.link.startsWith('v20_match181.html?')));
});
test('combined filters and market choice do not create model predictions',()=>{
 const d=data(),rows=A.archivedRows(index(d));
 assert.equal(A.filter(rows,{from:'2026-12-14',to:'2026-12-14',motor:'PUSULA X',market:'2.5 ÜST',state:'correct',query:'arsenal'}).length,1);
 assert.equal(A.filter(rows,{market:'2.5 ÜST',source:'olympus'}).length,0);
 assert.equal(A.filter(rows,{from:'2026-12-15'}).length,0);
 assert.equal(A.filter(rows,{from:'2026-12-15',to:'2026-12-14'}).length,0);
});
test('UTC presets cover inclusive calendar ranges and reject invalid dates',()=>{
 assert.deepEqual(A.preset('7',now),{from:'2026-12-10',to:'2026-12-16'});
 assert.deepEqual(A.preset('yesterday',now),{from:'2026-12-15',to:'2026-12-15'});
 assert.equal(A.day('2026-02-30'),'');assert.equal(A.day('2024-02-29'),'2024-02-29');
});
test('coupon history is whole group; filters never reconstruct or split coupons',()=>{
 const d=data(),c=A.coupons(d,index(d),now);
 assert.equal(c.length,3);const b=c.find(x=>x.type==='banko');
 assert.equal(b.rows.length,2);assert.equal(b.stats.correct,1);assert.equal(b.stats.wrong,1);
 assert.deepEqual(A.filterCoupons(c,{from:'2026-12-14',to:'2026-12-14',type:'banko'}),[b]);
 assert.equal(A.filterCoupons(c,{from:'2026-12-15'}).length,0);
});
test('unconfirmed archived pick is not credited with the ledger result',()=>{
 const d=data();d.power['2026-12-14'].rows=[{...r,probabilities:{'2.5':91}}];
 const c=A.coupons(d,index(d),now).find(x=>x.type==='power');assert.equal(c.stats.correct,0);assert.equal(c.stats.unconfirmed,1);
});
test('duplicate and out-of-period coupons cannot report aggregate success',()=>{
 const d=data();d.power['2026-12-14'].rows=[r,r];d.foryou={'2026-12-10':{rows:[r]}};
 const c=A.coupons(d,index(d),now);
 assert.equal(c.find(x=>x.type==='power').stats,null);assert.equal(c.find(x=>x.type==='power').invalid,1);
 assert.equal(c.find(x=>x.type==='foryou').stats,null);
});
test('no fabricated records on empty or missing data',()=>{
 assert.deepEqual(A.archivedRows(index({})),[]);assert.deepEqual(A.coupons({},index({}),now),[]);
});
test('actual stage 181 data preserves lab records and empty verified/coupon ledgers',()=>{
 const read=p=>JSON.parse(fs.readFileSync(p));
 const d={offline:read('v20_data/offline_motor_outputs_180.json'),olympus:read('v20_data/olympus_panel_archive179.json'),mersinArchive:read('mersin_lab/mersin_tahmin_arsivi.json'),mersinPerf:read('mersin_lab/mersin_performans.json'),locks:read('v20_data/locks.json'),results:read('v20_data/verified_results170.json'),banko:read('v20_data/banko171.json'),power:read('v20_data/power172.json'),foryou:read('v20_data/foryou173.json')};
 const before=JSON.stringify(d),i=index(d),rows=A.archivedRows(i),c=A.counts(rows);
 assert.equal(c.correct+c.wrong+c.pending,0);assert.equal(A.coupons(d,i,now).length,0);
 assert.ok(c.total>6400);assert.ok(c.labCorrect>0&&c.labWrong>0);assert.equal(JSON.stringify(d),before);
 assert.ok(rows.filter(r=>r.link).length>6400);
 console.log('REAL archive:',JSON.stringify(c),'coupon groups:',A.coupons(d,i,now).length);
});
