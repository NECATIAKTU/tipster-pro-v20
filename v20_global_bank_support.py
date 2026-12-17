"""Date-only research inventory; never supplies invented kickoff times or live picks."""
from collections import defaultdict, Counter
import json
from pathlib import Path
from v20_global_identity_audit import main as audit
from v20_global_identity_repair import main as repair
from v20_premier_identity_support import ALIASES
# Explicit club-name equivalences, scoped to the recorded league. Viseu excluded pending league review.
EXTRA={'esp.1': [('club atlético de madrid','Atlético Madrid'),('elche cf','Elche'),('fc barcelona','Barcelona'),('rc celta de vigo','Celta Vigo')], 'fra.1':[('angers sco','Angers'),('olympique de marseille','Marseille'),('stade brestois 29','Brest'),('toulouse fc','Toulouse')], 'ger.1':[('1. FC Union Berlin','Union Berlin')], 'ita.1':[('atalanta bc','Atalanta'),('fc internazionale milano','Internazionale'),('ss lazio','Lazio'),('torino fc','Torino'),('venezia fc','Venezia')], 'ned.1':[('afc ajax','Ajax Amsterdam'),('az','AZ Alkmaar'),("fc twente '65",'FC Twente'),('sc cambuur-leeuwarden','SC Cambuur'),('sc heerenveen','Heerenveen'),('willem ii tilburg','Willem II')], 'por.1':[('casa pia ac','Casa Pia'),('moreirense fc','Moreirense'),('sport lisboa e benfica','Benfica')]}
def inventory(history,banks,mapping):
    groups=defaultdict(list); excluded=Counter()
    def add(l,d,h,a,x,y,source,origin):
        if l=='rus.1': excluded['russia_inactive']+=1; return
        if l=='por.1' and any('académico de viseu' in n.casefold() for n in (h,a)): excluded['viseu_league_review']+=1; return
        h=mapping.get((l,h.casefold()),h.casefold()); a=mapping.get((l,a.casefold()),a.casefold())
        if h==a: excluded['same_team']+=1; return
        groups[l,d,h,a].append((x,y,source,origin))
    for r in history: add(r['lig'],r['tarih'][:10],r['ev'],r['dep'],r['ev_gol'],r['dep_gol'],','.join(r['kaynaklar']),'history')
    for bank in banks:
        for r in bank: add(r['league'],r['match_date'],r['home'],r['away'],r['home_goals'],r['away_goals'],r.get('source','unknown'),'bank')
    rows=[]; conflicts=[]; counts=Counter()
    for (l,d,h,a),values in sorted(groups.items()):
        scores={(x,y) for x,y,_,_ in values}
        if len(scores)!=1: conflicts.append([l,d,h,a]); continue
        x,y=next(iter(scores)); origins={v[3] for v in values}; counts['+'.join(sorted(origins))]+=1
        rows.append(dict(league=l,match_date=d,home=h,away=a,home_goals=x,away_goals=y,sources=sorted({v[2] for v in values}),precision='date',research_only=True))
    return rows,dict(counts=dict(counts),excluded=dict(excluded),conflicts=conflicts,production=False,research_only=True)
def main():
    root=Path(__file__).parent/'v20_data'; h=json.loads((root/'history.json').read_text()); banks=[]
    for p in sorted(root.glob('open*.json')):
        r=json.loads(p.read_text()).get('records',[])
        if r: banks.append(r)
    candidates={(c['league'],c['alternative'].casefold(),c['existing']) for c in audit()['candidates']}
    extra={(l,a.casefold(),b) for l,pairs in EXTRA.items() for a,b in pairs}&candidates
    m={(l,a):b.casefold() for l,a,b in extra}; m.update({(c['league'],c['alternative']):c['existing'].casefold() for c in repair()['approved']}); m.update({('eng.1',a.casefold()):b.casefold() for a,b in ALIASES.items()})
    rows,report=inventory(h,banks,m); report.update(extra_aliases=len(extra),rows=len(rows),leagues=len({r['league'] for r in rows}),alias_review_pending=1)
    return rows,report
