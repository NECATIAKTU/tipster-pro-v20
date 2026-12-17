"""Shadow-only venue-normalized attack/defence experiment. Never publishes."""
from collections import defaultdict
from datetime import timedelta
from math import exp
from statistics import mean
from v20_kabul import utc, read, write, OUT
from v20_pusula_v4 import rates, total_pmf
from v20_pusula_v3 import LINES
from v20_shared_identity_inputs import normalize_history, aliases


def venue_rates(f, rows, prior=12, half=90):
    t=utc(f['tarih']); rows=[r for r in rows if r['lig']==f['lig'] and utc(r['tarih'])<t]
    if len(rows)<30: return None
    w=[2**(-(t-utc(r['tarih'])).total_seconds()/86400/half) for r in rows]
    lh=max(.2,sum(x*r['ev_gol'] for x,r in zip(w,rows))/sum(w)); la=max(.2,sum(x*r['dep_gol'] for x,r in zip(w,rows))/sum(w))
    teams=defaultdict(list)
    for x,r in zip(w,rows):
        teams[r['ev']].append((x,r['ev_gol']/lh,r['dep_gol']/la,True))
        teams[r['dep']].append((x,r['dep_gol']/la,r['ev_gol']/lh,False))
    h,a=f['ev'],f['dep']
    if min(len(teams[h]),len(teams[a]))<5: return None
    def factor(team,venue,k):
        rs=teams[team]; ws=[r[0]*(1 if r[3]==venue else .4) for r in rs]
        return (prior+sum(x*r[k] for x,r in zip(ws,rs)))/(prior+sum(ws))
    return min(6,max(.15,lh*factor(h,True,1)*factor(a,False,2))),min(6,max(.15,la*factor(a,False,1)*factor(h,True,2))),0.


def probs(r):
    p=total_pmf(r[0]+r[1],0)
    return [sum(p[int(l)+1:]) for l in LINES]


def metrics(cs,k):
    n=len(cs); picks=[(max((j for j in range(1,6) if ps[k][j]>=.65),default=-1),g) for _,_,g,ps in cs]; selected=[(i,g) for i,g in picks if i>=1]
    hits=sum(g>LINES[i] for i,g in selected)
    return dict(n=n,brier=mean((p-(g>l))**2 for _,_,g,ps in cs for p,l in zip(ps[k],LINES)),selected=len(selected),hits=hits,wrong=len(selected)-hits,lines={str(l):sum(i==j for i,g in selected) for j,l in enumerate(LINES)})


def evaluate(history):
    groups=defaultdict(list); cases=[]
    for r in history: groups[r['lig']].append((utc(r['tarih']),r))
    for league,rs in groups.items():
        rs.sort(key=lambda x:x[0]); start=0
        for i,(t,f) in enumerate(rs):
            while start<i and rs[start][0]<t-timedelta(days=180): start+=1
            past=[r for dt,r in rs[start:i] if dt<t]; b=rates(f,past)
            if b is None: continue
            ps={'v4':probs(b)}
            for prior in (4,8,12):
                x=venue_rates(f,past,prior); ps[str(prior)]=probs(x)
            cases.append((t,league,f['ev_gol']+f['dep_gol'],ps))
    cases.sort(key=lambda c:c[0]); cutoff=cases[int(.7*len(cases))][0]; dev=[c for c in cases if c[0]<cutoff]; hold=[c for c in cases if c[0]>=cutoff]
    keys=('v4','4','8','12'); best=min(keys,key=lambda k:metrics(dev,k)['brier'])
    return dict(cutoff=cutoff.isoformat(),selected_on_development=best,development={k:metrics(dev,k) for k in keys},holdout={k:metrics(hold,k) for k in keys},production=False,reused_archive=True)

if __name__=='__main__':
    h,_,_=normalize_history(read('v20_data/history.json'),aliases()); result=evaluate(h); write(OUT/'stage7_pusula_venue_calibration.json',result); print(result)
