'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const {evidence}=require('./test_v20_result184');
const A=require('./v20_archive182'),M=require('./v20_match181');
class Element {
 constructor(tag='div'){this.tagName=tag;this.children=[];this.value='';this.attributes={};this.hidden=false;this.dataset={};this.textContent='';}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=nodes;}
 setAttribute(k,v){this.attributes[k]=v;}
 querySelectorAll(tag){return this.children.filter(x=>x.tagName===tag);}
 get text(){return this.textContent+this.children.map(x=>x.text).join(' ');}
}
test('archive UI initializes, drills down counts, switches to whole coupons and resets date filters',async()=>{
 const html=fs.readFileSync('v20_archive182.html','utf8'),ids=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(x=>[x[1],new Element()]));
 for(const range of ['all','today','yesterday','7','30']){const b=new Element('button');b.dataset.range=range;ids.quick.append(b);}
 const kickoff='2026-12-14T20:00:00Z',r={id:'a',engine:'PUSULA X',choice:'2.5 UST',kickoff,locked_at:'2026-12-14T10:00:00Z',probabilities:{'2.5':70}};
 const ev=evidence(r,'Arsenal','Chelsea','eng.1',[2,1],'2026-12-15T00:00:00Z');
 const d={'v20_data/offline_motor_outputs_180.json':{production:false,publication_blocked:true,rows:[{id:'a',fixture:{lig:'eng.1',ev:'Arsenal',dep:'Chelsea',tarih:kickoff},predictions:{'PUSULA X':{publish:false,probabilities:{'2.5':70}}}}]},'v20_data/olympus_panel_archive179.json':[],'mersin_lab/mersin_tahmin_arsivi.json':{maclar:[]},'mersin_lab/mersin_performans.json':{modeller:{}},'v20_data/locks.json':{'PUSULA X|a':r},'v20_data/verified_results170.json':ev.results,'v20_data/result_fixture_bindings184.json':ev.bindings,'v20_data/banko171.json':{},'v20_data/power172.json':{'2026-12-14':{rows:[r]}},'v20_data/foryou173.json':{}};
 const context={Archive182:A,Match181:M,Coupon183:{load:async k=>d[{banko:"v20_data/banko171.json",power:"v20_data/power172.json",foryou:"v20_data/foryou173.json"}[k]]},document:{getElementById:id=>ids[id],createElement:t=>new Element(t)},fetch:async url=>({ok:true,json:async()=>d[url]}),location:{search:''},URLSearchParams,Date,matchMedia:()=>({matches:true})};
 await vm.runInNewContext(fs.readFileSync('v20_archive182_ui.js','utf8'),context);
 assert.match(ids.records.text,/Arsenal – Chelsea/);assert.match(ids.rate.textContent,/%100/);
 ids.stats.children[1].onclick();assert.equal(ids.state.value,'wrong');assert.match(ids.records.text,/arşiv kaydı yok/);
 ids.stats.children[1].onclick();assert.match(ids.records.text,/Arsenal/);
 ids.couponsTab.onclick();assert.equal(ids.couponView.hidden,false);assert.match(ids.coupons.text,/Power X/);assert.match(ids.coupons.text,/Arsenal/);
 ids.from.value='2026-12-15';ids.from.onchange();assert.match(ids.coupons.text,/kupon yok/);
 ids.reset.onclick();assert.match(ids.coupons.text,/Power X/);
 ids.matchesTab.onclick();ids.query.value='no such team';ids.query.oninput();assert.match(ids.records.text,/arşiv kaydı yok/);
});
