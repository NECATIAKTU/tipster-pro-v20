"use strict";
(function(root){
const markets=['1.5','2.5','3.5','4.5','5.5','6.5'];
const obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
const stamp=x=>typeof x==='string'&&/T.*(?:Z|[+-]\d\d:\d\d)$/.test(x)?Date.parse(x):NaN;
const hex=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x);
const numId=x=>typeof x==='string'&&/^\d{1,20}$/.test(x);
const str=x=>typeof x==='string'&&!!x.trim();
function validate(data,owners,now){
 if(!obj(data)||data.schema!==193||data.mode!=='current_offline_research'||data.production!==false||data.publication_blocked!==true||data.live_verified!==false||data.scope_version!==192||data.daily_route_count!==30||!hex(data.receipt_sha256)||!hex(data.calculation_sha256)||!Array.isArray(data.rows)||!obj(data.counts)||!obj(owners))throw Error('Güncel veri sözleşmesi geçersiz');
 const at=stamp(data.as_of),until=stamp(data.valid_until);
 if(!Number.isFinite(at)||!Number.isFinite(until)||until-at!==86400000||at>now||now>=until)throw Error('Güncel veri süresi dolmuş veya tarih geçersiz');
 const c=data.fixture_coverage,held=c?.held;
 if(!obj(c)||!Array.isArray(c.requested)||c.requested.length!==37||new Set(c.requested).size!==37||!Array.isArray(c.verified)||!obj(held)||Object.entries(held).some(([l,v])=>!['ger.3','pol.1'].includes(l)||v!=='HTTP_400'||!c.requested.includes(l))||JSON.stringify(c.verified)!==JSON.stringify(c.requested.filter(l=>!Object.hasOwn(held,l))))throw Error('Fikstür kaynak kapsamı geçersiz');
 const byCountry=new Map();
 for(const [motor,countries] of Object.entries(owners)){
  if(!Array.isArray(countries))throw Error('Motor ülke listesi geçersiz');
  for(const c of countries){if(byCountry.has(c))throw Error('Ülke sahipliği çakıştı');byCountry.set(c,motor)}
 }
 if(Object.keys(owners).length!==10||data.fixture_count!==data.rows.length)throw Error('Motor kapsamı geçersiz');
 const seen=new Set(),counts=Object.create(null);
 for(const r of data.rows){
  const f=r?.fixture,s=r?.source_identity,owner=byCountry.get(f?.lig?.split('.')[0]),k=stamp(f?.tarih);
  if(!str(r?.id)||seen.has(r.id)||!str(f?.ev)||!str(f?.dep)||!str(f?.lig)||!c.verified.includes(f.lig)||!owner||owner!==r.owner||!Number.isFinite(k)||k<=at||!obj(s)||s.event_id!==r.id||!numId(s.event_id)||!numId(s.home_team_id)||!numId(s.away_team_id)||s.home_team_id===s.away_team_id||!obj(r.predictions))throw Error('Güncel maç kimliği geçersiz');
  seen.add(r.id);
  for(const [motor,p] of Object.entries(r.predictions)){
   if(Object.hasOwn(owners,motor)&&motor!==owner)throw Error('Ülke dışı motor çıktısı');
   const v=p?.probabilities,values=markets.map(k=>v?.[k]);
   if(p?.publish!==false||!obj(v)||Object.keys(v).length!==6||values.some((n,i)=>!Number.isFinite(n)||n<0||n>100||(i&&n>values[i-1]+1e-7)))throw Error('Geçersiz gol olasılığı');
   counts[motor]=(counts[motor]||0)+1;
  }
 }
 if(Object.keys(counts).length!==Object.keys(data.counts).length||Object.entries(counts).some(([m,n])=>data.counts[m]!==n))throw Error('Motor sayısı uyuşmadı');
 return {...data,rows:data.rows.filter(r=>stamp(r.fixture.tarih)>now)};
}
async function load(get=fetch,now=Date.now()){
 const [r,o]=await Promise.all([get('v20_data/current_panel193.json',{cache:'no-store'}),get('motor_ulke_dagilimi.json',{cache:'no-store'})]);
 if(!r.ok||!o.ok)throw Error('Güncel motor verisi henüz hazır değil');
 return validate(await r.json(),await o.json(),now);
}
const api={validate,load,coverageLabel:d=>{const c=d.fixture_coverage;return c.verified.length+'/'+c.requested.length+' fikstür rotası'+(Object.keys(c.held).length?' • Bekleyen: '+Object.keys(c.held).join(', '):'')}};
if(typeof module!=='undefined')module.exports=api;else root.CurrentPanel193=api;
})(typeof globalThis!=='undefined'?globalThis:this);
