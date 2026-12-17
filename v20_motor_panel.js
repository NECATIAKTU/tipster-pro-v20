"use strict";
(function(){
const el=id=>document.getElementById(id), lines=['1.5','2.5','3.5','4.5','5.5','6.5'];
function flatten(data){
 if(data.production!==false||data.live_verified!==false||data.publication_blocked!==true||!Array.isArray(data.rows))throw Error('Unsafe output');
 const rows=[];
 for(const r of data.rows){
  if(!r.fixture||!r.predictions||typeof r.predictions!=='object')throw Error('Invalid row');
  for(const [motor,p] of Object.entries(r.predictions)){
   const v=lines.map(k=>p.probabilities?.[k]);
   if(p.publish!==false||v.some((n,i)=>!Number.isFinite(n)||n<0||n>100||(i>0&&n>v[i-1]+1e-7)))throw Error('Invalid motor output');
   rows.push([`${r.fixture.ev} – ${r.fixture.dep} (${r.fixture.lig})`,r.fixture.tarih,motor,Array.isArray(p.score)?p.score.join('-'):'—',...v.map(n=>n.toFixed(1)+'%')]);
  }
 }
 return rows;
}
if(typeof module!=='undefined'&&module.exports){module.exports={flatten};return;}
fetch('v20_data/offline_motor_outputs_180.json',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(data=>{
 const rows=flatten(data), names=[...new Set(rows.map(r=>r[2]))].sort();let page=0;const size=100;
 for(const name of ['Tümü',...names]){const o=document.createElement('option');o.value=name;o.textContent=name;el('outputMotor').append(o)}
 function render(){const q=el('outputSearch').value.toLocaleLowerCase('tr'),m=el('outputMotor').value;const filtered=rows.filter(r=>(m==='Tümü'||r[2]===m)&&r[0].toLocaleLowerCase('tr').includes(q));const max=Math.max(0,Math.ceil(filtered.length/size)-1);page=Math.min(page,max);el('outputRows').replaceChildren();for(const row of filtered.slice(page*size,(page+1)*size)){const tr=document.createElement('tr');for(const v of row){const td=document.createElement('td');td.textContent=v;tr.append(td)}el('outputRows').append(tr)}el('outputCount').textContent=`${filtered.length} motor kaydı • Sayfa ${page+1}/${max+1}`;el('outputPrev').disabled=page===0;el('outputNext').disabled=page===max;}
 for(const id of ['outputSearch','outputMotor'])el(id).addEventListener(id==='outputSearch'?'input':'change',()=>{page=0;render()});el('outputPrev').addEventListener('click',()=>{page--;render()});el('outputNext').addEventListener('click',()=>{page++;render()});render();el('outputStatus').textContent=`ÇEVRİMDIŞI • Yayın kapalı • ${data.as_of} • ${data.rows.length} maç kaydı • ${names.length} çıktı veren motor. Kilitli tahmin değildir.`;
}).catch(()=>{el('outputRows').replaceChildren();el('outputStatus').textContent='Motor verisi okunamadı veya güvenlik kontrolünden geçmedi. Yayın kapalı.'});
})();
