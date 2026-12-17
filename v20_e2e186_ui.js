'use strict';
(async()=>{
 const el=id=>document.getElementById(id),add=(target,tag,value,cls)=>{const n=document.createElement(tag);n.textContent=String(value);if(cls)n.className=cls;target.append(n);return n};
 const tile=(target,label,value)=>{const n=add(target,'div','','tile');n.style.display='block';add(n,'strong',value);add(n,'div',label)};
 const count=n=>{if(!Number.isSafeInteger(n)||n<0)throw Error('Geçersiz test sayısı');return n};
 try{
  const response=await fetch('v20_data/e2e186_report.json',{cache:'no-store'});
  if(!response.ok)throw Error('Rapor bulunamadı');
  const r=await response.json();
  if(r.stage!==186||r.synthetic_provider!==true||r.production!==false||r.publication_blocked!==true||r.live_verified!==false||r.real_package?.live_verified!==false)throw Error('Rapor güvenlik işaretleri geçersiz');
  const p=r.panel,a=r.real_package;
  const test=[['Geçmiş maç',r.history_verified],['Fikstür',r.fixture_rechecked],['Geçici seçim',r.temporary_locked_count],['Kupon grubu',p.whole_coupon_groups],['Doğru • prova',p.correct],['Yanlış • prova',p.wrong],['Bekleyen • prova',p.pending],['Maç detayı',p.match_details]];
  const real=[['Araştırma fikstürü',a.fixture_count],['Canlı doğrulanan fikstür',a.confirmed_fixture_count],['Mevcut kilit',a.existing_locks],['Mevcut sonuç kaydı',a.existing_result_records]];
  [...test,...real].forEach(([,n])=>count(n));
  if(p.correct+p.wrong+p.pending!==r.temporary_locked_count||r.calculation_recomputed!==true||r.identity_conflict_rejected!==true||r.coupon_retry_unchanged!==true||r.result_retry_unchanged!==true)throw Error('Test tutarsız');
  test.forEach(([label,n])=>tile(el('test'),label,n));
  real.forEach(([label,n])=>tile(el('real'),label,n));
  el('gap').textContent='Geçmiş inceleme izin listesinde kapsanmayan motorlar: '+r.review_allowlist_missing_owners.join(', ');
  for(const [motor,s] of Object.entries(p.motor_performance))add(el('motor'),'p',motor+' · Doğru '+count(s.correct)+' · Yanlış '+count(s.wrong)+' · Bekleyen '+count(s.pending));
  el('status').textContent='Kontrollü prova tamamlandı • Canlı yayın kapalı';
 }catch(error){for(const id of ['test','real','motor','gap'])el(id).textContent='';el('status').textContent='Test raporu doğrulanamadı: '+error.message}
})();
