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
