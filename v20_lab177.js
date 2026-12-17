"use strict";
const $=id=>document.getElementById(id), lab=new URLSearchParams(location.search).get('lab')==='olympus'?'olympus':'mersin';
const names=lab==='olympus'?['ZEUS X','ATHENA X','APOLLO X','ODIN X','HADES X','CHAOS X']:['PUSULA X','ATLAS X','RADAR X','TEMPO X','MATRIX X','MERSIN'];
const lines=['1.5','2.5','3.5','4.5','5.5','6.5'];let data,engine,mode,rows=[],offset=0;
function node(tag,text,parent){const n=document.createElement(tag);n.textContent=text;parent.append(n);return n;}
function button(parent,label,fn){const b=node('button',label,parent);b.className='tile';b.onclick=fn;}
function render(){ $('results').replaceChildren();for(const r of rows.slice(offset,offset+10)){const a=node('article','',$('results'));a.style.cssText='border:1px solid #666;border-radius:10px;padding:12px;margin:8px 0;overflow-wrap:anywhere';node('strong',r.title,a);node('p',r.info,a);if(r.ref){const link=node('a','Tüm motorları gör →',a);link.className='tile';link.href='v20_match181.html?'+new URLSearchParams(r.ref);}} $('next').hidden=offset+10>=rows.length; $('status').textContent=rows.length?`${offset+1}–${Math.min(offset+10,rows.length)} / ${rows.length} kayıt`:'Bu bölüm için doğrulanmış veri yok.';}
function show(m){mode=m;offset=0;rows=[];if(!data)return; if(lab==='mersin'){if(m==='Yüzdelik Analiz'||m==='Detaylı model analizi'){for(const x of data.maclar||[]){const v=x.motorlar?.[engine];if(!v)continue;const info=engine==='RADAR X'?(m==='Detaylı model analizi'?`Sapma: ${v.sapma} | Lig: ${v.lig_ortalama} | Takım: ${v.takim_ortalama}`:'Market olasılığı üretilmiyor'):lines.map(l=>`${l} ÜST: ${typeof v[l]==='number'&&v[l]>=0&&v[l]<=100? '%'+v[l]:'—'}`).join(' | ');rows.push({ref:{source:'mersin',id:x.id,kickoff:x.tarih},title:x.ev_sahibi+' – '+x.deplasman,info:x.tarih+' | '+info});}}}else{const lists=data[engine]||{};const keys=m==='Yüzdelik Analiz'?Object.keys(lists):[m];const seen=new Set();for(const k of keys)for(const x of lists[k]?.predictions||[]){if(x.engine!==engine||!lines.includes(String(x.line)))continue;const id=x.match_id+'|'+x.line;if(seen.has(id))continue;seen.add(id);rows.push({ref:{source:'olympus',id:x.match_id,kickoff:x.kickoff},title:x.home+' – '+x.away,info:x.kickoff+' | '+x.line+' ÜST'+(m==='Yüzdelik Analiz'&&typeof x.probability==='number'&&x.probability>=0&&x.probability<=1?' | %'+(100*x.probability).toFixed(2):'')});}}render();}
const extra={};
async function loadExtra(){const files=lab==='mersin'?{archive:'mersin_lab/mersin_tahmin_arsivi.json',perf:'mersin_lab/mersin_performans.json'}:{perf:'olympus_lab/reports/performance.json',full:'v20_data/olympus_panel_archive179.json'};await Promise.all(Object.entries(files).map(async ([k,v])=>{try{const r=await fetch(v);if(r.ok)extra[k]=await r.json();}catch{}}));}
const originalShow=show;
show=function(m){
 const isDate=['Günlük tahminler','Haftalık tahminler'].includes(m), line=lines.find(l=>m===l+' ÜST');
 if(!isDate&&!line&&!['Performans','Geçmiş sonuçlar','Kalıcı arşiv'].includes(m))return originalShow(m);
 offset=0;rows=[];const today=new Date().toISOString().slice(0,10),end=new Date(Date.parse(today)+7*86400000).toISOString().slice(0,10);
 const dateOK=d=>typeof d==='string'&&(m==='Günlük tahminler'?d.slice(0,10)===today:d.slice(0,10)>=today&&d.slice(0,10)<end);
 if(lab==='mersin'){
 const perf=extra.perf?.modeller?.[engine];
 if(m==='Performans'){for(const l of lines){const v=perf?.cizgiler?.[l];if(v)rows.push({title:l+' ÜST • deneysel rapor',info:`Doğru ${v.dogru} | Yanlış ${v.yanlis} | Bekleyen ${v.bekleyen} | Pas ${v.pas}`});}}
 else if(m==='Geçmiş sonuçlar'){for(const x of perf?.kayitlar||[]){if(!['DOGRU','YANLIS'].includes(x.sonuc))continue;rows.push({ref:{source:'mersin',id:x.id,kickoff:x.tarih},title:x.ev_sahibi+' – '+x.deplasman,info:`${x.tarih} | ${x.secim} ÜST | ${x.skor} | ${x.sonuc}`});}}
 else {for(const x of (m==='Kalıcı arşiv'?extra.archive:data)?.maclar||[]){const v=x.motorlar?.[engine];if(!v||isDate&&!dateOK(x.tarih)||line&&!(typeof v[line]==='number'&&v[line]>=0&&v[line]<=100))continue;rows.push({ref:{source:'mersin',id:x.id,kickoff:x.tarih},title:x.ev_sahibi+' – '+x.deplasman,info:x.tarih+' | '+x.lig+' | '+(line?line+' ÜST • model çıktısı':'Model kaydı')+(m==='Kalıcı arşiv'?' | Kilit: '+(x.kilit_zamani||'belirsiz'):'')});}}
 }else if(m==='Performans'){const v=extra.perf?.engines?.[engine];for(const l of lines){const c=v?.categories?.[l];if(c)rows.push({title:l+' ÜST • kaynak raporu',info:`Sonuçlanan ${c.matches} | Üst gerçekleşen ${c.over_count} | Alt gerçekleşen ${c.under_count} (tahmin başarı oranı değildir)`});}}
 else if(isDate||line){const seen=new Set();for(const list of Object.values(data?.[engine]||{}))for(const x of list.predictions||[]){if(x.engine!==engine||isDate&&!dateOK(x.kickoff)||line&&String(x.line)!==line)continue;const id=x.match_id+'|'+x.line;if(seen.has(id))continue;seen.add(id);rows.push({ref:{source:'olympus',id:x.match_id,kickoff:x.kickoff},title:x.home+' – '+x.away,info:x.kickoff+' | '+x.line+' ÜST • mevcut TOP kaydı'});}}
 render();
};
const previousShow179=show;
show=function(m){
 if(lab!=='olympus'||!['Kalıcı arşiv','Geçmiş sonuçlar','Yüzdelik Analiz','Detaylı model analizi',...lines.map(l=>l+' ÜST')].includes(m))return previousShow179(m);
 offset=0;rows=[];const line=lines.find(l=>m===l+' ÜST');
 if(!Array.isArray(extra.full)){render();$('status').textContent='Tam arşiv okunamadı.';return;}
 for(const x of extra.full.filter(x=>x.engine===engine).sort((a,b)=>String(b.kickoff).localeCompare(String(a.kickoff)))){
 const valid=l=>typeof x.probabilities?.[l]==='number'&&x.probabilities[l]>=0&&x.probabilities[l]<=1;
 const settled=x.status==='TAMAMLANDI'&&Array.isArray(x.actual_score)&&x.actual_score.length===2&&x.actual_score.every(v=>Number.isInteger(v)&&v>=0);
 if(m==='Geçmiş sonuçlar'&&!settled||line&&!valid(line))continue;
 let info=`${x.kickoff} | ${x.league}`;
 if(m==='Yüzdelik Analiz')info+=' | '+lines.map(l=>l+' ÜST: '+(valid(l)?'%'+(100*x.probabilities[l]).toFixed(2):'—')).join(' | ');
 else if(m==='Geçmiş sonuçlar')info+=' | Gerçek skor: '+x.actual_score.join('–')+' | '+lines.map(l=>l+' ÜST: '+(x.actual_score[0]+x.actual_score[1]>Number(l)?'Gerçekleşti':'Gerçekleşmedi')).join(' | ');
 else if(line)info+=' | '+line+' ÜST • model kaydı (seçim garantisi değil)';
 else info+=' | Kilit: '+(x.locked_at||'belirsiz')+' | Model: '+(x.model_version||'belirsiz');
 rows.push({ref:{source:'olympus',id:x.match_id,kickoff:x.kickoff},title:x.home+' – '+x.away,info});
 }render();
};
function select(e){engine=e;$('motor').textContent=e;$('menu').replaceChildren();for(const m of ['Günlük tahminler','Haftalık tahminler',...lines.map(l=>l+' ÜST'),'TOP5','TOP10','TOP20','TOP20_MIX','BANKO2','Performans','Geçmiş sonuçlar','Kalıcı arşiv','Detaylı model analizi','Yüzdelik Analiz'])button($('menu'),m,()=>show(m));show('Günlük tahminler');}
$('heading').textContent=lab==='olympus'?'OLYMPUS LAB':'MERSİN LAB';for(const e of names)button($('engines'),e,()=>select(e));$('next').onclick=()=>{offset+=10;render();};fetch(lab==='olympus'?'olympus_lab/reports/top_lists.json':'mersin_lab/mersin_panel.json').then(r=>{if(!r.ok)throw Error();return r.json();}).then(d=>{data=d;return loadExtra().then(()=>select(engine||names[0]));}).catch(()=>{$('status').textContent='Kaynak okunamadı.';});