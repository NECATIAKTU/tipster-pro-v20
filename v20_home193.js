'use strict';
(async()=>{
 const status=document.getElementById('currentStatus');
 try{
  const d=await CurrentPanel193.load();
  const active=d.rows.filter(r=>Object.keys(r.predictions).length).length;
  status.textContent='Son çevrimdışı analiz: '+new Date(d.as_of).toLocaleString('tr-TR')+' · '+active+' yaklaşan maç · '+CurrentPanel193.coverageLabel(d)+' · Canlı yayın kapalı';
 }catch(e){status.textContent=e.message+' · Canlı yayın kapalı'}
})();
