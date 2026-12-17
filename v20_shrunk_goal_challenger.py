"""Goal-only chronological research. Never writes production or locked picks."""
from collections import defaultdict, deque
from datetime import date, timedelta
from itertools import groupby
from math import sqrt, exp, log
from olympus_lab.history_bridge import identity
from olympus_lab.config import GOAL_LINES
from v20_goal_attack_research import probabilities

MODELS = ('BASE','RECENCY_ATTACK','RECENCY_DEFENCE','RECENCY_BOTH','OPPONENT_ADJUSTED','OPPONENT_BLEND','SHRINK_15','SHRINK_25')

def evaluate(history, split, window=180):
    if type(window) is not int or window <= 0: raise ValueError('invalid window')
    split=date.fromisoformat(split)
    rows=[]; seen=set()
    for r in history:
        d=date.fromisoformat(r['date']); l=r['league']; h,a=(identity(l,r[k]) for k in ('home','away')); x,y=r['home_goals'],r['away_goals']
        key=d,l,h,a
        if not h or not a or h==a or key in seen or any(type(g) is not int or g<0 for g in (x,y)): raise ValueError('invalid match')
        seen.add(key); rows.append((*key,x,y))
    leagues=defaultdict(deque); teams=defaultdict(deque)
    scores={phase:{m:[[0.,0,0,0] for _ in GOAL_LINES] for m in MODELS} for phase in ('development','holdout')}
    for day,batch in groupby(sorted(rows),key=lambda r:r[0]):
        pending=[]
        for _,l,h,a,x,y in batch:
            L,H,A=leagues[l],teams[l,h,'H'],teams[l,a,'A']; cutoff=day-timedelta(days=window)
            for q in (L,H,A):
                while q and q[0][0]<cutoff: q.popleft()
            lh=max(.05,sum(t[1] for t in L)/len(L)) if L else 1.5
            la=max(.05,sum(t[2] for t in L)/len(L)) if L else 1.2
            def rate(q,i,prior,weighted=False):
                sample=list(q)[-15:]; w=[exp(-log(2)*(day-t[0]).days/60) if weighted else 1. for t in sample]
                return (sum(z*t[i] for z,t in zip(w,sample))+5*prior)/(sum(w)+5)
            ha,hd,aa,ad=rate(H,1,lh),rate(H,2,la),rate(A,1,la),rate(A,2,lh)
            base=sqrt(ha*ad)+sqrt(aa*hd)
            # Opponent expectations are frozen before the observed match; only later days may use them.
            # Shrink residual ratios to one, avoiding large ratios from tiny expected counts.
            def ratio(q,observed,expected):
                sample=list(q)[-15:]; return (sum(t[observed] for t in sample)+8)/(sum(t[expected] for t in sample)+8)
            ah,dh,at,dt=ratio(H,1,3),ratio(H,2,4),ratio(A,1,3),ratio(A,2,4)
            adj=lh*ah*dt+la*at*dh
            if len(L)>=30 and min(len(H),len(A))>=5:
                rates={'BASE':base,'RECENCY_ATTACK':sqrt(rate(H,1,lh,True)*ad)+sqrt(rate(A,1,la,True)*hd),'RECENCY_DEFENCE':sqrt(ha*rate(A,2,lh,True))+sqrt(aa*rate(H,2,la,True)),'RECENCY_BOTH':sqrt(rate(H,1,lh,True)*rate(A,2,lh,True))+sqrt(rate(A,1,la,True)*rate(H,2,la,True)),'OPPONENT_ADJUSTED':adj,'OPPONENT_BLEND':(base+adj)/2,'SHRINK_15':.85*base+.15*adj,'SHRINK_25':.75*base+.25*adj}
                phase='development' if day<split else 'holdout'
                for m,mu in rates.items():
                    for line,p,s in zip(GOAL_LINES,probabilities(mu),scores[phase][m]):
                        outcome=x+y>line; s[0]+=(p-outcome)**2; s[3]+=1
                        if p>=(.75 if line==1.5 else .65): s[1]+=1; s[2]+=outcome
            pending.append((l,h,a,x,y,ad,hd,aa,ha))
        for l,h,a,x,y,ad,hd,aa,ha in pending:
            leagues[l].append((day,x,y)); teams[l,h,'H'].append((day,x,y,ad,aa)); teams[l,a,'A'].append((day,y,x,hd,ha))
    result={phase:{m:{str(line):{'n':s[3],'brier':s[0]/s[3] if s[3] else None,'qualified':s[1],'correct':s[2]} for line,s in zip(GOAL_LINES,ss)} for m,ss in models.items()} for phase,models in scores.items()}
    dev=result['development']; eligible=[m for m in MODELS if dev[m]['2.5']['n']>=30]
    chosen=min(eligible,key=lambda m:dev[m]['2.5']['brier']) if eligible else None
    return {'research_only':True,'split':split.isoformat(),'window':window,'total':len(rows),'chosen_on_development':chosen,'phases':result}
