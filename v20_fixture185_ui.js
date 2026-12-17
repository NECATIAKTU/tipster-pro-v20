"use strict";
(async()=>{
const $=id=>document.getElementById(id),el=(tag,text,cls)=>{const n=document.createElement(tag);n.textContent=text??'';if(cls)n.className=cls;return n};
try{
 const r=await fetch('v20_data/fixture_binding185_report.json',{cache:'no-store'});if(!r.ok)throw Error();const d=await r.json();
 if(!d||d.production!==false||d.publication_blocked!==true||d.locked!==false)throw Error();
 $('status').textContent=d.rehearsal===true?'Sağlayıcı kimlik provası · geçici kayıt · yayın kapalı':'Paket araştırma verisi · canlı kimlik provası yapılmadı · yayın kapalı';
 const amounts=d.rehearsal===true?[['Uygun maç',d.eligible_fixtures],['Sağlayıcı kontrolü',d.provider_attempts],['Kimliği doğrulanan',d.confirmed_fixture_count],['Geçici kilit',d.temporary_locked_count],['Sırada',d.deferred_fixtures]]:[['Araştırma maçı',d.fixture_count],['Birleşik araştırma ID',d.composite_research_ids],['Doğrulanmış kimlik',d.confirmed_fixture_count],['Geçici kilit',d.temporary_locked_count]];
 for(const [label,n] of amounts){const c=el('div','','tile');c.style.display='grid';c.append(el('strong',Number.isInteger(n)&&n>=0?String(n):'—'),el('small',label));$('summary').append(c)}
 const motors=Object.entries(d.motor_counts||{});for(const [motor,n] of motors)$('motors').append(el('p',motor+' · '+n+' geçici kayıt'));if(!motors.length)$('motors').append(el('p','Doğrulanmış prova kaydı yok.'));
 const match=Array.isArray(d.binding_evidence)?d.binding_evidence:[];let page=0;
 function render(){
  const q=$('search').value.trim().toLowerCase(),rows=match.filter(x=>[x.league,x.home,x.away,x.match_id].join(' ').toLowerCase().includes(q)),max=Math.max(0,Math.ceil(rows.length/6)-1);page=Math.min(page,max);const out=$('matches');out.replaceChildren();
  for(const b of rows.slice(page*6,(page+1)*6)){const c=el('article','','motorcard');c.append(el('small',b.league+' · '+b.kickoff),el('strong',b.home+' – '+b.away),el('span','Sağlayıcı maç ID: '+b.event_id),el('small','Takım ID: '+b.home_team_id+' / '+b.away_team_id));out.append(c)}
  if(!rows.length)out.append(el('p','Bu görünümde eşleşme kaydı yok.'));
  $('page').textContent=(page+1)+' / '+(max+1);$('prev').disabled=page===0;$('next').disabled=page===max;
 }
 const labels={expired_fixture:'Başlamış maç',team_identity_conflict:'Takım kimliği uyuşmadı',outside_motor_country:'Motorun ülke kapsamı dışında',insufficient_team_history:'Takım geçmişi yetersiz',invalid_probability_vector:'Geçersiz olasılık',no_eligible_market:'Uygun market yok',fixture_without_eligible_pick:'Uygun motor seçimi yok',expired_during_rehearsal:'Prova sırasında başlayan maç'};
 for(const [k,v] of Object.entries(d.skips||{}))if(v)$('rejected').append(el('p',(labels[k]||k)+' · '+v));
 for(const x of (d.rejected||[]))$('rejected').append(el('p',x.id+' · '+x.reason));
 if(!$('rejected').childElementCount)$('rejected').append(el('p','Bu raporda ayrıntılı sağlayıcı reddi yok.'));
 $('search').oninput=()=>{page=0;render()};$('prev').onclick=()=>{page--;render()};$('next').onclick=()=>{page++;render()};render();
}catch(e){$('status').textContent='Kimlik denetim raporu okunamadı. Canlı doğrulama yapılmış sayılmaz.';$('prev').disabled=$('next').disabled=true;}
})();
