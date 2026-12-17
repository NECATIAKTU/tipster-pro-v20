'use strict';
(function(){
function validate(d,locks){
 const start=Date.parse(d.created_at), engines=d.expected_engines;
 if(d.production!==false||d.publication_blocked!==true||!Number.isFinite(start)||d.coupon_id!=='POWER_X:'+new Date(start).toISOString().slice(0,10)||!Array.isArray(engines)||!engines.length||engines.some(e=>typeof e!=='string'||!e.trim())||new Set(engines).size!==engines.length||!Array.isArray(d.items)||!Array.isArray(d.missing_engines)||!locks||Array.isArray(locks))throw Error('Invalid coupon');
 const used=new Set(),matches=new Set();
 for(const r of d.items){const k=r.choice?.split(' ')[0],o=locks[r.engine+'|'+r.id],kick=Date.parse(r.kickoff),locked=Date.parse(r.locked_at);if(!engines.includes(r.engine)||used.has(r.engine)||typeof r.id!=='string'||!r.id.trim()||matches.has(r.id)||!['2.5','3.5','4.5','5.5','6.5'].includes(k)||r.choice!==k+' UST'||!o||o.id!==r.id||o.engine!==r.engine||o.choice!==r.choice||o.kickoff!==r.kickoff||o.locked_at!==r.locked_at||!Number.isFinite(r.probabilities?.[k])||r.probabilities[k]<65||r.probabilities[k]>100||r.probabilities[k]!==o.probabilities?.[k]||!(locked<=start&&start<kick)||new Date(kick).toISOString().slice(0,10)!==new Date(start).toISOString().slice(0,10))throw Error('Invalid pick');used.add(r.engine);matches.add(r.id);}
 const missing=engines.filter(e=>!used.has(e));if(JSON.stringify(missing)!==JSON.stringify(d.missing_engines)||d.complete!==(missing.length===0))throw Error('Invalid coverage');return d;
}
if(typeof module!=='undefined'&&module.exports){module.exports={validate};return;}
const el=id=>document.getElementById(id),load=async p=>{const r=await fetch(p,{cache:'no-store'});if(!r.ok)throw Error(r.status);return r.json()};
Promise.all([load('v20_data/power_panel.json'),load('v20_data/locks.json')]).then(([d,l])=>{validate(d,l);el('powerStatus').textContent=`Çevrimdışı denetim • Yayın kapalı • ${d.coupon_id} • ${d.items.length}/${d.expected_engines.length}`;for(const e of d.expected_engines){const r=d.items.find(x=>x.engine===e),p=document.createElement('p');p.textContent=r?`${e} • ${r.id} • ${r.choice} • %${r.probabilities[r.choice.split(' ')[0]]}`:`${e} • Uygun kilit yok`;if(r){const a=document.createElement('a');a.textContent=' · Tüm motorları gör →';a.href='v20_match181.html?'+new URLSearchParams({source:'lock',id:r.id,kickoff:r.kickoff});p.append(a)}el('powerRows').append(p);}}).catch(()=>{el('powerRows').replaceChildren();el('powerStatus').textContent='POWER X doğrulanamadı. Yayın kapalı.'});
})();
