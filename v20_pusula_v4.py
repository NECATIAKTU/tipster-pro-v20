"""Experimental high-goal models; never publishes picks."""
from collections import defaultdict, Counter
from datetime import timedelta
from math import exp, comb, log1p, isfinite
from statistics import mean, variance
from v20_kabul import utc, read, write, OUT
from v20_pusula_v3 import LINES
from v20_pusula_selection import select
MODELS=('poisson','negative_binomial','mixture')
def total_pmf(mu, alpha):
    if not isfinite(mu) or not isfinite(alpha) or mu<=0 or alpha<0: raise ValueError('invalid parameters')
    if alpha<1e-10:
        p=[exp(-mu)]
        for k in range(1,160): p.append(p[-1]*mu/k)
    else:
        r=1/alpha; q=mu/(mu+r); p=[exp(-r*log1p(mu/r))]
        for k in range(1,160): p.append(p[-1]*(k-1+r)*q/k)
    mass=sum(p)
    if mass<.999999: raise ValueError('truncated distribution')
    return [x/mass for x in p]
def distribution(h,a,alpha,model):
    if model not in MODELS or min(h,a)<=0: raise ValueError('invalid model or rates')
    mu=h+a; share=h/mu
    p=total_pmf(mu,0 if model=='poisson' else alpha)
    if model=='mixture': p=[(x+y)/2 for x,y in zip(p,total_pmf(mu,0))]
    probs=[sum(p[int(l)+1:]) for l in LINES]
    # Conditional binomial split of the total-goal distribution.
    score=max(((i,n-i) for n in range(25) for i in range(n+1)),key=lambda s:(p[sum(s)]*comb(sum(s),s[0])*share**s[0]*(1-share)**s[1],-s[0],-s[1]))
    return dict(probabilities=probs,experimental_score=list(score),production=False,model=model)
def rates(f,rows):
    if len(rows)<30: return None
    h,a=f['ev'],f['dep']; lh=max(.2,mean(r['ev_gol'] for r in rows)); la=max(.2,mean(r['dep_gol'] for r in rows))
    teams=defaultdict(list)
    for r in rows:
        teams[r['ev']].append((r['ev_gol'],r['dep_gol'],True)); teams[r['dep']].append((r['dep_gol'],r['ev_gol'],False))
    if min(len(teams[h]),len(teams[a]))<5: return None
    def rate(team,venue,scored,prior):
        allrows=teams[team]; rs=[r for r in allrows if r[2]==venue][-15:]; recent=allrows[-5:]; k=0 if scored else 1
        return (sum(min(8,r[k]) for r in rs)+.5*sum(min(8,r[k]) for r in recent)+8*prior)/(len(rs)+.5*len(recent)+8)
    hr=min(6,max(.15,rate(h,True,True,lh)*rate(a,False,False,lh)/lh)); ar=min(6,max(.15,rate(a,False,True,la)*rate(h,True,False,la)/la))
    totals=[r['ev_gol']+r['dep_gol'] for r in rows]; m=mean(totals); alpha=min(.5,max(0,(variance(totals)-m)/max(.01,m*m)))
    return hr,ar,alpha
def evaluate(history,days):
    groups=defaultdict(list)
    for r in history: groups[r['lig']].append((utc(r['tarih']),r))
    cases=[]
    for group in groups.values():
        group.sort(key=lambda x:x[0]); start=0
        for i,(t,f) in enumerate(group):
            while start<i and group[start][0]<t-timedelta(days=days): start+=1
            rows=[r for dt,r in group[start:i] if dt<t]; x=rates(f,rows)
            if x: cases.append((t,x,f['ev_gol']+f['dep_gol']))
    cases.sort(key=lambda x:x[0]); cutoff=cases[int(.7*len(cases))][0]; hold=[c for c in cases if c[0]>=cutoff]
    out={}
    for model in MODELS:
        sums=[0.]*6; eligible=[0]*6; hits=[0]*6; choices=Counter(); selected_hits=0; selected_by_line=Counter(); selected_hits_by_line=Counter()
        for _,x,g in hold:
            pred=distribution(*x,model); choice=select(pred); choices[choice['reason']]+=1
            if choice['reason']=='eligible':
                line=choice['choice'].split()[0]; selected_hits+=g>float(line); selected_by_line[line]+=1; selected_hits_by_line[line]+=g>float(line)
            for j,(l,p) in enumerate(zip(LINES,pred['probabilities'])):
                sums[j]+=(p-(g>l))**2; eligible[j]+=p>=.65; hits[j]+=p>=.65 and g>l
        out[model]=dict(brier=mean(sums)/len(hold),line_brier=[s/len(hold) for s in sums],eligible=eligible,eligible_hits=hits,reasons=dict(choices),selected_hits=selected_hits,selected_by_line=dict(selected_by_line),selected_hits_by_line=dict(selected_hits_by_line))
    return dict(holdout=len(hold),cutoff=cutoff.isoformat(),models=out,reused_archive=True,production=False)
if __name__=='__main__':
    h=read('v20_data/history.json'); write(OUT/'stage7_pusula_v4.json',{'windows':{str(d):evaluate(h,d) for d in (90,150,180)},'production':False})
