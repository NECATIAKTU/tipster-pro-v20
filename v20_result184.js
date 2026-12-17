"use strict";
(function(root){
const obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
const utc=x=>typeof x==='string'&&/T.*(?:Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x))?new Date(x).toISOString():'';
const hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const norm=x=>typeof x==='string'?x.normalize('NFC').trim().replace(/\s+/g,' ').toLowerCase():'';
function same(a,b){if(a===b)return true;if(Array.isArray(a)&&Array.isArray(b))return a.length===b.length&&a.every((x,i)=>same(x,b[i]));if(obj(a)&&obj(b)){const k=Object.keys(a);return k.length===Object.keys(b).length&&k.every(x=>Object.hasOwn(b,x)&&same(a[x],b[x]))}return false}
function bindingFor(r,registry){
 if(!obj(registry)||registry.schema_version!==1||!obj(registry.bindings)||!r||!Object.hasOwn(registry.bindings,r.id))return null;
 const b=registry.bindings[r.id],k=utc(r.kickoff),l=utc(r.locked_at);
 if(!obj(b)||b.match_id!==r.id||b.provider!=='ESPN'||!/^\d{1,20}$/.test(b.event_id||'')||!/^([a-z0-9]+\.)+[a-z0-9]+$/.test(b.league||'')||!norm(b.home)||!norm(b.away)||norm(b.home)===norm(b.away)||!hex(b.binding_sha256)||!utc(b.bound_at)||!k||!l||utc(b.kickoff)!==k||!(utc(b.bound_at)<=l&&l<k))return null;
 if(('home_team_id' in b||'away_team_id' in b)&&(!/^\d{1,20}$/.test(b.home_team_id||'')||!/^\d{1,20}$/.test(b.away_team_id||'')||b.home_team_id===b.away_team_id))return null;
 if(Object.values(registry.bindings).filter(x=>x?.provider===b.provider&&x?.league===b.league&&x?.event_id===b.event_id).length!==1)return null;
 return b;
}
function scoreFor(r,results,registry,now=Date.now()){
 const b=bindingFor(r,registry),v=results&&Object.hasOwn(results,r?.id)?results[r.id]:null;
 if(!b||!obj(v)||v.verification_version!==184||v.status!=='FINISHED'||v.regulation_time!==true||v.match_id!==r.id||v.provider!==b.provider||v.league!==b.league||v.event_id!==b.event_id||norm(v.home)!==norm(b.home)||norm(v.away)!==norm(b.away)||utc(v.kickoff)!==utc(r.kickoff)||!hex(v.proof_sha256)||v.binding_sha256!==b.binding_sha256||!utc(v.verified_at)||!(Date.parse(r.kickoff)<=Date.parse(v.verified_at)&&Date.parse(v.verified_at)<=now))return null;
 if(('home_team_id' in b||'away_team_id' in b)&&(v.home_team_id!==b.home_team_id||v.away_team_id!==b.away_team_id))return null;
 const s=v.score;return Array.isArray(s)&&s.length===2&&s.every(x=>Number.isInteger(x)&&x>=0&&x<=30)?s:null;
}
function perfRows(locks,results,engine,days,now,registry,official=locks){
 return Object.entries(locks||{}).flatMap(([key,r])=>{
  if(!r||r.engine!==engine||key!==r.engine+'|'+r.id||!/^([2-6]\.5) UST$/.test(r.choice)||!utc(r.kickoff)||!utc(r.locked_at))return [];
  const k=Date.parse(r.kickoff),l=Date.parse(r.locked_at);
  if(!(l<k&&l<=now))return [];
  if(days&&(k<Math.floor(now/86400000)*86400000-(days-1)*86400000||k>=Math.floor(now/86400000)*86400000+86400000))return [];
  const locked=official&&Object.hasOwn(official,key)&&same(official[key],r),s=locked?scoreFor(r,results,registry,now):null,b=bindingFor(r,registry);
  return [{...r,state:s?(s[0]+s[1]>parseFloat(r.choice)?'Doğru':'Yanlış'):'Bekleyen',actual:s,verifiedIdentity:b?{home:b.home,away:b.away,league:b.league}:null}];
 });
}
async function load(){
 const files=['v20_data/locks.json','v20_data/verified_results170.json','v20_data/result_fixture_bindings184.json'];
 const [locks,results,bindings]=await Promise.all(files.map(p=>fetch(p,{cache:'no-store'}).then(r=>{if(!r.ok)throw Error('Sonuç kaynağı okunamadı');return r.json()}).then(x=>{if(!obj(x))throw Error('Geçersiz sonuç kaynağı');return x})));
 if(bindings.schema_version!==1||!obj(bindings.bindings))throw Error('Geçersiz maç kimlik defteri');
 return {locks,results,bindings};
}
const api={bindingFor,scoreFor,perfRows,load};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Result184=api;
})(typeof globalThis!=='undefined'?globalThis:this);
