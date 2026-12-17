"use strict";
(function(root){
const paths={banko:'v20_data/banko171.json',power:'v20_data/power172.json',foryou:'v20_data/foryou173.json'};
const obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
const utc=x=>typeof x==='string'&&/T.*(?:Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x))?new Date(x).toISOString():'';
const same=(a,b)=>{if(a===b)return true;if(Array.isArray(a)&&Array.isArray(b))return a.length===b.length&&a.every((v,i)=>same(v,b[i]));if(obj(a)&&obj(b)){const k=Object.keys(a);return k.length===Object.keys(b).length&&k.every(x=>Object.hasOwn(b,x)&&same(a[x],b[x]))}return false};
function merge(kind,legacy,state){
 if(!Object.hasOwn(paths,kind)||!obj(legacy))throw Error('Geçersiz eski arşiv');
 if(state===null)return legacy; // backward compatibility only when canonical file is absent (404).
 if(!obj(state)||state.schema_version!==1||state.production!==false||state.publication_blocked!==true||!obj(state.archives)||Object.keys(state.archives).sort().join(',')!=='banko,foryou,power'||!obj(state.archives[kind]))throw Error('Geçersiz kalıcı arşiv');
 const out={...legacy};
 for(const [key,g] of Object.entries(state.archives[kind])){
  if(!/^\d{4}-\d\d-\d\d$/.test(key)||!obj(g)||g.coupon_id!==kind.toUpperCase()+':'+key||g.production!==false||g.publication_blocked!==true||!utc(g.created_at)||!Array.isArray(g.rows)||!g.rows.length||!Array.isArray(g.expected_engines))throw Error('Geçersiz kupon kaydı');
  if(Object.hasOwn(out,key)&&!same(out[key]?.rows,g.rows))throw Error('Arşiv çakışması');
  out[key]=g;
 }
 return out;
}
let cached;
async function canonical(){
 if(!cached)cached=fetch('v20_data/daily_coupons183.json',{cache:'no-store'}).then(r=>{if(r.status===404)return null;if(!r.ok)throw Error('Kalıcı arşiv okunamadı');return r.json()});
 return cached;
}
async function load(kind){
 if(!Object.hasOwn(paths,kind))throw Error('Bilinmeyen kupon türü');
 const [legacy,state]=await Promise.all([fetch(paths[kind],{cache:'no-store'}).then(r=>{if(!r.ok)throw Error('Eski arşiv okunamadı');return r.json()}),canonical()]);
 return merge(kind,legacy,state);
}
const api={merge,load};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Coupon183=api;
})(typeof globalThis!=='undefined'?globalThis:this);
if(typeof document!=='undefined'){
 document.addEventListener('DOMContentLoaded',async()=>{
  if(!/v20_(banko171|power172|foryou173)\.html$/.test(location.pathname))return;

  const day=document.getElementById('day');
  const stats=document.getElementById('stats');

  if(!day||!stats)return;

  const card=document.createElement('section');
  card.className='card';

  const el=(tag,text)=>{
   const n=document.createElement(tag);
   n.textContent=text;
   return n;
  };

  stats.before(card);

  card.append(
   el('h2','Güncel motor analizleri'),
   el('p','Veriler yükleniyor...')
  );

  try{
   const res=await fetch('v20_data/daily_research203.json',{cache:'no-store'});

   if(!res.ok)throw Error('Veri bulunamadı');

   const d=await res.json();
   const at=Date.parse(d.as_of);

   if(d.schema!==203||d.production!==false||
      d.publication_blocked!==true||
      d.locked!==false||!Array.isArray(d.rows)||
      !Number.isFinite(at)||at>Date.now()||
      Date.now()-at>=86400000)
    throw Error('Geçersiz veri');

   function draw(){
    const rows=d.rows.filter(r=>
     r&&typeof r.engine==='string'&&
     /^\d{1,20}$/.test(r.id)&&
     typeof r.home==='string'&&
     typeof r.away==='string'&&
     Number.isFinite(Date.parse(r.kickoff))&&
     Date.parse(r.kickoff)>Date.now()&&
     /^[2-6]\.5 UST$/.test(r.market)
    );

    if(Date.now()-at>=86400000){
     card.replaceChildren(el('p','Analiz süresi doldu. Action çalıştırılmalı.'));
     return;
    }

    const date=r=>new Date(r.kickoff).toISOString().slice(0,10);
    const selected=rows.filter(r=>date(r)===day.value);

    card.replaceChildren(
     el('h2','Güncel motor analizleri'),
     el('p','Araştırma adayları · Kilitli kupon değil'),
     el('p',selected.length+' uygun motor kaydı · UTC')
    );

    if(!selected.length){
     card.append(el('p','Seçilen tarihte doğrulanmış uygun aday yok.'));

     const next=[...new Set(rows.map(date))]
      .sort().find(x=>x>=day.value);

     if(next){
      const btn=el('button','İlk uygun gün: '+next);
      btn.type='button';
      btn.onclick=()=>{
       day.value=next;
       day.dispatchEvent(new Event('change'));
      };
      card.append(btn);
     }
    }

    for(const engine of [...new Set(selected.map(r=>r.engine))].sort()){
     const group=document.createElement('details');
     const matches=selected.filter(r=>r.engine===engine);

     group.append(el('summary',engine+' · '+matches.length+' kayıt'));

     for(const r of matches){
      const p=el('p',r.home+' – '+r.away+' · '+r.market.replace('UST','ÜST')+' · ');

      const a=el('a','Analizi gör');

      a.href='v20_match181.html?'+new URLSearchParams({
       source:'current',
       id:r.id,
       kickoff:r.kickoff
      });

      p.append(a);
      group.append(p);
     }

     card.append(group);
    }
   }

   day.addEventListener('change',draw);
   draw();

  }catch(e){
   card.replaceChildren(
    el('h2','Güncel motor analizleri'),
    el('p','Doğrulanmış güncel veri henüz hazır değil.')
   );
  }
 });
}
