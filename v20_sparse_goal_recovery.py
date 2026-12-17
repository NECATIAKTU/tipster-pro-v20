"""Read-only goal recovery: date-only open data and venue-sparse teams.
No fabricated kickoff, no production promotion, no cross-league borrowing.
"""
from collections import defaultdict, Counter, deque
from datetime import date, timedelta
from itertools import groupby
from math import sqrt
from olympus_lab.history_bridge import identity
from olympus_lab.config import GOAL_LINES
from v20_goal_attack_research import probabilities
from v20_dvm_gate import blocked_keys, is_blocked


def prepare(central, bank):
    blocked = blocked_keys(bank)
    groups = defaultdict(list)
    counts = Counter()
    for source, records in [('central',[(r.get('id'),r) for r in central]),('open_date',bank['gecmis'].items())]:
        for ident,r in records:
            if source == 'open_date' and not (r.get('kaynak')=='OpenFootball' and r.get('durum')=='FINISHED' and len(r.get('tarih',''))==10):
                continue
            try:
                if is_blocked(ident,r,blocked): raise ValueError('blocked')
                l=r.get('lig') or r['lig_kodu']; d=date.fromisoformat(r['tarih'][:10]); h=identity(l,r.get('ev') or r['ev_sahibi']); a=identity(l,r.get('dep') or r['deplasman']); x,y=r['ev_gol'],r['dep_gol']
                if not h or not a or h==a or any(type(g) is not int or not 0<=g<=30 for g in (x,y)): raise ValueError('invalid')
                groups[d,l,h,a].append((source,x,y))
            except (ValueError,TypeError,KeyError,AttributeError): counts['rejected']+=1
    rows=[]; base=[]
    for k,rs in sorted(groups.items()):
        if len({(x,y) for _,x,y in rs})!=1:
            counts['conflict']+=1; continue
        _,x,y=rs[0]; row=(*k,x,y); rows.append(row)
        if any(s=='central' for s,_,_ in rs): base.append(row)
        else: counts['open_date_added']+=1
    return base,rows,dict(counts)


def league_tail(mu, league, weights, strength=0.15):
    """Blend team estimate with the same league's observed tail, shrunk to its Poisson prior."""
    total=sum(weights)
    if total<=0: return probabilities(mu)
    mean=sum((t[1]+t[2])*w for t,w in zip(league,weights))/total
    prior=probabilities(mean)
    empirical=[(sum(w for t,w in zip(league,weights) if t[1]+t[2]>line)+30*p)/(total+30) for line,p in zip(GOAL_LINES,prior)]
    return [(1-strength)*p+strength*q for p,q in zip(probabilities(mu),empirical)]

def evaluate(rows, targets, split=date(2026,9,6), relaxed=False, league_days=180, team_days=180, venue_normalized=False, disjoint_prior=False, recency_half_life=None, opponent_adjusted=False, league_distribution=False, robust_excess=None, bayes_strength=5, distribution_mix=0., prediction_sink=None):
    if type(distribution_mix) not in (int,float) or not 0<=distribution_mix<=1: raise ValueError("invalid distribution mix")
    if type(bayes_strength) not in (int,float) or not 1<=bayes_strength<=30: raise ValueError("invalid Bayes prior strength")
    if robust_excess is not None and (type(robust_excess) not in (int,float) or not 0.5<=robust_excess<=5): raise ValueError("invalid robust excess")
    if type(league_days) is not int or not 180<=league_days<=730: raise ValueError("invalid league window")
    if type(team_days) is not int or not 180<=team_days<=365: raise ValueError("invalid team window")
    if recency_half_life is not None and (type(recency_half_life) is not int or not 15<=recency_half_life<=365): raise ValueError("invalid recency half life")
    L=defaultdict(deque); T=defaultdict(deque); V=defaultdict(deque)
    stats=defaultdict(lambda: [[0,0.,0,0] for _ in GOAL_LINES]); covered=set(); reasons=Counter()
    for day, batch in groupby(sorted(rows),key=lambda r:r[0]):
        batch=list(batch)
        pending=[]
        for r in batch:
            _,l,h,a,x,y=r
            if r not in targets: continue
            cutoff=day-timedelta(days=180)
            qs=[L[l],V[l,h,'H'],V[l,a,'A'],T[l,h],T[l,a]]
            recent=[[t for t in q if t[0]>=cutoff] for q in qs]
            league,H,A,F,G=recent
            extended_prior=False
            if relaxed and len(league)<30 and league_days>180:
                league=[t for t in L[l] if t[0]>=day-timedelta(days=league_days)]
                extended_prior=len(league)>=30
            tier='strict'
            if extended_prior or len(league)<30 or min(len(H),len(A))<5:
                if not relaxed: continue
                if len(league)<30: reasons['league_history']+=1; continue
                extended_team=False
                if min(len(F),len(G))<3 and team_days>180:
                    # Only fill a missing team history, keep recent venue observations.
                    tc=day-timedelta(days=team_days)
                    if len(F)<3: F=[t for t in T[l,h] if t[0]>=tc]
                    if len(G)<3: G=[t for t in T[l,a] if t[0]>=tc]
                    extended_team=True
                if min(len(F),len(G))<3: reasons['team_history']+=1; continue
                tier='extended_team' if extended_team else 'all_venue'
            # Older league seasons contribute only as a discounted prior.
            weights=[2**(-max(0,(day-t[0]).days-365)/180) for t in league] if extended_prior else [1.0]*len(league)
            lh=max(.05,sum(t[1]*w for t,w in zip(league,weights))/sum(weights)); la=max(.05,sum(t[2]*w for t,w in zip(league,weights))/sum(weights))
            def observed(t,i):
                value=t[i+3] if opponent_adjusted else t[i]
                expected=lh if (t[3]=='H') == (i==1) else la
                return min(value,expected+robust_excess) if robust_excess is not None else value
            def rate(v,f,i,prior,overall,venue):
                v=v[-15:]
                if disjoint_prior:
                    # Same venue observations already enter the final posterior.
                    f=[t for t in f if t[3]!=venue]
                f=f[-15:]
                if tier in ('all_venue','extended_team'):
                    # Same league, all venues normalized to target venue.
                    weights=[2**(-((day-t[0]).days)/90) if tier=='extended_team' and (day-t[0]).days>180 else 1 for t in f]
                    if recency_half_life is not None:
                        weights=[2**(-((day-t[0]).days)/recency_half_life) for t in f]
                    if venue_normalized:
                        # Normalize each observation by its own venue and goal direction.
                        expected=[lh if (t[3]=='H') == (i==1) else la for t in f]
                        prior *= (sum(observed(t,i)*w for t,w in zip(f,weights))+8*overall)/(sum(e*w for e,w in zip(expected,weights))+8*overall)
                    else:
                        prior=(sum(observed(t,i)*w for t,w in zip(f,weights))+8*overall)/(sum(weights)+8)*prior/overall
                vw=[2**(-((day-t[0]).days)/recency_half_life) for t in v] if recency_half_life is not None else [1.0]*len(v)
                return (sum(observed(t,i)*w for t,w in zip(v,vw))+bayes_strength*prior)/(sum(vw)+bayes_strength)
            overall=(lh+la)/2
            mu=sqrt(rate(H,F,1,lh,overall,'H')*rate(A,G,2,lh,overall,'A'))+sqrt(rate(A,G,1,la,overall,'A')*rate(H,F,2,la,overall,'H'))
            if extended_prior: tier='extended_both' if tier=='extended_team' else 'extended_league'
            covered.add(r); phase='development' if day<split else 'reused_holdout'
            pred = league_tail(mu,league,weights) if league_distribution else probabilities(mu)
            if distribution_mix:
                from v20_tail_goal_challenger import negative_binomial, dispersion
                alpha=dispersion([t[1]+t[2] for t in league])
                pred=[(1-distribution_mix)*p+distribution_mix*q for p,q in zip(pred,negative_binomial(mu,alpha))]
            if prediction_sink is not None: prediction_sink(day,l,tier,tuple(pred),x+y)
            for s,line,p in zip(stats[phase,tier],GOAL_LINES,pred):
                win=x+y>line; s[0]+=1; s[1]+=(p-win)**2
                if p>=(.75 if line==1.5 else .65): s[2]+=1; s[3]+=win
        # Freeze opponent estimates for the whole day before adding any results.
        for _,l,h,a,x,y in batch:
            hx,hy,ax,ay=x,y,y,x
            if opponent_adjusted:
                cutoff=day-timedelta(days=180)
                league=[t for t in L[l] if t[0]>=cutoff]
                if len(league)>=30:
                    lh=max(.05,sum(t[1] for t in league)/len(league)); la=max(.05,sum(t[2] for t in league)/len(league))
                    def factor(team,venue,i,prior):
                        sample=[t for t in V[l,team,venue] if t[0]>=cutoff][-15:]
                        ratio=(sum(t[i] for t in sample)+8*prior)/((len(sample)+8)*prior)
                        return max(.8,min(1.25,ratio))
                    hx=x/factor(a,'A',2,lh); hy=y/factor(a,'A',1,la)
                    ax=y/factor(h,'H',2,la); ay=x/factor(h,'H',1,lh)
            pending.append((l,h,a,x,y,hx,hy,ax,ay))
        for l,h,a,x,y,hx,hy,ax,ay in pending:
            for q,t in ((L[l],(day,x,y)),(V[l,h,'H'],(day,x,y,'H',hx,hy)),(V[l,a,'A'],(day,y,x,'A',ax,ay)),(T[l,h],(day,x,y,'H',hx,hy)),(T[l,a],(day,y,x,'A',ax,ay))): q.append(t)
    return covered,{'coverage':len(covered),'reasons':dict(reasons),'metrics':{p+'_'+t:{str(line):dict(n=s[0],brier=s[1]/s[0],qualified=s[2],correct=s[3]) for line,s in zip(GOAL_LINES,ss)} for (p,t),ss in stats.items()}}

if __name__=='__main__':
    import json
    from pathlib import Path
    base,rows,counts=prepare(json.load(open('v20_data/history.json')),json.load(open('dunya_veri_merkezi/veri_bankasi.json')))
    targets=set(base)
    a,ar=evaluate(base,targets); b,br=evaluate(rows,targets); c,cr=evaluate(rows,targets,relaxed=True)
    report=dict(research_only=True,production=False,central_clean=len(base),combined=len(rows),source_counts=counts,strict_base=ar,strict_extended=br,relaxed=cr,newly_covered=len(c-a),lost=len(a-c),remaining=len(targets-c),new_source_coverage=len(b-a),relaxed_only=len(c-b))
    Path('V20_PLAN_10_SPARSE_RECOVERY_REPORT.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print({k:v for k,v in report.items() if not isinstance(v,dict)},counts)
