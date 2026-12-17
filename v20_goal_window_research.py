"""Read-only, matched-cohort walk-forward goal window comparison."""
from collections import defaultdict, deque
from datetime import date, timedelta
from itertools import groupby
from math import sqrt
from v20_goal_attack_research import probabilities
from olympus_lab.config import GOAL_LINES
from olympus_lab.history_bridge import identity

WINDOWS = (90, 150, 180)

def evaluate_windows(history):
    rows = []
    seen = set()
    for r in history:
        day = date.fromisoformat(r['date'])
        league = r['league']
        home, away = (identity(league, r[k]) for k in ('home','away'))
        hg, ag = r['home_goals'], r['away_goals']
        if home == away or any(type(v) is not int or v < 0 for v in (hg,ag)):
            raise ValueError('invalid match')
        key = (day, league, home, away)
        if key in seen:
            raise ValueError('duplicate match')
        seen.add(key)
        rows.append((day,league,home,away,hg,ag))
    league_history = {w: defaultdict(deque) for w in WINDOWS}
    teams = {w: defaultdict(deque) for w in WINDOWS}
    coverage = dict.fromkeys(WINDOWS,0)
    stats = {w: [[0.,0,0] for _ in GOAL_LINES] for w in WINDOWS}
    common = 0
    for day,batch in groupby(sorted(rows), key=lambda r:r[0]):
        batch = list(batch)
        for _,league,home,away,hg,ag in batch:
            predictions = {}
            for w in WINDOWS:
                cutoff = day-timedelta(days=w)
                l = league_history[w][league]
                h = teams[w][league,home,'H']; a = teams[w][league,away,'A']
                for q in (l,h,a):
                    while q and q[0][0] < cutoff: q.popleft()
                if len(l)<30 or min(len(h),len(a))<5: continue
                lh=max(.05,sum(x[1] for x in l)/len(l)); la=max(.05,sum(x[2] for x in l)/len(l))
                def rate(q,i,prior):
                    sample=list(q)[-15:]
                    return (sum(x[i] for x in sample)+5*prior)/(len(sample)+5)
                mu=sqrt(rate(h,1,lh)*rate(a,2,lh))+sqrt(rate(a,1,la)*rate(h,2,la))
                predictions[w]=probabilities(mu)
                coverage[w]+=1
            if len(predictions)!=len(WINDOWS): continue
            common+=1
            for w,ps in predictions.items():
                for i,(line,p) in enumerate(zip(GOAL_LINES,ps)):
                    y=hg+ag>line
                    s=stats[w][i]; s[0]+=(p-y)**2
                    if p >= (.75 if line==1.5 else .65): s[1]+=1; s[2]+=int(y)
        for _,league,home,away,hg,ag in batch:
            for w in WINDOWS:
                league_history[w][league].append((day,hg,ag))
                teams[w][league,home,'H'].append((day,hg,ag))
                teams[w][league,away,'A'].append((day,ag,hg))
    return {'research_only':True,'total':len(rows),'common':common,'coverage':coverage,'windows':{w:{str(line):{'brier':s[0]/common if common else None,'qualified':s[1],'correct':s[2]} for line,s in zip(GOAL_LINES,stats[w])} for w in WINDOWS}}
