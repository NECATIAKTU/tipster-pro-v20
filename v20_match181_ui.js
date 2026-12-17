"use strict";
(async()=>{
const $=id=>document.getElementById(id), M=globalThis.Match181;
const files={current:'',offline:'v20_data/offline_motor_outputs_180.json',olympus:'v20_data/olympus_panel_archive179.json',olympusTop:'olympus_lab/reports/top_lists.json',mersin:'mersin_lab/mersin_panel.json',mersinArchive:'mersin_lab/mersin_tahmin_arsivi.json',mersinPerf:'mersin_lab/mersin_performans.json',locks:'v20_data/locks.json',results:'v20_data/verified_results170.json',bindings:'v20_data/result_fixture_bindings184.json',banko:'v20_data/banko171.json',power:'v20_data/power172.json',foryou:'v20_data/foryou173.json',live:'v20_data/live180.json'};
const d={},errors=[];
await Promise.all(Object.entries(files).map(async([k,v])=>{try{if(k==='current'){d.current=await CurrentPanel193.load();return}if(['banko','power','foryou'].includes(k)){d[k]=await Coupon183.load(k);return}const r=await fetch(v,{cache:'no-store'});if(!r.ok)throw Error();d[k]=await r.json()}catch{errors.push(k)}}));
const data=M.build(d,Date.now(),rows),params=new URLSearchParams(location.search);
const name=g=>g.home&&g.away?g.home+' – '+g.away:'Maç kimliği: '+g.refs[0].id;
const when=g=>g.kickoff?new Date(g.kickoff).toLocaleString('tr-TR',{dateStyle:'short',timeStyle:'short'}):g.live?'Canlı':'Saat bilgisi yok';
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n};
const status=$('status');
status.textContent=(errors.length?'Bazı kaynaklar okunamadı: '+errors.length+'. ':'')+ (d.current?'Güncel araştırma: '+new Date(d.current.as_of).toLocaleString('tr-TR')+' · '+CurrentPanel193.coverageLabel(d.current)+'. ':'Güncel araştırma henüz hazır değil. ')+'Araştırma ve arşiv kayıtları ayrı etiketlenir. Canlı kaynak '+(d.live?.connected===true?'bağlı bildiriliyor.':'bağlı değil.');
let page=0,liveTimer;
const size=8;
$('phase').value='current';

function listing(){
 clearTimeout(liveTimer);
 $('detail').hidden=true;
 $('searchArea').hidden=false;

 const query=$('search').value.trim().toLocaleLowerCase('tr');
 const type=$('phase').value;
 const current=g=>g.refs.some(r=>r.source==='current');

 const list=data.groups.filter(g=>
  (type==='all' ||
   type==='current' && current(g) ||
   type==='live' && g.live ||
   type==='archive' && !g.live && !current(g))
  && [name(g),g.league,g.kickoff,...g.refs.map(r=>r.id)]
  .join(' ').toLocaleLowerCase('tr').includes(query)
 ).sort((a,b)=>
  Number(b.live)-Number(a.live) ||
  Number(current(b))-Number(current(a)) ||
  (current(a) && current(b)
   ? a.kickoff.localeCompare(b.kickoff)
   : b.kickoff.localeCompare(a.kickoff))
 );

 const max=Math.max(0,Math.ceil(list.length/size)-1);
 page=Math.min(page,max);
 $('matches').replaceChildren();

 for(const g of list.slice(page*size,(page+1)*size)){
  const a=el('button','','matchcard');
  const records=type==='current'
   ? g.records.filter(r=>r.source.startsWith('V20 güncel araştırma'))
   : g.records;

  a.append(
   el('small',g.league+' · '+when(g)),
   el('strong',name(g)),
   el('span',new Set(records.map(r=>r.motor)).size+
    ' motor kaydı · '+(g.live?'Canlı':current(g)?'Güncel analiz':'Arşiv'))
  );
  a.onclick=()=>detail(g,type==='current');
  $('matches').append(a);
 }

 if(!list.length)$('matches').append(el('p','Eşleşen maç kaydı yok.'));
 $('page').textContent=(page+1)+' / '+(max+1)+' · '+list.length+' maç';
 $('prev').disabled=page===0;
 $('next').disabled=page===max;
}
function detail(g,currentOnly=false){
 clearTimeout(liveTimer);
 if(g.live){liveTimer=setTimeout(()=>{const a=g.refs.find(r=>r.source==='live');if(a)location.href=M.link(a.source,a.id,a.kickoff)},60000);}
 $('detail').hidden=false;$('searchArea').hidden=true;$('fixture').textContent=name(g);$('meta').textContent=(g.league||'Lig bilgisi yok')+' · '+when(g);const out=$('motors');out.replaceChildren();
 const recordsToShow=currentOnly?g.records.filter(r=>r.source.startsWith('V20 güncel araştırma')):g.records;
 const motors=[...new Set(recordsToShow.map(r=>r.motor))].sort((a,b)=>a.localeCompare(b));
 $('count').textContent=motors.length+' motor kaydı';
 for(const motor of motors){
  const card=el('article','','motorcard');card.append(el('h3',motor));const records=recordsToShow.filter(r=>r.motor===motor);
  for(const r of records){
   const block=el('div','','record');block.append(el('small',r.source),el('strong',r.choice||'Açık market seçimi yok'),el('span',r.state,r.state==='Doğru'?'correct':r.state==='Yanlış'?'wrong':'muted'));
   if(r.actual)block.append(el('span',(r.minute!==undefined?r.minute+' dk · Canlı skor: ':'Gerçek skor: ')+r.actual.join('–')));
   if(r.locked)block.append(el('small','Kayıt: '+r.locked));
   if(r.observed)block.append(el('small','Gözlem: '+r.observed));
   if(!r.source.startsWith('Olympus Lab')&&Object.keys(r.probabilities||{}).length){const p=el('details');p.append(el('summary','Yüzdelik Analiz'));const grid=el('div','','probgrid');for(const l of M.lines)if(Object.hasOwn(r.probabilities,l)){const n=el('div');n.append(el('span',l+' ÜST'),el('strong','%'+r.probabilities[l].toFixed(1)));grid.append(n)}p.append(grid);block.append(p)}
   card.append(block);
  }
  out.append(card);
 }
 if(!motors.length)out.append(el('p','Bu maçta gösterilecek motor kaydı yok.'));
 window.scrollTo(0,0);
}
$('all').onclick=listing;$('search').oninput=$('phase').onchange=()=>{page=0;listing()};$('prev').onclick=()=>{page--;listing()};$('next').onclick=()=>{page++;listing()};
if(params.has('source')&&params.has('id')){
 const g=data.find(params.get('source'),params.get('id'),params.get('kickoff'));
 if(g)detail(g,params.get('source')==='current');else{status.textContent='Maçın kaydı bulunamadı, süresi doldu veya kimliği çakıştı. Benzer isimle otomatik eşleştirme yapılmadı. '+status.textContent;listing();}
}else listing();
})();
