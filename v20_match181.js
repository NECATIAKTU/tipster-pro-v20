"use strict";
(function(root){
const R=typeof module!=='undefined'&&module.exports?require('./v20_result184'):root.Result184;
const lines=['1.5','2.5','3.5','4.5','5.5','6.5'];
const str=x=>typeof x==='string'&&x.trim()?x.trim():'';
const norm=x=>str(x).normalize('NFC').toLowerCase().replace(/\s+/g,' ');
const stamp=x=>typeof x==='string'&&/T.*(?:Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x))?new Date(x).toISOString():'';
const exact=(league,home,away,kickoff)=>[league,home,away].every(str)&&stamp(kickoff)?JSON.stringify([norm(league),norm(home),norm(away),stamp(kickoff)]):'';
const identity=(source,id,kickoff)=>JSON.stringify([source,str(id),stamp(kickoff)]);
const array=x=>Array.isArray(x)?x:[];
const entries=x=>x&&typeof x==='object'&&!Array.isArray(x)?Object.entries(x):[];
const probabilities=(p,scale=100)=>Object.fromEntries(lines.flatMap(l=>typeof p?.[l]==='number'&&Number.isFinite(p[l])&&p[l]>=0&&p[l]<=scale?[[l,p[l]*100/scale]]:[]));
const score=x=>Array.isArray(x)&&x.length===2&&x.every(n=>Number.isInteger(n)&&n>=0)?x:null;
const market=x=>/^([1-6]\.5) (UST|ÜST|OVER)$/.test(x||'')?x.replace(/ (UST|OVER)$/,' ÜST'):'';
const link=(source,id,kickoff)=>'v20_match181.html?'+new URLSearchParams({source,id:String(id??''),kickoff:kickoff||''});
function build(d,now=Date.now(),validLive=()=>[]){
 const groups=new Map(),refs=new Map(),ambiguous=new Set(),byId=new Map();
 function add(source,id,meta,record,forcedKey){
  if(!str(id))return;
  const ref=identity(source,id,meta.kickoff),key=forcedKey||exact(meta.league,meta.home,meta.away,meta.kickoff)||'ref:'+ref;
  if(refs.has(ref)&&refs.get(ref)!==key){ambiguous.add(ref);}else refs.set(ref,key);
  if(!groups.has(key))groups.set(key,{key,home:meta.home||'',away:meta.away||'',league:meta.league||'',kickoff:stamp(meta.kickoff),records:[],refs:[],live:source==='live'});
  const g=groups.get(key);if(!g.refs.some(r=>r.source===source&&r.id===id&&r.kickoff===stamp(meta.kickoff)))g.refs.push({source,id,kickoff:stamp(meta.kickoff)});
  if(record&&str(record.motor)){
   const signature=JSON.stringify(record);if(!g.records.some(r=>JSON.stringify(r)===signature))g.records.push(record);
  }
  if(source==='offline'||source==='current'||source==='olympus'){const k=JSON.stringify([id,stamp(meta.kickoff)]);if(!byId.has(k))byId.set(k,new Set());byId.get(k).add(key);}
  return g;
 }
 // Current calculation and historical snapshot retain separate source references.
 for(const [source,feed,label] of [['current',d.current,'V20 güncel araştırma (yayın kapalı)'],['offline',d.offline,'V20 eski araştırma arşivi']]){
  if(feed?.production!==false||feed?.publication_blocked!==true)continue;
  for(const r of array(feed.rows)){
   const f=r?.fixture;if(!f||!exact(f.lig,f.ev,f.dep,f.tarih))continue;
   for(const [motor,p] of entries(r.predictions))if(p&&p.publish===false)add(source,r.id,{league:f.lig,home:f.ev,away:f.dep,kickoff:f.tarih},{source:label,motor,probabilities:probabilities(p.probabilities),state:'Deneysel • resmî seçim değil'});
  }
 }
 for(const r of array(d.olympus)){
  if(!r||!exact(r.league,r.home,r.away,r.kickoff))continue;
  add('olympus',r.match_id,r,{source:'Olympus Lab • model arşivi',motor:r.engine,probabilities:probabilities(r.probabilities,1),state:'Model kaydı • seçilmiş tahmin değil',actual:r.status==='TAMAMLANDI'?score(r.actual_score):null,locked:r.locked_at||''});
 }
 for(const [engine,lists] of entries(d.olympusTop))for(const [list,v] of entries(lists))for(const r of array(v?.predictions)){
  if(r?.engine!==engine||!lines.includes(String(r.line))||!exact(r.league,r.home,r.away,r.kickoff))continue;
  add('olympus',r.match_id,r,{source:'Olympus Lab • TOP listesi',motor:engine,choice:r.line+' ÜST',probabilities:probabilities({[r.line]:r.probability},1),state:list+' • kaynak seçimi (V20 doğrulanmadı)'});
 }
 for(const [data,source] of [[d.mersin,'Mersin Lab • panel'],[d.mersinArchive,'Mersin Lab • arşiv']])for(const r of array(data?.maclar)){
  if(!r||!exact(r.lig,r.ev_sahibi,r.deplasman,r.tarih))continue;
  const m={league:r.lig,home:r.ev_sahibi,away:r.deplasman,kickoff:r.tarih};
  for(const [motor,p] of entries(r.motorlar))if(p)add('mersin',r.id,m,{source,motor,probabilities:probabilities(p),state:motor==='RADAR X'?'Tanı kaydı • market seçimi yok':'Deneysel model kaydı',locked:r.kilit_zamani||r.hesaplama_zamani||''});
 }
 for(const [motor,v] of entries(d.mersinPerf?.modeller))for(const r of array(v?.kayitlar)){
  if(!r||!exact(r.lig,r.ev_sahibi,r.deplasman,r.tarih)||!lines.includes(String(r.secim)))continue;
  const s=typeof r.skor==='string'&&/^\d+-\d+$/.test(r.skor)?score(r.skor.split('-').map(Number)):null;
  const status=['DOGRU','YANLIS'].includes(r.sonuc)&&s&&((s[0]+s[1]>Number(r.secim))===(r.sonuc==='DOGRU'))?(r.sonuc==='DOGRU'?'Doğru':'Yanlış'):'Kaynak kaydı';
  add('mersin',r.id,{league:r.lig,home:r.ev_sahibi,away:r.deplasman,kickoff:r.tarih},{source:'Mersin Lab • deneysel performans',motor,choice:r.secim+' ÜST',state:status+' (deneysel)',actual:status==='Kaynak kaydı'?null:s,probabilities:probabilities({[r.secim]:r.yuzde}),locked:r.kilit_zamani||''});
 }
 function lockRow(r,source,confirmed){
  if(!r||!str(r.id)||!str(r.engine)||!/^([2-6]\.5) UST$/.test(r.choice||'')||!stamp(r.kickoff)||!stamp(r.locked_at)||!(Date.parse(r.locked_at)<Date.parse(r.kickoff))||Date.parse(r.locked_at)>now)return;
  const k=JSON.stringify([r.id,stamp(r.kickoff)]),keys=byId.get(k),key=keys?.size===1?[...keys][0]:null;
  const g=key&&groups.get(key),b=R.bindingFor(r,d.bindings),m=g?{league:g.league,home:g.home,away:g.away,kickoff:g.kickoff}:b?{league:b.league,home:b.home,away:b.away,kickoff:b.kickoff}:{kickoff:r.kickoff};
  const compatible=!g||b&&norm(b.home)===norm(g.home)&&norm(b.away)===norm(g.away)&&norm(b.league)===norm(g.league);
  const s=confirmed&&compatible?R.scoreFor(r,d.results,d.bindings,now):null;
  add('lock',r.id,m,{source,motor:r.engine,choice:market(r.choice),state:confirmed?(s?(s[0]+s[1]>parseFloat(r.choice)?'Doğru':'Yanlış'):'Bekleyen'):'Arşiv seçimi • kilit defterinde doğrulanmadı',actual:s,probabilities:probabilities(r.probabilities),locked:r.locked_at},key);
 }
 const ledger=d.locks||{};
 for(const [k,r] of entries(ledger))if(r&&k===r.engine+'|'+r.id)lockRow(r,'V20 • kilitli seçim',true);
 for(const [name,a] of [['Günün Bankoları',d.banko],['Power X',d.power],['FOR YOU',d.foryou]])for(const [,day] of entries(a))for(const r of array(day?.rows)){
  const o=r&&ledger[r.engine+'|'+r.id];if(o&&o.choice===r.choice&&o.kickoff===r.kickoff&&o.locked_at===r.locked_at)continue;
  lockRow(r,'V20 • '+name,false);
 }
 for(const r of validLive(d.live,now)){
  if(![r.league,r.home,r.away].every(str))continue;
  const key='live:'+JSON.stringify([r.fixture_id,norm(r.league),norm(r.home),norm(r.away)]);
  add('live',r.fixture_id,{league:r.league,home:r.home,away:r.away,kickoff:''},{source:'Canlı • kaynak kaydı',motor:r.motor,choice:market(r.market),state:'Canlı',actual:[r.home_goals,r.away_goals],minute:r.minute,locked:r.locked_at,observed:r.observed_at},key);
 }
 for(const a of ambiguous)refs.delete(a);
 return {groups:[...groups.values()],find:(source,id,kickoff)=>groups.get(refs.get(identity(source,id,kickoff))),ambiguous};
}
const api={build,link,identity,exact,probabilities,lines};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Match181=api;
})(typeof globalThis!=='undefined'?globalThis:this);
