'use strict';
(async()=>{
 const $=id=>document.getElementById(id);
 const status=$('prematchStatus'),out=$('prematchRows'),prev=$('prematchPrev'),next=$('prematchNext');let matches=[],page=0;
 const size=5;
 function render(){
  const visible=matches.filter(r=>Date.parse(r.fixture.tarih)>Date.now());
  const max=Math.max(0,Math.ceil(visible.length/size)-1);page=Math.min(page,max);out.replaceChildren();
  for(const r of visible.slice(page*size,(page+1)*size)){
   const a=document.createElement('article'),title=document.createElement('strong'),p=document.createElement('p'),link=document.createElement('a');
   title.textContent=r.fixture.ev+' – '+r.fixture.dep;
   p.textContent=r.fixture.lig+' · '+new Date(r.fixture.tarih).toLocaleString('tr-TR')+' · '+Object.keys(r.predictions).length+' motor';
   link.className='tile';link.textContent='Motor analizlerini gör';link.href='v20_match181.html?'+new URLSearchParams({source:'current',id:r.id,kickoff:r.fixture.tarih});
   a.append(title,p,link);out.append(a);
  }
  if(!visible.length)out.textContent='Gösterilecek güncel maç analizi yok.';
  prev.disabled=page===0;next.disabled=page===max;
 }
 prev.onclick=()=>{page--;render()};next.onclick=()=>{page++;render()};
 render();
 try{
  const d=await CurrentPanel193.load();matches=d.rows.filter(r=>Object.keys(r.predictions).length).sort((a,b)=>Date.parse(a.fixture.tarih)-Date.parse(b.fixture.tarih));
  status.textContent='Çevrimdışı model analizi · '+CurrentPanel193.coverageLabel(d)+' · Resmî tahmin değil.';render();
 }catch(e){status.textContent=e.message+' · Canlı tahmin değildir.';}
})();
