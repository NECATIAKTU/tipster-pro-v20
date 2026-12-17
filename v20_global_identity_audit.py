"""Read-only cross-source identity evidence; never automatically merges names."""
from collections import defaultdict, Counter
from pathlib import Path
import json

def audit(history, banks):
    index=defaultdict(set); leagues=defaultdict(Counter); evidence=defaultdict(set)
    for r in history:
        l=r['lig']; leagues[l]['history']+=1
        index[l,r['tarih'][:10],r['ev_gol'],r['dep_gol']].add((r['ev'],r['dep']))
    seen=set()
    for bank in banks:
        for r in bank:
            l=r['league']; d=r['match_date']; h=r['home']; a=r['away']; x=r['home_goals']; y=r['away_goals']; k=(l,d,h,a,x,y)
            if k in seen: continue
            seen.add(k); leagues[l]['alternative']+=1
            matches=index.get((l,d,x,y),set())
            if len(matches)!=1: continue
            oh,oa=next(iter(matches))
            # One identical opponent anchors a candidate; still manual review only.
            if h.casefold()==oh.casefold() and a!=oa: evidence[l,a,oa].add(d)
            if a.casefold()==oa.casefold() and h!=oh: evidence[l,h,oh].add(d)
    return dict(research_only=True,production=False,leagues={l:dict(c) for l,c in sorted(leagues.items())}, candidates=[dict(league=l,alternative=a,existing=b,dates=sorted(ds),review_required=True) for (l,a,b),ds in sorted(evidence.items())],automatic_merges=0)

def main():
    root=Path(__file__).parent/'v20_data'
    h=json.loads((root/'history.json').read_text()); banks=[]
    for p in sorted(root.glob('open*.json')):
        r=json.loads(p.read_text()).get('records',[])
        if r: banks.append(r)
    return audit(h,banks)
