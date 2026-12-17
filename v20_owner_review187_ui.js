'use strict';
(async()=>{
 const el=id=>document.getElementById(id),add=(parent,tag,value,cls)=>{const n=document.createElement(tag);n.textContent=String(value);if(cls)n.className=cls;parent.append(n);return n;};
 const tile=(parent,label,n)=>{const t=add(parent,'div','','tile');t.style.display='block';add(t,'strong',n);add(t,'div',label);};
 const count=x=>{if(!Number.isSafeInteger(x)||x<0)throw Error('Geçersiz adet');return x;};
 try{
  const res=await fetch('v20_data/owner_review187_report.json',{cache:'no-store'});
  if(!res.ok)throw Error('Rapor bulunamadı');
  const r=await res.json(), a=r.real_package,t=r.transfer_rehearsal,e=r.end_to_end;
  if(r.stage!==187||r.synthetic_provider!==true||r.production!==false||r.publication_blocked!==true||r.live_verified!==false||a.live_confirmed!==false||e.live_verified!==false||!Array.isArray(a.routes))throw Error('Güvensiz rapor');
  const summaries=[['Önceki inceleme ligleri',a.old_review_leagues],['Yeni inceleme ligleri',a.new_review_leagues],['Eklenen lig rotası',a.routes.length],['Paket geçmiş maçları',a.target_history_count]];
  const tests=[['İnceleme kaydı',t.review_records],['Geçmiş maç provası',e.history_verified],['Fikstür provası',e.fixture_rechecked],['Geçici seçim',e.temporary_locked_count]];
  [...summaries,...tests].forEach(([,v])=>count(v));
  if(a.old_review_leagues+a.routes.length!==a.new_review_leagues||a.routes.some(x=>x.review_scope_after!==true||x.live_confirmed!==false)||a.routes.reduce((n,x)=>n+count(x.packaged_history_count),0)!==a.target_history_count)throw Error('Kapsam tutarsız');
  summaries.forEach(([l,v])=>tile(el('summary'),l,v));tests.forEach(([l,v])=>tile(el('test'),l,v));
  for(const owner of ['MATRIX X','ZEUS X','ATHENA X']){
   const routes=a.routes.filter(x=>x.owner===owner), group=add(el('owners'),'details','');
   add(group,'summary',owner+' · '+routes.length+' lig · '+routes.reduce((n,x)=>n+x.packaged_history_count,0)+' geçmiş maç'); 
   for(const x of routes)add(group,'p',x.league+' · '+x.packaged_history_count+' geçmiş kayıt · canlı doğrulama bekliyor');
  }
  el('status').textContent='İnceleme bağlantıları hazır • Canlı yayın kapalı';
  try{
   const res=await fetch('v20_data/owner_review187_source_probe.json',{cache:'no-store'});
   if(!res.ok)throw Error('Kaynak raporu yok');
   const probe=await res.json();
   if(probe.stage!==187||probe.mode!=='real_read_only_provider_probe'||probe.production!==false||probe.live_verified!==false||probe.publication_blocked!==true||!Array.isArray(probe.routes))throw Error('Kaynak raporu doğrulanamadı');
   el('source').textContent='';
   for(const x of probe.routes){
    const label=v=>v.status==='REVIEW_REQUIRED'?'İnceleme: '+count(v.count):'Bağlantı başarısız';
    add(el('source'),'p',x.league+' · Fikstür '+label(x.fixture)+' · Geçmiş '+label(x.history));
   }
  }catch(error){el('source').textContent='Kaynak deneme raporu mevcut değil veya doğrulanamadı.';}

 }catch(error){for(const id of ['summary','owners','test'])el(id).textContent='';el('status').textContent='Rapor doğrulanamadı: '+error.message;}
})();
