'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const M=require('./v20_match181'),C=require('./v20_current_panel193');
const compact=process.env.V20_COMPACT_UI==='1';
const emptyMessage=compact?/Maç bulunamadı/:/eşleşen araştırma çıktısı yok/;
class Element {
 constructor(tag='div'){this.tagName=tag;this.children=[];this.value='';this.hidden=false;this.disabled=false;this.textContent='';this.attributes={};}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=nodes;this.textContent='';}
 setAttribute(k,v){this.attributes[k]=v;}
 get text(){return this.textContent+' '+this.children.map(x=>x.text).join(' ');}
}
const kickoff='2026-12-17T20:00:00Z';
const now=Date.parse('2026-12-17T12:00:00Z');
class Clock extends Date{constructor(...args){super(...(args.length?args:[now]))}static now(){return now}}
const scope=['eng.1','eng.2','ger.1','ger.2','ger.3','tur.1','tur.2','gre.1','pol.1','rsa.1','ita.1','ita.2','bel.1','swe.1','ind.1','fra.1','fra.2','ned.1','ned.2','sco.1','sco.2','sco.3','aus.1','aus.w.1','bra.1','arg.1','arg.2','arg.3','crc.1','bol.1','uru.1','esp.1','jpn.1','mex.1','col.1','usa.1','slv.1'];
const ownerMap=JSON.parse(fs.readFileSync('motor_ulke_dagilimi.json'));
function feed(){
 const p={publish:false,probabilities:{'1.5':90,'2.5':70,'3.5':50,'4.5':30,'5.5':15,'6.5':5}};
 return C.validate({schema:193,mode:'current_offline_research',production:false,live_verified:false,publication_blocked:true,scope_version:192,daily_route_count:30,as_of:'2026-12-17T10:00:00Z',valid_until:'2026-12-18T10:00:00Z',receipt_sha256:'a'.repeat(64),calculation_sha256:'b'.repeat(64),fixture_coverage:{requested:scope,verified:scope.filter(l=>!['ger.3','pol.1'].includes(l)),held:{'ger.3':'HTTP_400','pol.1':'HTTP_400'}},fixture_count:1,counts:{'PUSULA X':1,'MERSIN':1},rows:[{id:'194001',owner:'PUSULA X',fixture:{lig:'eng.1',ev:'Test Home',dep:'Test Away',tarih:kickoff},source_identity:{event_id:'194001',home_team_id:'1',away_team_id:'2'},predictions:{'PUSULA X':p,'MERSIN':p}}]},ownerMap,now)
}
function harness(html,js,search='',load=async()=>feed(),more={}){
  const ids=Object.fromEntries(
    [...fs.readFileSync(html,'utf8').matchAll(/id="([^"]+)"/g)]
    .map(x=>[x[1],new Element()])
  );

  const links=[...fs.readFileSync(html,'utf8')
    .matchAll(/<a\b[^>]*\bhref="([^"]+)"/g)].map(x=>{
      const a=new Element('a');
      a.href=new URL(x[1],'https://local.invalid/').href;
      a.after=node=>links.push(node);
      return a;
    });

  const context={
    document:{
      getElementById:id=>ids[id],
      createElement:t=>new Element(t),
      querySelectorAll:()=>links.slice(),
      querySelector:selector=>
        selector==='a[href="v20_banko171.html"]'
        ? links.find(a=>a.href.endsWith('/v20_banko171.html'))||null
        : null
    },
    CurrentPanel193:{load,coverageLabel:C.coverageLabel},
    URL,URLSearchParams,
    location:{search},
    Date:Clock,
    window:{scrollTo:()=>{}},
    clearTimeout,setTimeout,...more
  };

  const result=vm.runInNewContext(fs.readFileSync(js,'utf8'),context);
  return {ids,result,links};
}
async function tick(){await new Promise(r=>setImmediate(r))}
test('mobile error path clears results and displays source failure, no ReferenceError',async()=>{
 const {ids}=harness('v20_motor_mobile169.html','v20_motor_mobile169.js','?motor=PUSULA%20X',async()=>{throw Error('Güncel veri hazır değil')});
 await tick();assert.match(ids.status.text,compact?/Veriler yüklenemedi/:/Güncel veri hazır değil/);assert.match(ids.rows.text,emptyMessage);assert.equal(ids.rows.children.length,1);assert.equal(ids.next.disabled,true);assert.equal(ids.prev.disabled,true)
});
test('motor page searches, changes motor and constructs exact match links',async()=>{
 const {ids}=harness('v20_motor_mobile169.html','v20_motor_mobile169.js','?motor=PUSULA%20X');
 await tick();assert.match(ids.rows.text,/Test Home – Test Away/);assert.match(ids.status.text,compact?/Maçlar · /:/35\/37/);
 assert.match(C.coverageLabel(feed()),/35\/37/);
 const link=ids.rows.children[0].children[2].href;
 const params=new URL(link,'https://local.invalid').searchParams;assert.equal(params.get('id'),'194001');assert.equal(params.get('source'),'current');assert.equal(params.get('kickoff'),kickoff);
 ids.search.value='no match';ids.search.oninput();assert.match(ids.rows.text,emptyMessage);assert.equal(ids.next.disabled,true);
 ids.search.value='';ids.motor.value='OLYMPUS LAB';ids.motor.onchange();assert.equal(ids.percentLink.hidden,true);
 ids.motor.value='MERSIN';ids.motor.onchange();assert.match(ids.rows.text,/Test Home – Test Away/);assert.equal(ids.percentLink.hidden,false)
});
test('percent page reads same current match and suppresses Olympus percentages',async()=>{
 const {ids}=harness('v20_percent176.html','v20_percent176.js','?motor=PUSULA%20X');
 await tick();assert.match(ids.out.text,/2.5 ÜST: %70.0/);assert.match(ids.out.text,/3.5 ÜST: %50.0/);
 const o=harness('v20_percent176.html','v20_percent176.js','?motor=OLYMPUS%20LAB');assert.match(o.ids.out.text,/yüzde gösterilmez/);
});
test('home and prematch display fresh research, not live picks',async()=>{
 const h=harness('index.html','v20_home193.js');
await tick();

assert.match(h.ids.currentStatus.text,/1 yaklaşan maç/);
assert.match(h.ids.currentStatus.text,compact?/Güncelleme:/:/Canlı yayın kapalı/);
assert.equal(feed().production,false);assert.equal(feed().publication_blocked,true);assert.equal(feed().live_verified,false);
assert.ok(feed().rows.every(r=>Object.values(r.predictions).every(p=>p.publish===false)));

const links=h.links.map(a=>new URL(a.href,'https://local.invalid/'));

for(const [group,n] of [
  ['V20',10],
  ['OLYMPUS',1],
  ['MERSIN',1],
  ['ALL',1],
  ['STAR',1]
]){
  assert.equal(
    links.filter(a=>
      a.pathname.endsWith('/v20_merkez205.html') &&
      a.searchParams.get('group')===group
    ).length,n
  );
}
 const l=harness('v20_live180.html','v20_prematch193.js');await l.result;assert.match(l.ids.prematchRows.text,/Test Home – Test Away/);assert.match(l.ids.prematchStatus.text,compact?/Maç öncesi/:/Resmî tahmin değil/);
 const prematchLink=l.ids.prematchRows.children[0].children[2].href;
 const pm=new URL(prematchLink,'https://local.invalid').searchParams;assert.equal(pm.get('source'),'current');assert.equal(pm.get('id'),'194001');
});
test('one match groups both actual current model outputs, without archive research',async()=>{
 const search='?source=current&id=194001&kickoff='+encodeURIComponent(kickoff);
 const {ids,result}=harness('v20_match181.html','v20_match181_ui.js',search,async()=>feed(),{
  Match181:M,rows:()=>[],Coupon183:{load:async()=>({})},
  fetch:async path=>({ok:true,json:async()=>path.endsWith('offline_motor_outputs_180.json')?{production:false,publication_blocked:true,rows:[{id:'old',fixture:{lig:'eng.1',ev:'Test Home',dep:'Test Away',tarih:kickoff},predictions:{'ATLAS X':{publish:false,probabilities:{'2.5':80}}}}]}:{}})
 });
 await result;assert.match(ids.fixture.text,/Test Home – Test Away/);assert.match(ids.count.text,/2 motor kaydı/);
 assert.match(ids.motors.text,/PUSULA X/);assert.match(ids.motors.text,/MERSIN/);assert.doesNotMatch(ids.motors.text,/ATLAS X/);
});
