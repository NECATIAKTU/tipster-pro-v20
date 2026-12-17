"""Owner-only historical support; never substitutes for original engine output."""
from collections import defaultdict, Counter
from datetime import timedelta
from math import exp, factorial
from motor_ulke_filtresi import sahip, DAGILIM
from v20_kabul import utc

def research(history, fixtures, as_of):
    cutoff=utc(as_of); index=defaultdict(list); seen=set()
    for r in history:
        t=utc(r['tarih']); l=r['lig']; h=r['ev']; a=r['dep']; x=r['ev_gol']; y=r['dep_gol']
        if t>=cutoff or not sahip(l) or h==a or any(type(g) is not int or not 0<=g<=30 for g in (x,y)): continue
        key=(l,t,h,a)
        if key in seen: raise ValueError('duplicate history')
        seen.add(key); index[l].append((t,h,a,x,y))
    report={m:Counter() for m in DAGILIM}; results=[]
    for row in fixtures:
        f=row['fixture']; l=f['lig']; m=sahip(l)
        if not m: continue
        c=report[m]; c['fixtures']+=1
        if m in row.get('predictions',{}): c['original_present']+=1; continue
        c['original_missing']+=1
        t=min(cutoff,utc(f['tarih'])); past=[r for r in index[l] if t-timedelta(days=365)<=r[0]<t]
        teams=[[r[3]+r[4] for r in past if n in r[1:3]] for n in (f['ev'],f['dep'])]
        if len(past)<30 or min(map(len,teams))<3: c['insufficient']+=1; continue
        prior=sum(r[3]+r[4] for r in past)/len(past)
        mu=sum((sum(s)+5*prior)/(len(s)+5) for s in teams)/2
        p={str(k+.5):max(0.,min(1.,1-sum(exp(-mu)*mu**j/factorial(j) for j in range(k+1)))) for k in range(2,7)}
        results.append(dict(id=row['id'],owner=m,league=l,probabilities=p,league_n=len(past),team_n=list(map(len,teams)),publish=False,model='independent_history_support'))
        c['research_support']+=1
    return dict(research_only=True,promotion_allowed=False,motors={m:dict(c) for m,c in report.items()},rows=results)
