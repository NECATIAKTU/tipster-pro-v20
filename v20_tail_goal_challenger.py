"""Goal-only chronological research. Never writes production or locked picks."""
from collections import defaultdict, deque
from datetime import date, timedelta
from itertools import groupby
from math import sqrt, exp, log, log1p, expm1, fsum, isfinite
from olympus_lab.history_bridge import identity
from olympus_lab.config import GOAL_LINES
from v20_goal_attack_research import probabilities

MODELS = ('BASE','OPPONENT_ADJUSTED','NB_LEAGUE','NB_OPPONENT','NB_FIXED')

def negative_binomial(mu, alpha):
    """NB2 survival for research; variance = mu + alpha * mu**2.

    Sum rare upper tails directly instead of subtracting nearly equal floats.
    The research dispersion estimator uses alpha <= .5.
    """
    if any(isinstance(x, bool) or not isinstance(x, (int, float))
           or not isfinite(x) for x in (mu, alpha)) or not 0 <= mu <= 200 or alpha < 0:
        raise ValueError('invalid distribution')
    if alpha < 1e-8 or mu == 0:
        return probabilities(mu)
    r = 1 / alpha
    # log1p preserves small mean/dispersion products.
    z = mu / r
    if not isfinite(z):
        raise ValueError('invalid distribution scale')
    q = z / (1 + z)
    log_p0 = -r * log1p(z)
    term = exp(log_p0)
    terms = [term]
    relative = [1.]
    for k in range(1, 7):
        ratio = (r + k - 1) * q / k
        term *= ratio
        terms.append(term)
        relative.append(relative[-1] * ratio)
    out = []
    for k in range(1, 7):
        cdf = fsum(terms[:k+1])
        if cdf < .5:
            value = 1 - cdf
        elif q < .95:
            n = k + 1
            t = terms[k] * ((r + n - 1) * q / n)
            tail = [t]
            total = t
            while t > 0:
                n += 1
                ratio = (r + n - 1) * q / n
                t *= ratio
                tail.append(t)
                total += t
                # Subsequent ratios are bounded by max(q, ratio).
                bound = max(q, ratio)
                if bound < 1 and t <= total * 1e-16 * (1 - bound):
                    break
            value = fsum(tail)
        else:
            # Very long tails: use log-CDF complement without long iteration.
            value = -expm1(min(0., log_p0 + log1p(fsum(relative[1:k+1]))))
        out.append(max(0., min(1., value)))
    return out

def dispersion(totals):
    n=len(totals)
    if n<2: return 0.
    mu=sum(totals)/n
    if mu<=0: return 0.
    variance=sum((x-mu)**2 for x in totals)/(n-1)
    return min(.5,max(0.,(variance-mu)/mu**2))*n/(n+60)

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
                alpha=dispersion([t[1]+t[2] for t in L])
                distributions={'BASE':probabilities(base),'OPPONENT_ADJUSTED':probabilities(adj),'NB_LEAGUE':negative_binomial(base,alpha),'NB_OPPONENT':negative_binomial(adj,alpha),'NB_FIXED':negative_binomial(base,.15)}
                phase='development' if day<split else 'holdout'
                for m,ps in distributions.items():
                    for line,p,s in zip(GOAL_LINES,ps,scores[phase][m]):
                        outcome=x+y>line; s[0]+=(p-outcome)**2; s[3]+=1
                        if p>=(.75 if line==1.5 else .65): s[1]+=1; s[2]+=outcome
            pending.append((l,h,a,x,y,ad,hd,aa,ha))
        for l,h,a,x,y,ad,hd,aa,ha in pending:
            leagues[l].append((day,x,y)); teams[l,h,'H'].append((day,x,y,ad,aa)); teams[l,a,'A'].append((day,y,x,hd,ha))
    result={phase:{m:{str(line):{'n':s[3],'brier':s[0]/s[3] if s[3] else None,'qualified':s[1],'correct':s[2]} for line,s in zip(GOAL_LINES,ss)} for m,ss in models.items()} for phase,models in scores.items()}
    dev=result['development']; eligible=[m for m in MODELS if dev[m]['2.5']['n']>=30]
    chosen=min(eligible,key=lambda m:sum(dev[m][str(line)]['brier'] for line in GOAL_LINES[2:])/4) if eligible else None
    return {'research_only':True,'selection_metric':'mean Brier 3.5–6.5','reused_evaluation_period':True,'split':split.isoformat(),'window':window,'total':len(rows),'chosen_on_development':chosen,'phases':result}
