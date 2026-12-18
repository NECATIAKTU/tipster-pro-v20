'use strict';
(async()=>{
 const status=document.getElementById('currentStatus');
 try{
  const d=await CurrentPanel193.load();
  const active=d.rows.filter(r=>Object.keys(r.predictions).length).length;
  status.textContent='Son çevrimdışı analiz: '+new Date(d.as_of).toLocaleString('tr-TR')+' · '+active+' yaklaşan maç · '+CurrentPanel193.coverageLabel(d)+' · Canlı yayın kapalı';
 }catch(e){status.textContent=e.message+' · Canlı yayın kapalı'}
})();
(function(){
  const links = document.querySelectorAll('a[href]');

  for(const a of links){
    const url = new URL(a.href);

    if(url.pathname.endsWith('/v20_motor_mobile169.html')){
      const motor = url.searchParams.get('motor');

      if(motor){
        a.href = 'v20_merkez205.html?' +
          new URLSearchParams({group:'V20',motor});
      }
    }

    if(url.pathname.endsWith('/v20_lab177.html')){
      const lab = url.searchParams.get('lab');

      a.href = 'v20_merkez205.html?group=' +
        (lab === 'olympus' ? 'OLYMPUS' : 'MERSIN');
    }

    if(url.pathname.endsWith('/v20_live180.html')){
      a.href = 'v20_merkez205.html?group=ALL';
    }
  }

  const banko = document.querySelector(
    'a[href="v20_banko171.html"]'
  );

  if(banko){
    const star = document.createElement('a');

    star.className = 'tile wide power';
    star.href = 'v20_merkez205.html?group=STAR';
    star.textContent = '⭐ YILDIZ TAHMİNLER';

    banko.after(star);
  }
})();
