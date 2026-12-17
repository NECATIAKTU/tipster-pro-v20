"""Pusula shadow model: bounded team-form adjustment; chronological evaluation."""
from collections import defaultdict
from datetime import timedelta
from statistics import mean
from v20_kabul import utc, read, write, OUT
LINES=tuple(i+.5 for i in range(1,7))
WEIGHTS=(0.,.025,.05,.1,.2,.35)
def vectors(fixture, history, days):
    t=utc(fixture['tarih']); h,a=fixture['ev'],fixture['dep']
    rows=[r for r in history if r['lig']==fixture['lig'] and t-timedelta(days=days)<=utc(r['tarih'])<t]
    if len(rows)<30: return None
    rows.sort(key=lambda r:utc(r['tarih']))
    hs=[r for r in rows if h in (r['ev'],r['dep'])]; aws=[r for r in rows if a in (r['ev'],r['dep'])]
    if min(len(hs),len(aws))<5: return None
    def empirical(rs):
        g=[r['ev_gol']+r['dep_gol'] for r in rs]; return [sum(x>line for x in g)/len(g) for line in LINES]
    base=empirical(rows)
    team=list(map(mean,zip(*(empirical(rs[-n:]) for rs in (hs,aws) for n in (5,10,15)))))
    return base,team
def predict(fixture,history,days,weight):
    if weight not in WEIGHTS: raise ValueError('unapproved weight')
    v=vectors(fixture,history,days)
    if v is None: return None
    return [(1-weight)*b+weight*t for b,t in zip(*v)]
def evaluate(history,days):
    leagues=defaultdict(list)
    for r in history: leagues[r['lig']].append(r)
    cases=[]
    for rows in leagues.values():
        rows.sort(key=lambda r:utc(r['tarih']))
        for i,r in enumerate(rows):
            v=vectors(r,rows[:i],days)
            if v is not None: cases.append((utc(r['tarih']),*v,[float(r['ev_gol']+r['dep_gol']>line) for line in LINES]))
    cases.sort(key=lambda x:x[0]); cutoff=cases[int(len(cases)*.7)][0]
    def scores(c):
        return {w:[mean(((1-w)*b[j]+w*t[j]-y[j])**2 for _,b,t,y in c) for j in range(6)] for w in WEIGHTS}
    dev=[x for x in cases if x[0]<cutoff]; hold=[x for x in cases if x[0]>=cutoff]; d=scores(dev); v=scores(hold)
    w=min(WEIGHTS,key=lambda w:mean(d[w]))
    return dict(development=len(dev),holdout=len(hold),cutoff=cutoff.isoformat(),weight=w,development_baseline=float(mean(d[0])),development_candidate=float(mean(d[w])),holdout_baseline=float(mean(v[0])),holdout_candidate=float(mean(v[w])),holdout_lines_baseline=v[0],holdout_lines_candidate=v[w],production=False)
if __name__=='__main__':
    h=read('v20_data/history.json'); write(OUT/'stage7_pusula_v2.json',{'windows':{str(d):evaluate(h,d) for d in (90,150,180)},'production':False})
