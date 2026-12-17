"""Shadow-only recency/venue experiment; no publishing or lock changes."""
from collections import defaultdict, Counter
from datetime import timedelta
from math import exp
from statistics import mean
from v20_kabul import utc, read, write, OUT
from v20_pusula_v4 import rates, distribution
from v20_pusula_v3 import LINES
from v20_shared_identity_inputs import normalize_history, aliases

def recent_rates(f, rows, prior=5):
    if len(rows)<30: return None
    lh=max(.2,mean(r['ev_gol'] for r in rows)); la=max(.2,mean(r['dep_gol'] for r in rows))
    teams=defaultdict(list)
    for r in rows:
        teams[r['ev']].append((r['ev_gol'],r['dep_gol'],True)); teams[r['dep']].append((r['dep_gol'],r['ev_gol'],False))
    h,a=f['ev'],f['dep']
    if min(len(teams[h]),len(teams[a]))<5: return None
    def rate(team, venue, k, base):
        rs=teams[team][-15:]; ws=[exp(-i/5)*(1 if r[2]==venue else .35) for i,r in enumerate(reversed(rs))]
        return (prior*base+sum(w*min(8,r[k]) for w,r in zip(ws,reversed(rs))))/(prior+sum(ws))
    return min(6,max(.15,rate(h,True,0,lh)*rate(a,False,1,lh)/lh)),min(6,max(.15,rate(a,False,0,la)*rate(h,True,1,la)/la)),0.

def evaluate(history):
    groups=defaultdict(list)
    for r in history: groups[r['lig']].append(r)
    cases=[]
    for rs in groups.values():
        rs.sort(key=lambda r:utc(r['tarih'])); start=0
        for i,f in enumerate(rs):
            t=utc(f['tarih'])
            while start<i and utc(rs[start]['tarih'])<t-timedelta(days=180): start+=1
            past=[r for r in rs[start:i] if utc(r['tarih'])<t]; b=rates(f,past)
            if not b: continue
            preds={'v4':distribution(*b,'poisson')['probabilities']}
            for prior in (2,5,10):
                x=recent_rates(f,past,prior); preds[str(prior)]=distribution(*x,'poisson')['probabilities']
            cases.append((t,f['ev_gol']+f['dep_gol'],preds))
    cases.sort(key=lambda c:c[0]); cutoff=cases[int(.7*len(cases))][0]
    def metrics(cs,k):
        return dict(n=len(cs),brier=mean((p-(g>l))**2 for _,g,ps in cs for p,l in zip(ps[k],LINES)),lines=[dict(line=l,eligible=sum(ps[k][j]>=.65 for _,g,ps in cs),hits=sum(ps[k][j]>=.65 and g>l for _,g,ps in cs)) for j,l in enumerate(LINES)])
    dev=[c for c in cases if c[0]<cutoff]; hold=[c for c in cases if c[0]>=cutoff]
    selected=min(('2','5','10'),key=lambda k:metrics(dev,k)['brier'])
    return dict(cutoff=cutoff.isoformat(),selected_prior=selected,development={k:metrics(dev,k) for k in ('v4','2','5','10')},holdout={k:metrics(hold,k) for k in ('v4',selected)},production=False,reused_archive=True)
if __name__=='__main__':
    h,_,_=normalize_history(read('v20_data/history.json'),aliases()); r=evaluate(h); write(OUT/'stage7_pusula_v5.json',r); print(r)
