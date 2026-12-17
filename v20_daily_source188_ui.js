'use strict';
(async()=>{
 const el=id=>document.getElementById(id),add=(parent,tag,value,cls)=>{const n=document.createElement(tag);n.textContent=String(value);if(cls)n.className=cls;parent.append(n);return n;};
 const tile=(parent,label,n)=>{const t=add(parent,'div','','tile');t.style.display='block';add(t,'strong',n);add(t,'div',label);};
 const count=n=>{if(!Number.isSafeInteger(n)||n<0)throw Error('Geçersiz adet');return n;};
 const sum=(xs,key)=>xs.reduce((n,x)=>n+count(x[key]),0);
 const safe=x=>x&&x.production===false&&x.publication_blocked===true&&Array.isArray(x.routes);
 try{
  const res=await fetch('v20_data/daily_source188_report.json',{cache:'no-store'});
  if(!res.ok)throw Error('Rapor bulunamadı');
  const r=await res.json(),p=r.post_repair_recheck,h=r.calendar_status_recheck;
  if(r.stage!==188||r.live_verified!==false||!safe(r)||!safe(p)||!safe(h))throw Error('Güvensiz veya eksik rapor');
  const ids=r.routes.map(x=>x.league),pm=new Map(p.routes.map(x=>[x.league,x])),hm=new Map(h.routes.map(x=>[x.league,x]));
  if(new Set(ids).size!==ids.length||ids.length!==r.scope.length||ids.some(x=>!r.scope.includes(x)||!pm.has(x)||!hm.has(x)))throw Error('Lig kapsamı tutarsız');
  const historyDays=h.routes.flatMap(x=>x.days.filter(d=>d.role==='archive_sample'));
  const fixedDays=h.routes.flatMap(x=>x.days.filter(d=>d.role!=='archive_sample'));
  const metrics=[
   ['İncelenen lig',ids.length],
   ['İlk başarılı gün',sum(r.routes,'successful_days')+' / '+sum(r.routes,'sampled_days')],
   ['İlk fikstür adedi',sum(r.routes,'scheduled_count')],
   ['Özet kimlik doğrulama',sum(p.routes,'confirmed')+' / '+sum(p.routes,'attempts')],
   ['Geçmiş sonuç adedi',sum(historyDays,'final')],
   ['Özet sonuç doğrulama',sum(h.routes,'history_confirmed')+' / '+sum(h.routes,'history_attempts')],
   ['Tarih onarımı sonrası gün',fixedDays.filter(d=>d.status!=='FAILED').length+' / '+fixedDays.length],
   ['Arşivle birebir sonuç',historyDays.filter(d=>d.archived_exact!==undefined).reduce((n,x)=>n+count(x.archived_exact),0)]
  ];
  metrics.forEach(([l,v])=>tile(el('summary'),l,v));
  for(const owner of ['MATRIX X','ZEUS X','ATHENA X']){
   const group=add(el('owners'),'details',''), ls=r.routes.filter(x=>x.owner===owner);
   add(group,'summary',owner+' · '+ls.length+' lig');
   for(const x of ls){
    const q=pm.get(x.league),z=hm.get(x.league),hs=z.days.filter(d=>d.role==='archive_sample');
    add(group,'p',x.league+' · İlk gün '+x.successful_days+'/'+x.sampled_days+' · Fikstür '+x.scheduled_count+' · Kimlik '+q.confirmed+'/'+q.attempts+' · Geçmiş sonuç '+sum(hs,'final')+' · Özet '+z.history_confirmed+'/'+z.history_attempts);
   }
  }
  el('status').textContent='Gerçek kaynak örnekleri denetlendi • Yayın kapalı';
 }catch(error){for(const id of ['summary','owners'])el(id).textContent='';el('status').textContent='Rapor doğrulanamadı: '+error.message;}
})();
