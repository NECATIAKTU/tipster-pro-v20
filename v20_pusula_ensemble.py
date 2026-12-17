"""Shadow ensemble: chronological development/holdout, no publishing or lock changes."""
from collections import defaultdict, Counter
from datetime import timedelta
from statistics import mean
from v20_kabul import utc, read, write, OUT
from v20_pusula_v3 import predict, LINES
from v20_pusula_v4 import rates, distribution
from v20_pusula_v5 import recent_rates
from v20_shared_identity_inputs import normalize_history, aliases, SharedIdentityInputs
from v20_pusula_data_recovery import sample_reason

WEIGHTS=((1,0,0),(0,1,0),(0,0,1),(.5,.25,.25),(.25,.5,.25),(.25,.25,.5),(0,.5,.5))
def models(f,h,days):
    a=predict(f,h,days,.2); b=rates(f,h); c=recent_rates(f,h,5)
    if a is None or b is None or c is None: return None
    return [a,distribution(*b,'poisson'),distribution(*c,'poisson')]
def blend(ms,w):
    if len(w)!=3 or min(w)<0 or abs(sum(w)-1)>1e-9: raise ValueError('invalid weights')
    return [sum(x*m['probabilities'][j] for x,m in zip(w,ms)) for j in range(6)]
def decision(p):
    return max((l for l,x in zip(LINES[1:],p[1:]) if x>=.65),default=None)
def metrics(cases,w):
    rows=[(g,blend(ms,w),ms) for _,g,ms in cases]; choices=[(g,decision(p),ms) for g,p,ms in rows]; selected=[(g,l,ms) for g,l,ms in choices if l is not None]
    return dict(n=len(rows),brier=mean((x-(g>l))**2 for g,p,_ in rows for x,l in zip(p,LINES)),selected=len(selected),hits=sum(g>l for g,l,_ in selected),lines=[dict(line=l,eligible=sum(p[j]>=.65 for _,p,_ in rows),hits=sum(p[j]>=.65 and g>l for g,p,_ in rows)) for j,l in enumerate(LINES)],score_warnings=sum(sum(ms[0]['experimental_score'])<=l for g,l,ms in selected))
def evaluate(h):
    groups=defaultdict(list)
    for r in h: groups[r['lig']].append(r)
    cases=[]
    for rows in groups.values():
        rows.sort(key=lambda r:utc(r['tarih'])); start=0
        for i,f in enumerate(rows):
            t=utc(f['tarih'])
            while start<i and utc(rows[start]['tarih'])<t-timedelta(days=180): start+=1
            past=[r for r in rows[start:i] if utc(r['tarih'])<t]; ms=models(f,past,180)
            if ms: cases.append((t,f['ev_gol']+f['dep_gol'],ms))
    cases.sort(key=lambda x:x[0]); cutoff=cases[int(.7*len(cases))][0]; dev=[c for c in cases if c[0]<cutoff]; hold=[c for c in cases if c[0]>=cutoff]
    key=lambda w:','.join(map(str,w)); dm={key(w):metrics(dev,w) for w in WEIGHTS}; best=min(WEIGHTS,key=lambda w:dm[key(w)]['brier']); return dict(cutoff=cutoff.isoformat(),development=dm,holdout={key(w):metrics(hold,w) for w in WEIGHTS},selected_weights=best,production=False,reused_archive=True)
def fixture_audit(shared,previous,w):
    counts=Counter(); low=Counter(); rows={}
    for ident in shared.fixtures:
        for d in (180,270,365):
            x=shared.get(ident,d); f=x['fixture']; h=sorted(x['history'],key=lambda r:utc(r['tarih']))
            if sample_reason(f,h)!='sufficient': continue
            ms=models(f,h,d)
            if ms is not None: break
        else:
            counts['missing']+=1; continue
        p=blend(ms,w); l=decision(p); alt=max((decision(m['probabilities']) or 0 for m in ms)); status='threshold' if l else 'alternative_review' if alt else 'near_threshold' if p[1]>=.60 else 'low_probability'; counts[status]+=1
        if previous.get(ident,{}).get('status')=='low_probability': low[status]+=1
        rows[ident]=dict(status=status,probabilities=p,shadow_line=l,score_warning=bool(l and sum(ms[0]['experimental_score'])<=l),window=d,publish=False,locked=False)
    return dict(counts=dict(counts),previous_low=dict(low),rows=rows,production=False)
if __name__=='__main__':
    args=[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]; h,_,_=normalize_history(args[0],aliases()); r=evaluate(h); r['fixtures']=fixture_audit(SharedIdentityInputs(*args),read('v20_data/stage7_pusula_identity_review.json')['rows'],r['selected_weights']); write(OUT/'stage7_pusula_ensemble.json',r); print(r['selected_weights'],r['fixtures']['counts'],r['fixtures']['previous_low']); print({k:(v['n'],v['brier'],v['selected'],v['hits']) for k,v in r['holdout'].items()})
