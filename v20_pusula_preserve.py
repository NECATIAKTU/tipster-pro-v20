"""Independent empirical Pusula audit; no production or archive mutations."""
from collections import Counter
from math import isfinite
from v20_kabul import utc, read, write, OUT
from v20_pusula_v3 import predict, LINES
from v20_pusula_v4 import rates, distribution
from v20_pusula_v5 import recent_rates
from v20_shared_identity_inputs import SharedIdentityInputs
from mersin_lab.motorlar import pusula

def inspect(f, history):
    rows=sorted((r for r in history if r['lig']==f['lig'] and utc(r['tarih'])<utc(f['tarih'])),key=lambda r:utc(r['tarih']))
    vectors={}; base=pusula(rows)
    if base is not None: vectors['original']=base
    for name, fn in [('v3',lambda:predict(f,rows,365,.2)),('v4',lambda: distribution(*x,'poisson') if (x:=rates(f,rows)) else None),('v5',lambda:distribution(*x,'poisson') if (x:=recent_rates(f,rows,5)) else None)]:
        result=fn()
        if result is not None: vectors[name]=result['probabilities']
    for p in vectors.values():
        if len(p)!=6 or any(not isfinite(x) or not 0<=x<=1 for x in p) or any(a<b for a,b in zip(p,p[1:])): raise ValueError('invalid vector')
    signals={str(l):[k for k,p in vectors.items() if p[j]>=.65] for j,l in enumerate(LINES) if j}
    original_lines=[l for j,l in enumerate(LINES) if j and base is not None and base[j]>=.65]
    status='original_candidate' if original_lines else 'alternative_review' if any(signals.values()) else 'near_review' if any(p[1]>=.60 for p in vectors.values()) else 'low' if vectors else 'missing'
    return dict(status=status,probabilities=vectors,signals=signals,original_line=max(original_lines,default=None),publish=False,locked=False)

def audit(shared,previous):
    counts=Counter(); low=Counter(); rows={}
    for ident in shared.fixtures:
        for days in (180,270,365):
            x=shared.get(ident,days); r=inspect(x['fixture'],x['history'])
            if 'v3' in r['probabilities'] or days==365: break
        rows[ident]={**r,'window':days}; counts[r['status']]+=1
        if previous.get(ident,{}).get('status')=='low_probability': low[r['status']]+=1
    return dict(counts=dict(counts),previous_low=dict(low),rows=rows,production=False)

if __name__=='__main__':
    args=[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]
    r=audit(SharedIdentityInputs(*args),read('v20_data/stage7_pusula_ensemble.json')['fixtures']['rows']); write(OUT/'stage7_pusula_preserve.json',r); print(r['counts'],r['previous_low'])
