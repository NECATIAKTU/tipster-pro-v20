"""Owner-scoped date-only historical coverage; no production changes."""
from collections import Counter, defaultdict
from datetime import date
from motor_ulke_filtresi import DAGILIM, sahip
from v20_global_bank_support import main as bank

def depth(rows, cutoff):
    cutoff=date.fromisoformat(cutoff)
    counts={m:Counter() for m in DAGILIM}; leagues=defaultdict(set); teams=defaultdict(set)
    seen=set(); outside=0
    for r in rows:
        d=date.fromisoformat(r['match_date']); l=r['league']; h=r['home']; a=r['away']
        if d>=cutoff or h==a: continue
        key=(l,d,h,a)
        if key in seen: continue
        seen.add(key); m=sahip(l)
        if m not in counts: outside+=1; continue
        counts[m]['matches']+=1; leagues[m].add(l); teams[m].update([(l,h),(l,a)])
        for days in (90,150,180,365):
            if (cutoff-d).days<=days: counts[m][str(days)]+=1
    return {'research_only':True,'cutoff':str(cutoff),'unassigned':outside,'motors':{m:{'matches':c['matches'],'leagues':len(leagues[m]),'teams':len(teams[m]),**{str(d):c[str(d)] for d in (90,150,180,365)}} for m,c in counts.items()}}

def main():
    rows,_=bank(); return depth(rows,'2026-12-14')
if __name__=='__main__':
    import json
    print(json.dumps(main(),ensure_ascii=False,indent=2))
