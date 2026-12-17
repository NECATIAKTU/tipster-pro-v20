"""Shadow-only match-specific candidates; original Mersin models remain unchanged."""
from collections import defaultdict
from datetime import timedelta
import math, statistics
from v20_kabul import utc, LINES, OUT, read, write
from mersin_lab import motorlar as legacy


def candidates(fixture, history, days):
    t=utc(fixture['tarih']); home=fixture['ev']; away=fixture['dep']
    rows=sorted((r for r in history if r['lig']==fixture['lig'] and t-timedelta(days=days)<=utc(r['tarih'])<t),key=lambda r:utc(r['tarih']))
    h=[r for r in rows if home in (r['ev'],r['dep'])]; a=[r for r in rows if away in (r['ev'],r['dep'])]
    if len(rows)<30 or min(len(h),len(a))<5: return None
    # Empirical survival with recency and venue weighting, shrunk to league baseline.
    base=legacy.pusula(rows)
    def weighted(team, matches, venue, line):
        weights=[(0.96**(len(matches)-1-i))*(1.5 if r[venue]==team else 1) for i,r in enumerate(matches)]
        return sum(w*(r['ev_gol']+r['dep_gol']>line) for w,r in zip(weights,matches)),sum(weights)
    p=[]
    for line,b in zip(map(float,LINES),base):
        x,n=weighted(home,h,'ev',line); y,m=weighted(away,a,'dep',line)
        p.append((x+y+12*b)/(n+m+12))
    # Tempo: venue-specific attack/defence means with league shrinkage; dispersion from league.
    mh=statistics.mean(r['ev_gol'] for r in rows); ma=statistics.mean(r['dep_gol'] for r in rows)
    hv=[r for r in h if r['ev']==home]; av=[r for r in a if r['dep']==away]
    def shrink(rs,k,prior): return (sum(r[k] for r in rs)+8*prior)/(len(rs)+8)
    lh=(shrink(hv,'ev_gol',mh)+shrink(av,'ev_gol',mh))/2
    la=(shrink(hv,'dep_gol',ma)+shrink(av,'dep_gol',ma))/2
    mu=lh+la; gs=legacy.goller(rows); lm=statistics.mean(gs); var=statistics.variance(gs)
    if var<=lm or lm<=0 or mu<=0: q=legacy.poisson(mu)
    else:
        shape=lm*lm/(var-lm); prob=(shape/(shape+mu))**shape; cumulative=prob; q=[]
        for k in range(1,7):
            prob*= (shape+k-1)/k*mu/(shape+mu); cumulative+=prob; q.append(max(0.,min(1.,1-cumulative)))
    return {'PUSULA':(base,p),'TEMPO':(legacy.tempo(rows),q)}


def evaluate(history, days):
    leagues=defaultdict(list)
    for r in history: leagues[r['lig']].append(r)
    stats={name:{variant:[0.]*6 for variant in ('original','candidate')} for name in ('PUSULA','TEMPO')}; n=0
    for rows in leagues.values():
        rows=sorted(rows,key=lambda r:utc(r['tarih']))
        for i,r in enumerate(rows):
            out=candidates(r,rows[:i],days)
            if out is None: continue
            n+=1; goals=r['ev_gol']+r['dep_gol']
            for name,pair in out.items():
                for variant,probs in zip(('original','candidate'),pair):
                    for j,(line,p) in enumerate(zip(LINES,probs)): stats[name][variant][j]+=(p-(goals>float(line)))**2
    return {'paired_matches':n,'brier':{name:{v:[round(x/n,6) for x in vals] if n else None for v,vals in variants.items()} for name,variants in stats.items()}}

if __name__=='__main__':
    history=read('v20_data/history.json')
    write(OUT/'stage7_mersin_candidates.json',{'production':False,'calibration_applied':False,'method':'strict chronological paired replay, fixed parameters, exploratory only','windows':{str(d):evaluate(history,d) for d in (90,150,180)}})
