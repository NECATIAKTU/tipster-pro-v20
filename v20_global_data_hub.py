"""Isolated research hub; never writes production data."""
import json
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
from v20_global_bank_support import main as bank
from v20_owner_bank_feed import OwnerFeed
from motor_ulke_filtresi import DAGILIM,sahip
from v20_europe_source_scope import collect

def merge(base, candidates, cutoff):
    end=date.fromisoformat(cutoff); rows={}; conflicts=set(); rejected=0
    for r in [*base,*candidates]:
        try:
            l=r['league']; d=date.fromisoformat(r['match_date']); h=r['home'].strip().casefold(); a=r['away'].strip().casefold(); x=r['home_goals']; y=r['away_goals']
            if sahip(l) not in DAGILIM or l.startswith('rus.') or d>=end or not h or not a or h==a or any(type(g) is not int or g<0 for g in (x,y)): raise ValueError()
        except (KeyError,TypeError,ValueError,AttributeError): rejected+=1; continue
        k=(l,str(d),h,a)
        if k in rows and (rows[k]['home_goals'],rows[k]['away_goals'])!=(x,y): conflicts.add(k)
        claims=set(rows.get(k,{}).get('sources',[]))
        labels=r.get('sources',[])
        if isinstance(labels,(list,tuple)):claims.update(x for x in labels if isinstance(x,str) and x)
        if isinstance(r.get('source'),str) and r['source']:claims.add(r['source'])
        rows[k]=dict(league=l,match_date=str(d),home=h,away=a,home_goals=x,away_goals=y,
                     sources=sorted(claims),precision='date',research_only=True)
    return [v for k,v in sorted(rows.items()) if k not in conflicts],dict(rejected=rejected,conflicts=len(conflicts))

def build(cutoff, online=False):
    base,_=bank(); root=Path(__file__).parent
    gaps=json.loads((root/'v20_data/stage155_motor_league_gaps.json').read_text())
    sources=collect(gaps,cutoff)['results'] if online else []
    # Remote rows remain quarantined until source identity and aliases are reviewed.
    rows,checks=merge(base,[],cutoff); feed=OwnerFeed(rows)
    counts={m:sum(len(feed.get(m,l,cutoff)) for owner,l in feed.index if owner==m) for m in DAGILIM}
    return dict(records=rows,owner_counts=counts,checks=checks,remote_candidates=sources,production=False,research_only=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--cutoff',required=True); p.add_argument('--online',action='store_true'); args=p.parse_args()
    print(json.dumps(build(args.cutoff,args.online),ensure_ascii=False))
