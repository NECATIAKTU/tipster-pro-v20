"""Read-only walk-forward defence-strength research, with matched comparisons."""
from collections import defaultdict, deque
from datetime import date, timedelta
from itertools import groupby
from math import sqrt, exp, log
from olympus_lab.history_bridge import identity
from olympus_lab.config import GOAL_LINES
from v20_goal_attack_research import probabilities


def evaluate_defence(history, window=180):
    if type(window) is not int or window <= 0:
        raise ValueError('invalid window')
    rows, seen = [], set()
    for r in history:
        d, l = date.fromisoformat(r['date']), r['league']
        h,a = (identity(l,r[k]) for k in ('home','away'))
        x,y = r['home_goals'],r['away_goals']
        key = d,l,h,a
        if not h or not a or h==a or key in seen or any(type(g) is not int or g<0 for g in (x,y)):
            raise ValueError('invalid or duplicate match')
        seen.add(key); rows.append((*key,x,y))
    leagues, teams = defaultdict(deque), defaultdict(deque)
    stats = {m:[[0.,0,0] for _ in GOAL_LINES] for m in ('BASE','RECENCY_ATTACK','RECENCY_DEFENCE','RECENCY_BOTH')}
    n=0
    for day, batch in groupby(sorted(rows),key=lambda r:r[0]):
        batch=list(batch)
        for _,l,h,a,x,y in batch:
            L,H,A=leagues[l],teams[l,h,'H'],teams[l,a,'A']
            cutoff=day-timedelta(days=window)
            for q in (L,H,A):
                while q and q[0][0]<cutoff: q.popleft()
            if len(L)<30 or min(len(H),len(A))<5: continue
            lh=max(.05,sum(t[1] for t in L)/len(L)); la=max(.05,sum(t[2] for t in L)/len(L))
            def rate(q,i,prior,weighted=False):
                sample=list(q)[-15:]
                weights=[exp(-log(2)*(day-t[0]).days/60) if weighted else 1. for t in sample]
                return (sum(w*t[i] for w,t in zip(weights,sample))+5*prior)/(sum(weights)+5)
            for m, aw, dw in [('BASE',False,False),('RECENCY_ATTACK',True,False),('RECENCY_DEFENCE',False,True),('RECENCY_BOTH',True,True)]:
                hd,ad=rate(H,2,la,dw),rate(A,2,lh,dw)
                mu=sqrt(rate(H,1,lh,aw)*ad)+sqrt(rate(A,1,la,aw)*hd)
                for line,p,s in zip(GOAL_LINES,probabilities(mu),stats[m]):
                    outcome=x+y>line; s[0]+=(p-outcome)**2
                    if p>=(.75 if line==1.5 else .65): s[1]+=1; s[2]+=outcome
            n+=1
        for _,l,h,a,x,y in batch:
            leagues[l].append((day,x,y)); teams[l,h,'H'].append((day,x,y)); teams[l,a,'A'].append((day,y,x))
    return {'research_only':True,'window':window,'half_life_days':60,'total':len(rows),'common':n,'models':{m:{str(line):{'brier':s[0]/n if n else None,'qualified':s[1],'correct':s[2]} for line,s in zip(GOAL_LINES,ss)} for m,ss in stats.items()}}
