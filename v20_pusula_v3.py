"""Experimental Pusula: bounded opponent-adjusted form and joint score distribution.
No production selection, no modification of existing models.
"""
from collections import defaultdict, Counter
from datetime import timedelta
from math import exp
from statistics import mean
from v20_kabul import utc, read, write, OUT
from v20_pusula_v2 import LINES

WEIGHTS=(0., .025, .05, .1, .2)

def poisson(rate, n=31):
    p=[exp(-rate)]
    for k in range(1,n): p.append(p[-1]*rate/k)
    return p

def features(fixture, history, days):
    t=utc(fixture['tarih']); h,a=fixture['ev'],fixture['dep']
    rows=sorted((r for r in history if r['lig']==fixture['lig'] and t-timedelta(days=days)<=utc(r['tarih'])<t),key=lambda r:utc(r['tarih']))
    if len(rows)<30: return None
    sides=defaultdict(list)
    for r in rows:
        sides[r['ev']].append((r['dep'],r['ev_gol'],r['dep_gol'],True))
        sides[r['dep']].append((r['ev'],r['dep_gol'],r['ev_gol'],False))
    if min(len(sides[h]),len(sides[a]))<5: return None
    def emp(rs): return [sum(x+y>line for _,x,y,_ in rs)/len(rs) for line in LINES]
    base=[sum(r['ev_gol']+r['dep_gol']>line for r in rows)/len(rows) for line in LINES]
    team=list(map(mean,zip(*(emp(sides[k][-n:]) for k in (h,a) for n in (5,10,15)))))
    v2=[.9*b+.1*f for b,f in zip(base,team)]
    # Cap only rate estimation, never alter actual outcome/tail observations.
    lh=max(.2,mean(min(5,r['ev_gol']) for r in rows)); la=max(.2,mean(min(5,r['dep_gol']) for r in rows)); avg=(lh+la)/2
    strength={k:((sum(min(5,x) for _,x,_,_ in rs)+10*avg)/(len(rs)+10),(sum(min(5,y) for _,_,y,_ in rs)+10*avg)/(len(rs)+10)) for k,rs in sides.items()}
    def factors(k):
        rs=sides[k]; z=[]
        for n in (5,10,15):
            sub=rs[-n:]; attack=[]; defence=[]
            for opp,x,y,venue in sub:
                of,oa=strength[opp]; attack.append(min(5,x)/max(.2,oa*(lh if venue else la)/avg)); defence.append(min(5,y)/max(.2,of*(la if venue else lh)/avg))
            z.append(((sum(attack)+8)/(len(sub)+8),(sum(defence)+8)/(len(sub)+8)))
        return tuple(min(1.6,max(.55,mean(v))) for v in zip(*z))
    hf,hd=factors(h); af,ad=factors(a)
    rates=(min(6,max(.15,lh*hf*ad)),min(6,max(.15,la*af*hd)))
    ph,pa=map(poisson,rates)
    joint={(i,j):x*y for i,x in enumerate(ph) for j,y in enumerate(pa)}
    mass=sum(joint.values()); joint={k:v/mass for k,v in joint.items()}
    p=[sum(v for (i,j),v in joint.items() if i+j>line) for line in LINES]
    # Construct the V2 joint empirical distribution in fixture home/away orientation.
    empirical=Counter()
    for r in rows: empirical[(r['ev_gol'],r['dep_gol'])]+=.9/len(rows)
    for k in (h,a):
        for n in (5,10,15):
            sub=sides[k][-n:]
            for _,x,y,_ in sub:
                empirical[(x,y) if k==h else (y,x)]+=.1/(6*len(sub))
    scores={w:max(joint.keys() | empirical.keys(),key=lambda k:((1-w)*empirical.get(k,0)+w*joint.get(k,0),-k[0],-k[1])) for w in WEIGHTS}
    return v2,p,scores,rates

def predict(fixture, history, days, weight=0.):
    if weight not in WEIGHTS: raise ValueError('unapproved weight')
    f=features(fixture,history,days)
    if f is None: return None
    base,p,scores,rates=f
    return {'probabilities':[(1-weight)*x+weight*y for x,y in zip(base,p)],'experimental_score':list(scores[weight]),'rates':list(rates),'production':False,'score_distribution_matches_blend':True}

def evaluate(history,days):
    leagues=defaultdict(list)
    for r in history: leagues[r['lig']].append(r)
    cases=[]
    for rows in leagues.values():
        rows.sort(key=lambda r:utc(r['tarih']))
        for i,r in enumerate(rows):
            f=features(r,rows[:i],days)
            if f is not None: cases.append((utc(r['tarih']),*f,[float(r['ev_gol']+r['dep_gol']>l) for l in LINES],(r['ev_gol'],r['dep_gol'])))
    cases.sort(key=lambda x:x[0]); cutoff=cases[int(len(cases)*.7)][0]
    dev=[x for x in cases if x[0]<cutoff]; hold=[x for x in cases if x[0]>=cutoff]
    def scores(c,w): return [mean(((1-w)*b[j]+w*p[j]-y[j])**2 for _,b,p,_,_,y,_ in c) for j in range(6)]
    w=min(WEIGHTS,key=lambda w:mean(scores(dev,w)))
    baseline=scores(hold,0); candidate=scores(hold,w)
    return dict(development=len(dev),holdout=len(hold),cutoff=cutoff.isoformat(),weight=w,holdout_baseline=mean(baseline),holdout_candidate=mean(candidate),lines_baseline=baseline,lines_candidate=candidate,exact_score_hits=sum(s[w]==actual for _,_,_,s,_,_,actual in hold),production=False,reused_retrospective_archive=True)

if __name__=='__main__':
    h=read('v20_data/history.json'); write(OUT/'stage7_pusula_v3.json',{'windows':{str(d):evaluate(h,d) for d in (90,150,180)},'production':False})
