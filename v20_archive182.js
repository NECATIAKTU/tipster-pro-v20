"use strict";
(function(root){
const M=typeof module!=='undefined'&&module.exports?require('./v20_match181'):root.Match181;
const obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
const entries=x=>obj(x)?Object.entries(x):[];
const utc=x=>typeof x==='string'&&/T.*(?:Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x))?new Date(x).toISOString():'';
const day=x=>typeof x==='string'&&/^\d{4}-\d\d-\d\d$/.test(x)&&Number.isFinite(Date.parse(x+'T00:00:00Z'))&&new Date(x+'T00:00:00Z').toISOString().slice(0,10)===x?x:'';
const dateOf=x=>utc(x).slice(0,10);
const norm=x=>String(x??'').normalize('NFC').toLowerCase();
const market=x=>/^([1-6]\.5) ÜST$/.test(x||'')?x:'';
const cats={v20:'V20 · kilitli seçim',unconfirmed:'V20 · doğrulanmamış arşiv seçimi',mersin:'Mersin Lab · model arşivi',mersinPerf:'Mersin Lab · deneysel performans',olympus:'Olympus Lab · model arşivi'};
const states={correct:'Doğru',wrong:'Yanlış',pending:'Bekleyen',labCorrect:'Deneysel doğru',labWrong:'Deneysel yanlış',labOther:'Deneysel sonuç yok',model:'Model kaydı',unconfirmed:'Doğrulanmamış seçim'};
const labels={'V20 • kilitli seçim':'v20','V20 • Günün Bankoları':'unconfirmed','V20 • Power X':'unconfirmed','V20 • FOR YOU':'unconfirmed','Mersin Lab • arşiv':'mersin','Mersin Lab • deneysel performans':'mersinPerf','Olympus Lab • model arşivi':'olympus'};
function categoryStatus(r,c){
 if(c==='v20')return r.state==='Doğru'?'correct':r.state==='Yanlış'?'wrong':'pending';
 if(c==='mersinPerf')return r.state==='Doğru (deneysel)'?'labCorrect':r.state==='Yanlış (deneysel)'?'labWrong':'labOther';
 return c==='unconfirmed'?'unconfirmed':'model';
}
function fixtureName(g){return g.home&&g.away?g.home+' – '+g.away:'Maç kimliği: '+(g.refs[0]?.id||'belirsiz');}
function sourceLink(g,c,index){
 const wanted=c==='v20'||c==='unconfirmed'?'lock':c==='olympus'?'olympus':'mersin';
 const ref=g.refs.find(r=>r.source===wanted&&index.find(r.source,r.id,r.kickoff)===g);
 return ref?M.link(ref.source,ref.id,ref.kickoff):'';
}
function archivedRows(index){
 const out=[];
 for(const g of index.groups){
  if(g.live||!dateOf(g.kickoff))continue;
  for(const r of g.records){
   const c=labels[r.source];if(!c)continue;
   out.push({matchKey:g.key,name:fixtureName(g),league:g.league,kickoff:g.kickoff,day:dateOf(g.kickoff),motor:r.motor,source:c,sourceLabel:r.source,choice:market(r.choice),state:categoryStatus(r,c),actual:r.actual||null,locked:r.locked||'',link:sourceLink(g,c,index)});
  }
 }
 return out.sort((a,b)=>b.kickoff.localeCompare(a.kickoff)||a.name.localeCompare(b.name)||a.motor.localeCompare(b.motor));
}
function filter(rows,f={}){
 const q=norm(f.query).trim(),from=day(f.from),to=day(f.to);
 if(f.from&&!from||f.to&&!to||from&&to&&from>to)return [];
 return rows.filter(r=>(!from||r.day>=from)&&(!to||r.day<=to)&&(!f.source||r.source===f.source)&&(!f.motor||r.motor===f.motor)&&(!f.market||r.choice===f.market)&&(!f.state||r.state===f.state)&&(!q||norm([r.name,r.league,r.motor].join(' ')).includes(q)));
}
function counts(rows){
 const result=Object.fromEntries(Object.keys(states).map(k=>[k,0]));
 for(const r of rows)if(Object.hasOwn(result,r.state))result[r.state]++;
 return {...result,total:rows.length,matchedFixtures:new Set(rows.map(r=>r.matchKey)).size};
}
function validPick(r,now){
 return r&&typeof r.engine==='string'&&r.engine.trim()&&typeof r.id==='string'&&r.id.trim()&&/^([2-6]\.5) UST$/.test(r.choice||'')&&utc(r.kickoff)&&utc(r.locked_at)&&Date.parse(r.locked_at)<Date.parse(r.kickoff)&&Date.parse(r.locked_at)<=now;
}
function ledgerMatches(r,o){
 return o&&r.id===o.id&&r.engine===o.engine&&r.choice===o.choice&&utc(r.kickoff)!==''&&utc(r.kickoff)===utc(o.kickoff)&&utc(r.locked_at)!==''&&utc(r.locked_at)===utc(o.locked_at)&&Object.entries(r.probabilities||{}).length===Object.entries(o.probabilities||{}).length&&Object.entries(r.probabilities||{}).every(([k,v])=>o.probabilities?.[k]===v);
}
function coupons(d,index,now=Date.now()){
 const out=[];
 for(const [type,archive,target] of [['banko',d.banko,2],['power',d.power,1],['foryou',d.foryou,2]]){
  for(const [key,c] of entries(archive)){
   if(!day(key)||!obj(c)||!Array.isArray(c.rows))continue;
   const rows=[],seen=new Set(),perMotor=new Map();let invalid=0;
   for(const r of c.rows){
    if(!validPick(r,now)){invalid++;continue;}
    const identity=JSON.stringify([r.engine,r.id,utc(r.kickoff)]);
    if(seen.has(identity)){invalid++;continue;}seen.add(identity);
    perMotor.set(r.engine,(perMotor.get(r.engine)||0)+1);
    const match=index.find('lock',r.id,r.kickoff),o=d.locks?.[r.engine+'|'+r.id],confirmed=ledgerMatches(r,o);
    const p=confirmed&&match?.records.find(x=>x.source==='V20 • kilitli seçim'&&x.motor===r.engine&&x.choice===r.choice.replace('UST','ÜST')&&utc(x.locked)===utc(r.locked_at));
    const state=p?categoryStatus(p,'v20'):'unconfirmed';
    rows.push({motor:r.engine,choice:r.choice.replace('UST','ÜST'),name:match?fixtureName(match):'Maç kimliği: '+r.id,league:match?.league||'',kickoff:utc(r.kickoff),actual:p?.actual||null,state,link:match?M.link('lock',r.id,r.kickoff):''});
   }
   // A malformed group remains visible as archived but must not look like a valid full coupon.
   const overLimit=[...perMotor.values()].some(n=>n>target);
   const weekday=new Date(key+'T00:00:00Z').getUTCDay();
   const end=new Date(Date.parse(key+'T00:00:00Z')+(weekday===1?2:weekday===4?1:0)*86400000).toISOString().slice(0,10);
   const dateMismatch=type==='foryou'?![0,1,4,6].includes(weekday)||rows.some(r=>dateOf(r.kickoff)<key||dateOf(r.kickoff)>end):rows.some(r=>dateOf(r.kickoff)!==key);
   const filtered=invalid||overLimit||dateMismatch;
   // Suppress aggregate success if original coupon is inconsistent.
   const stats=filtered?null:counts(rows.map(r=>({...r,matchKey:r.kickoff+'|'+r.name})));
   out.push({key,type,rows,originalCount:c.rows.length,invalid,overLimit,dateMismatch,stats,missingEngines:Array.isArray(c.missing_engines)?c.missing_engines.filter(e=>typeof e==='string'):null,expectedEngines:Array.isArray(c.expected_engines)?c.expected_engines.length:null});
  }
 }
 return out.sort((a,b)=>b.key.localeCompare(a.key)||a.type.localeCompare(b.type));
}
function filterCoupons(rows,f={}){
 const from=day(f.from),to=day(f.to);
 if(f.from&&!from||f.to&&!to||from&&to&&from>to)return [];
 return rows.filter(r=>(!from||r.key>=from)&&(!to||r.key<=to)&&(!f.type||r.type===f.type));
}
function preset(mode,now=Date.now()){
 const t=new Date(now).toISOString().slice(0,10),n=Date.parse(t+'T00:00:00Z'),shift=d=>new Date(n+d*86400000).toISOString().slice(0,10);
 if(mode==='today')return {from:t,to:t};
 if(mode==='yesterday')return {from:shift(-1),to:shift(-1)};
 if(mode==='7')return {from:shift(-6),to:t};
 if(mode==='30')return {from:shift(-29),to:t};
 return {from:'',to:''};
}
const api={archivedRows,filter,counts,coupons,filterCoupons,preset,day,cats,states};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Archive182=api;
})(typeof globalThis!=='undefined'?globalThis:this);
