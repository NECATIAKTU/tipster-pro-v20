"use strict";
(async()=>{
const $=id=>document.getElementById(id),A=globalThis.Archive182,M=globalThis.Match181;
const files={offline:'v20_data/offline_motor_outputs_180.json',olympus:'v20_data/olympus_panel_archive179.json',mersinArchive:'mersin_lab/mersin_tahmin_arsivi.json',mersinPerf:'mersin_lab/mersin_performans.json',locks:'v20_data/locks.json',results:'v20_data/verified_results170.json',bindings:'v20_data/result_fixture_bindings184.json',banko:'v20_data/banko171.json',power:'v20_data/power172.json',foryou:'v20_data/foryou173.json'};
const names={banko:'Günün Bankoları',power:'Power X',foryou:'FOR YOU'};
const d={},errors=[];
await Promise.all(Object.entries(files).map(async([k,v])=>{try{if(['banko','power','foryou'].includes(k)){d[k]=await Coupon183.load(k);return}const r=await fetch(v,{cache:'no-store'});if(!r.ok)throw Error();const x=await r.json();if(!x||typeof x!=='object')throw Error();if(k==='olympus'?!Array.isArray(x):Array.isArray(x))throw Error();d[k]=x}catch{errors.push(k)}}));
const idx=M.build(d),all=A.archivedRows(idx),coupons=A.coupons(d,idx);
const status=$('status');status.textContent=errors.length?'Eksik kaynaklar: '+errors.join(', ')+'. Gösterilen kayıtlar kısmi.':'Arşiv okundu · kaynaklar ayrı tutuluyor.';
const el=(tag,t,cls)=>{const n=document.createElement(tag);if(t!==undefined)n.textContent=t;if(cls)n.className=cls;return n};
const opts=(id,values)=>{for(const [v,t] of values){const o=el('option',t);o.value=v;$(id).append(o)}};
opts('source',Object.entries(A.cats));opts('state',Object.entries(A.states));opts('market',M.lines.map(l=>[l+' ÜST',l+' ÜST']));
const engines=[...new Set(['PUSULA X','ATLAS X','TEMPO X','MATRIX X','ASLAN','ZEUS X','ATHENA X','APOLLO X','ODIN X','HADES X','CHAOS X','MERSIN','RADAR X',...all.map(r=>r.motor)])].sort();opts('motor',engines.map(n=>[n,n]));
const params=new URLSearchParams(location.search);if(engines.includes(params.get('motor')))$('motor').value=params.get('motor');
if(Object.hasOwn(A.cats,params.get('source')||''))$('source').value=params.get('source');
let mode=params.get('tab')==='coupons'?'coupons':'matches',page=0,quick='all';const size=typeof matchMedia==='function'&&matchMedia('(max-width: 600px)').matches?4:8;
const f=()=>({from:$('from').value,to:$('to').value,source:$('source').value,motor:$('motor').value,market:$('market').value,state:$('state').value,query:$('query').value,type:$('couponType').value});
const statusClass=s=>s==='correct'||s==='labCorrect'?'correct':s==='wrong'||s==='labWrong'?'wrong':'muted';
function filterButton(parent,k,n){
 const b=el('button');b.type='button';b.setAttribute('aria-pressed',String($('state').value===k));b.append(el('strong',String(n),statusClass(k)),el('span',A.states[k]||'Tümü'));b.onclick=()=>{$('state').value=$('state').value===k?'':k;page=0;draw()};parent.append(b);
}
function makeRecord(r){
 const a=el('article',undefined,'record');a.append(el('small',r.league||'Lig bilgisi yok'),el('h3',r.name),el('small',r.kickoff.replace('T',' ').slice(0,16)+' UTC'),el('strong',r.motor+' · '+(r.choice||'Market seçimi yok')),el('span',A.states[r.state],statusClass(r.state)),el('small',r.sourceLabel));
 if(r.actual)a.append(el('p','Kaynakta gerçek skor: '+r.actual.join('–')));
 if(r.link){const link=el('a','Maç ve tüm motor kayıtları ›');link.href=r.link;a.append(link)}
 else a.append(el('small','Maç kimliği doğrulanamadı; bağlantı yok.'));
 return a;
}
function makeCoupon(c){
 const a=el('article',undefined,'coupon');a.append(el('small',c.key+' UTC'),el('h3',names[c.type]),el('strong',c.originalCount+' kayıtlı seçim'));
 if(c.missingEngines?.length)a.append(el('p','Eksik motor: '+c.missingEngines.length+' / '+c.expectedEngines+' · '+c.missingEngines.join(', '),'warn'));
 if(!c.stats)a.append(el('p','Arşiv grubunda tutarsız kayıt var. Toplam başarı hesaplanmadı.','warn'));
 else a.append(el('p','Doğru '+c.stats.correct+' · Yanlış '+c.stats.wrong+' · Bekleyen '+c.stats.pending+' · Doğrulanmamış '+c.stats.unconfirmed));
 const details=el('details'),sum=el('summary','Kuponu aç ('+c.rows.length+' seçim)');details.append(sum);const list=el('ul');
 for(const r of c.rows){const li=el('li');li.append(el('strong',r.name),el('p',r.motor+' · '+r.choice),el('span',A.states[r.state],statusClass(r.state)));if(r.actual)li.append(el('p','Gerçek skor: '+r.actual.join('–')));if(r.link){const link=el('a','Maç ayrıntısı ›');link.href=r.link;li.append(link)}list.append(li)}
 if(c.invalid)details.append(el('p',c.invalid+' geçersiz/tekrarlı kayıt ayrıldı.','warn'));details.append(list);a.append(details);return a;
}
function draw(){
 const filters=f(),isMatch=mode==='matches';
 $('matchesTab').setAttribute('aria-pressed',String(isMatch));$('couponsTab').setAttribute('aria-pressed',String(!isMatch));$('matchView').hidden=!isMatch;$('matchFilters').hidden=!isMatch;$('couponView').hidden=isMatch;$('couponFilters').hidden=isMatch;$('dateHelp').textContent=isMatch?'Maç başlangıç tarihi (UTC)':'Kupon arşiv tarihi / dönem başlangıcı (UTC)';
 $('dateError').hidden=!(filters.from&&filters.to&&filters.from>filters.to);
 for(const b of $('quick').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.range===quick));
 $('filterSummary').textContent=[filters.from||filters.to?(filters.from||'…')+' – '+(filters.to||'…')+' UTC':'Tüm tarihler',isMatch?(A.cats[filters.source]||'Tüm kaynaklar'):(names[filters.type]||'Tüm sistemler'),isMatch?filters.motor:'',isMatch?filters.market:'',isMatch?A.states[filters.state]:''].filter(Boolean).join(' · ');
 const selected=isMatch?A.filter(all,filters):A.filterCoupons(coupons,filters),max=Math.max(0,Math.ceil(selected.length/size)-1);page=Math.min(page,max);
 if(isMatch){
  // Keep counters for all outcomes under current date/source/market/motor; outcome is a drill-down, not a changed denominator.
  const totals=A.counts(A.filter(all,{...filters,state:''})),s=$('stats'),lab=$('labCounts');s.replaceChildren();lab.replaceChildren();
  for(const k of ['correct','wrong','pending','unconfirmed'])filterButton(s,k,totals[k]);
  for(const k of ['labCorrect','labWrong','labOther','model'])filterButton(lab,k,totals[k]);
  const finished=totals.correct+totals.wrong;
  $('rate').textContent=errors.includes('locks')||errors.includes('results')||errors.includes('bindings')?'V20 kilit/sonuç kaynağı eksik; başarı hesaplanmadı.':finished?'V20 başarı (sonuçlanan kilitli seçimler): %'+(totals.correct*100/finished).toFixed(1)+' · '+finished+' sonuç':'V20: doğrulanmış tamamlanan seçim yok; başarı yüzdesi hesaplanmadı.';
  const list=$('records');list.replaceChildren();const count=A.counts(selected);list.append(el('h2',count.total+' kayıt · '+count.matchedFixtures+' maç'));
  for(const r of selected.slice(page*size,(page+1)*size))list.append(makeRecord(r));
  if(!selected.length)list.append(el('p','Bu filtrelerde arşiv kaydı yok.'));
 }else{
  const list=$('coupons');list.replaceChildren();list.append(el('h2',selected.length+' kayıtlı kupon'));
  for(const c of selected.slice(page*size,(page+1)*size))list.append(makeCoupon(c));
  if(!selected.length)list.append(el('p','Bu tarihlerde kayıtlı günlük kupon yok. Henüz arşive yazılmamış kupon gösterilmez.'));
 }
 $('page').textContent=(page+1)+' / '+(max+1);$('prev').disabled=page===0;$('next').disabled=page===max;
}
$('matchesTab').onclick=()=>{mode='matches';page=0;draw()};$('couponsTab').onclick=()=>{mode='coupons';page=0;draw()};
for(const b of $('quick').querySelectorAll('button'))b.onclick=()=>{quick=b.dataset.range;const r=A.preset(quick);$('from').value=r.from;$('to').value=r.to;page=0;draw()};
for(const id of ['from','to','source','motor','market','state','couponType'])$(id).onchange=()=>{if(id==='from'||id==='to')quick='custom';page=0;draw()};
$('query').oninput=()=>{page=0;draw()};
$('reset').onclick=()=>{for(const id of ['from','to','source','motor','market','state','query','couponType'])$(id).value='';quick='all';page=0;draw()};
$('prev').onclick=()=>{page--;draw()};$('next').onclick=()=>{page++;draw()};draw();
})();
