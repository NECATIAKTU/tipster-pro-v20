"""Read-only owner-scoped historical feed, with no production publication."""
from collections import defaultdict
from datetime import date,timedelta
from motor_ulke_filtresi import DAGILIM,sahip
from v20_global_bank_support import main as bank

class OwnerFeed:
    def __init__(self, rows):
        self.index=defaultdict(dict)
        for r in rows:
            l=r['league']; m=sahip(l); d=date.fromisoformat(r['match_date'])
            h,a=r['home'],r['away']; x,y=r['home_goals'],r['away_goals']
            if m not in DAGILIM or l.startswith('rus.') or h==a or any(type(g) is not int or g<0 for g in (x,y)): continue
            key=(d,h,a); group=self.index[m,l]
            if key in group and group[key] != (x,y): raise ValueError('conflicting score')
            group[key]=(x,y)
    def get(self,motor,league,cutoff,days=365):
        if motor not in DAGILIM or sahip(league)!=motor: raise ValueError('owner mismatch')
        if days not in (90,150,180,365): raise ValueError('window')
        end=date.fromisoformat(cutoff); start=end-timedelta(days=days)
        return [dict(lig=league,match_date=str(d),ev=h,dep=a,ev_gol=x,dep_gol=y) for (d,h,a),(x,y) in sorted(self.index.get((motor,league),{}).items()) if start<=d<end]
    def dispatch(self,motor,league,cutoff,consumer,days=365):
        return consumer(self.get(motor,league,cutoff,days))

def main():
    rows,_=bank(); feed=OwnerFeed(rows)
    return {m:sum(len(feed.get(m,l,'2026-12-14')) for owner,l in feed.index if owner==m) for m in DAGILIM}
if __name__=='__main__': print(main())
