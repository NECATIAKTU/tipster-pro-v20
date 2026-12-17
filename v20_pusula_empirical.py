"""Shadow-only team-conditioned empirical goal tails; preserves original Pusula."""
from collections import defaultdict, Counter
from datetime import timedelta
from statistics import mean
from v20_kabul import utc, read, write, OUT
from v20_shared_identity_inputs import normalize_history, aliases, SharedIdentityInputs
from mersin_lab.motorlar import pusula, LINES

PRIORS=(5,15,30)
def predict(f, history, prior):
    t=utc(f['tarih'])
    rows=sorted((r for r in history if r['lig']==f['lig'] and utc(r['tarih'])<t), key=lambda r:utc(r['tarih']))
    base=pusula(rows)
    if base is None: return None
    home=[r for r in rows if f['ev'] in (r['ev'],r['dep'])][-15:]
    away=[r for r in rows if f['dep'] in (r['ev'],r['dep'])][-15:]
    if min(len(home),len(away))<5: return None
    # Each historical fixture contributes at most once, with recency and venue weights.
    weights={}
    for team,rs,venue in ((f['ev'],home,'ev'),(f['dep'],away,'dep')):
        for i,r in enumerate(reversed(rs)):
            key=(r['tarih'],r['ev'],r['dep']); w=(.9**i)*(1 if r[venue]==team else .5)
            weights[key]=(r,max(w,weights.get(key,(None,0))[1]))
    n=sum(w for r,w in weights.values())
    return [(prior*b+sum(w for r,w in weights.values() if r['ev_gol']+r['dep_gol']>l))/(prior+n) for l,b in zip(LINES,base)]

def metrics(cases,k):
    vals=[(g,p[k]) for _,g,p in cases]; chosen=[(g,max((l for l,x in zip(LINES[1:],v[1:]) if x>=.65),default=0)) for g,v in vals]; chosen=[(g,l) for g,l in chosen if l]
    return dict(n=len(vals),brier=mean((x-(g>l))**2 for g,v in vals for l,x in zip(LINES,v)),selected=len(chosen),hits=sum(g>l for g,l in chosen),lines=[dict(line=l,eligible=sum(v[j]>=.65 for g,v in vals),hits=sum(v[j]>=.65 and g>l for g,v in vals)) for j,l in enumerate(LINES)])

def evaluate(h):
    groups=defaultdict(list)
    for r in h: groups[r['lig']].append(r)
    cases=[]
    for rs in groups.values():
        rs.sort(key=lambda r:utc(r['tarih'])); start=0
        for i,f in enumerate(rs):
            t=utc(f['tarih'])
            while start<i and utc(rs[start]['tarih'])<t-timedelta(days=180): start+=1
            past=[r for r in rs[start:i] if utc(r['tarih'])<t]
            ps={str(k):predict(f,past,k) for k in PRIORS}
            if any(v is None for v in ps.values()): continue
            ps['original']=pusula(past); cases.append((t,f['ev_gol']+f['dep_gol'],ps))
    cases.sort(key=lambda c:c[0]); cutoff=cases[int(.7*len(cases))][0]; dev=[c for c in cases if c[0]<cutoff]; hold=[c for c in cases if c[0]>=cutoff]
    dm={k:metrics(dev,k) for k in ('original',*map(str,PRIORS))}; best=min(map(str,PRIORS),key=lambda k:dm[k]['brier']); return dict(cutoff=cutoff.isoformat(),prior=int(best),development=dm,holdout={k:metrics(hold,k) for k in ('original',best)},production=False,reused_archive=True)

def audit(shared, previous, prior):
    rows={}; counts=Counter()
    for ident,r in previous.items():
        if r['status']!='low': continue
        x=shared.get(ident,r['window']); p=predict(x['fixture'],x['history'],prior)
        status='missing' if p is None else 'threshold_review' if max(p[1:])>=.65 else 'near_review' if p[1]>=.60 else 'low'
        counts[status]+=1; rows[ident]=dict(status=status,probabilities=p,publish=False,locked=False)
    return dict(counts=dict(counts),rows=rows)
if __name__=='__main__':
    args=[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]; h,_,_=normalize_history(args[0],aliases()); r=evaluate(h); r['fixtures']=audit(SharedIdentityInputs(*args),read('v20_data/stage7_pusula_preserve.json')['rows'],r['prior']); write(OUT/'stage7_pusula_empirical.json',r); print(r['prior'],r['holdout'],r['fixtures']['counts'])
