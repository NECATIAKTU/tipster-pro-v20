'use strict';
// Real receipt projection only; this is a contract/DOM execution check, not a visual browser.
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const CurrentPanel193=require('./v20_current_panel193'),Match181=require('./v20_match181');
const data=JSON.parse(fs.readFileSync(process.argv[2]||'v20_data/current_panel193.json','utf8'));
const owners=JSON.parse(fs.readFileSync('motor_ulke_dagilimi.json'));
const verified=CurrentPanel193.validate(data,owners,Date.now());
const built=Match181.build({current:verified},Date.now());
const expectedRows=verified.rows.filter(r=>Object.keys(r.predictions).length);
for(const r of expectedRows){
 const g=built.find('current',r.id,r.fixture.tarih);
 assert.ok(g,'Missing exact fixture '+r.id);
 assert.equal(g.live,false);
 assert.deepEqual(g.records.map(x=>x.motor).sort(),Object.keys(r.predictions).sort());
 assert.ok(g.records.every(x=>x.source.startsWith('V20 güncel araştırma')&&!x.choice&&!x.actual));
}
class Element{
 constructor(tag='div'){this.tagName=tag;this.children=[];this.value='';this.textContent='';this.hidden=false;}
 append(...xs){this.children.push(...xs)}
 replaceChildren(...xs){this.children=xs;this.textContent=''}
 get text(){return this.textContent+' '+this.children.map(x=>x.text).join(' ')}
}
function execute(html,script,motor){
 const ids=Object.fromEntries([...fs.readFileSync(html,'utf8').matchAll(/id="([^"]+)"/g)].map(x=>[x[1],new Element()]));
 const context={document:{getElementById:id=>ids[id],createElement:t=>new Element(t)},CurrentPanel193:{...CurrentPanel193,load:async()=>verified},URLSearchParams,Date,location:{search:'?motor='+encodeURIComponent(motor)}};
 vm.runInNewContext(fs.readFileSync(script,'utf8'),context);
 return ids;
}
(async()=>{
 const checked=[];
 for(const motor of Object.keys(owners)){
  const expected=expectedRows.filter(r=>Object.hasOwn(r.predictions,motor));
  const ids=execute('v20_motor_mobile169.html','v20_motor_mobile169.js',motor);
  await new Promise(r=>setImmediate(r));
  assert.match(ids.status.text,/Güncel çevrimdışı analiz/);
  assert.equal(ids.rows.children.length,Math.max(1,Math.min(10,expected.length)));
  if(expected.length){
   const r=expected[0],link=ids.rows.children[0].children[2];
   assert.equal(new URL(link.href,'https://local.invalid').searchParams.get('id'),r.id);
   assert.ok(ids.rows.text.includes(r.fixture.ev));
   const p=execute('v20_percent176.html','v20_percent176.js',motor);
   await new Promise(resolve=>setImmediate(resolve));
   assert.ok(p.out.text.includes('2.5 ÜST: %'+r.predictions[motor].probabilities['2.5'].toFixed(1)));
  }else assert.match(ids.rows.text,/eşleşen araştırma çıktısı yok/);
  checked.push({motor,match_count:expected.length});
 }
 console.log(JSON.stringify({production:false,publication_blocked:true,receipt_sha256:data.receipt_sha256,fixture_count:verified.rows.length,fixtures_with_model_output:expectedRows.length,match_links_verified:expectedRows.length,motor_pages:checked,dom_execution:true,visual_browser_test:false}));
})().catch(e=>{console.error(e);process.exitCode=1});
