"""Goal-only chronological research. Never writes production or locked picks."""
from collections import defaultdict, deque
from datetime import date, timedelta
from itertools import groupby
from math import sqrt, exp, log, isfinite
from olympus_lab.history_bridge import identity
from olympus_lab.config import GOAL_LINES
from v20_goal_attack_research import probabilities

MODELS = ('BASE','ROBUST_FORM','MOMENTUM','EMPIRICAL_TAIL')
from v20_tail_goal_challenger import negative_binomial, dispersion

def form_ratio(sample, observed, expected):
    return sum(w*(sum(t[observed] for t in sample[-n:])+8)/(sum(t[expected] for t in sample[-n:])+8) for n,w in ((5,.5),(10,.3),(15,.2)))


def robust_ratio(sample, observed, expected, cap=2.5):
    # Cap only the positive residual, not the actual result or outcome label.
    # A minimum expected rate prevents a tiny denominator from dominating.
    return sum(w*(sum(min(t[observed], max(.5,t[expected])+cap) for t in sample[-n:])+8)/(sum(t[expected] for t in sample[-n:])+8) for n,w in ((5,.5),(10,.3),(15,.2)))


def momentum_ratio(sample, observed, expected):
    recent, older = sample[-5:], sample[-15:-5]
    if len(recent)<5 or len(older)<5: return 1.0
    def residual(rows):
        return (sum(min(t[observed],max(.5,t[expected])+2.5) for t in rows)+8)/(sum(t[expected] for t in rows)+8)
    return max(.85,min(1.15,sqrt(residual(recent)/residual(older))))

def empirical_tail(model, league, home, away):
    # Convex combination preserves monotonic survival probabilities.
    # League-smoothed empirical tail; both teams contribute equally.
    def survival(rows,line,prior,strength):
        return (sum(t[1]+t[2]>line for t in rows)+strength*prior)/(len(rows)+strength)
    return tuple(.7*p+.3*(survival(home,line,survival(league,line,p,20),15)+survival(away,line,survival(league,line,p,20),15))/2 for line,p in zip(GOAL_LINES,model))

def evaluate(history, split, window=180, *, observer=None):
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
            L,H,A=leagues[l],teams[l,h,'H'],teams[l,a,'A']; F,G=teams[l,h,'ALL'],teams[l,a,'ALL']; cutoff=day-timedelta(days=window)
            for q in (L,H,A,F,G):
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
                alpha=dispersion([t[1]+t[2] for t in L])
                fh,dhf,fa,daf=(form_ratio(list(q),i,j) for q,i,j in ((F,1,3),(F,2,4),(G,1,3),(G,2,4)))
                form=lh*fh*daf+la*fa*dhf
                blend=(base+form)/2
                rh,rdh,ra,rda=(robust_ratio(list(q),i,j) for q,i,j in ((F,1,3),(F,2,4),(G,1,3),(G,2,4)))
                robust=(base+lh*rh*rda+la*ra*rdh)/2
                vh,vdh,va,vda=(robust_ratio(list(q),i,j) for q,i,j in ((H,1,3),(H,2,4),(A,1,3),(A,2,4)))
                venue=(robust+(base+lh*vh*vda+la*va*vdh)/2)/2
                mh,mdh,ma,mda=(momentum_ratio(list(q),i,j) for q,i,j in ((F,1,3),(F,2,4),(G,1,3),(G,2,4)))
                momentum=(base+lh*rh*rda*mh*mda+la*ra*rdh*ma*mdh)/2
                ps=probabilities(momentum)
                distributions={'BASE':probabilities(base),'ROBUST_FORM':probabilities(robust),'MOMENTUM':ps,'EMPIRICAL_TAIL':empirical_tail(ps,list(L),list(F)[-15:],list(G)[-15:])}
                phase='development' if day<split else 'holdout'
                for m,ps in distributions.items():
                    if observer is not None:
                        observer(day, l, m, tuple(ps), x+y)
                    for line,p,s in zip(GOAL_LINES,ps,scores[phase][m]):
                        outcome=x+y>line; s[0]+=(p-outcome)**2; s[3]+=1
                        if p>=(.75 if line==1.5 else .65): s[1]+=1; s[2]+=outcome
            pending.append((l,h,a,x,y,ad,hd,aa,ha))
        for l,h,a,x,y,ad,hd,aa,ha in pending:
            leagues[l].append((day,x,y)); teams[l,h,'H'].append((day,x,y,ad,aa)); teams[l,a,'A'].append((day,y,x,hd,ha)); teams[l,h,'ALL'].append((day,x,y,ad,aa)); teams[l,a,'ALL'].append((day,y,x,hd,ha))
    result={phase:{m:{str(line):{'n':s[3],'brier':s[0]/s[3] if s[3] else None,'qualified':s[1],'correct':s[2]} for line,s in zip(GOAL_LINES,ss)} for m,ss in models.items()} for phase,models in scores.items()}
    dev=result['development']; eligible=[m for m in MODELS if dev[m]['2.5']['n']>=30]
    chosen=min(eligible,key=lambda m:sum(dev[m][str(line)]['brier'] for line in GOAL_LINES[2:])/4) if eligible else None
    return {'research_only':True,'positive_residual_cap':2.5,'selection_metric':'mean Brier 3.5–6.5','reused_evaluation_period':True,'split':split.isoformat(),'window':window,'total':len(rows),'chosen_on_development':chosen,'phases':result}
