"""136–145: additive, uncalibrated goal-market diagnostics, no production writes."""
from math import isfinite, exp
from statistics import mean
from datetime import date
from v20_xg_distribution import tails

LINES = ('2.5','3.5','4.5','5.5','6.5')

def analyze(home_mu, away_mu, history, cutoff):
    if type(cutoff) is not date or any(type(x) not in (int,float) or not isfinite(x) or x<0 for x in (home_mu,away_mu)) or home_mu+away_mu>30:
        raise ValueError('invalid input')
    mu=home_mu+away_mu
    models={name:{k:tails(mu,d)[k] for k in LINES} for name,d in [('poisson',None),('nb2',2),('nb5',5),('nb10',10)]}
    seen=set(); samples=[]; rejected=0
    for r in history:
        try:
            ident=r['match_id']; day=r['date']; h=r['home_minutes']; a=r['away_minutes']
            if not isinstance(ident,str) or not ident or type(day) is not date or day>=cutoff or ident in seen or not isinstance(h,(list,tuple)) or not isinstance(a,(list,tuple)) or any(type(m) is not int or not 1<=m<=90 for m in [*h,*a]): raise ValueError()
            seen.add(ident); samples.append((h,a))
        except (KeyError,TypeError,ValueError): rejected+=1
    def avg(fn): return mean(fn(h,a) for h,a in samples) if samples else None
    return dict(research_only=True,promotion_allowed=False,models=models,spread={k:max(v[k] for v in models.values())-min(v[k] for v in models.values()) for k in LINES},sample_n=len(samples),rejected=rejected,first_half=avg(lambda h,a:sum(m<=45 for m in [*h,*a])),second_half=avg(lambda h,a:sum(m>45 for m in [*h,*a])),early_goal_rate=avg(lambda h,a:any(m<=15 for m in [*h,*a])),late_goal_rate=avg(lambda h,a:any(m>=76 for m in [*h,*a])),one_sided_three_rate=avg(lambda h,a:(len(h)>=3 and not a) or (len(a)>=3 and not h)),mutual_two_rate=avg(lambda h,a:len(h)>=2 and len(a)>=2),poisson_one_sided_three=tails(home_mu)['2.5']*exp(-away_mu)+tails(away_mu)['2.5']*exp(-home_mu),poisson_mutual_two=tails(home_mu)['1.5']*tails(away_mu)['1.5'])
