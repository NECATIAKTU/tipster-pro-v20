"""Re-evaluate all fixtures on repaired identities; no publication or locks."""
from collections import Counter
from v20_kabul import utc, read, write, OUT
from v20_shared_identity_inputs import SharedIdentityInputs
from v20_pusula_data_recovery import sample_reason
from v20_pusula_v3 import predict, LINES
from v20_pusula_v4 import rates, distribution
from v20_pusula_selection import select
from v20_motor_inputs import MotorInputs


def compare(base, alt):
    strict=select(base)
    if base is None: return dict(status='missing_data',publish=False,locked=False)
    select(alt)  # validate alternative independently
    score=base.get('experimental_score')
    lines=[dict(line=l,base=p,alternative=q,score_warning=None if score is None else sum(score)<=l) for l,p,q in zip(LINES[1:],base['probabilities'][1:],alt['probabilities'][1:] if alt else [None]*5)]
    threshold=[x['line'] for x in lines if x['base']>=.65]
    status='eligible' if strict['reason']=='eligible' else 'score_warning' if threshold else 'alternative_review' if any(x['alternative'] is not None and x['alternative']>=.65 for x in lines) else 'near_threshold' if any(x['base']>=.60 for x in lines) else 'low_probability'
    return dict(status=status,strict=strict,shadow_line=max(threshold,default=None),lines=lines,publish=False,locked=False)


def audit(original, shared):
    counts=Counter(); recovered=Counter(); windows=Counter(); rows={}
    for ident in original.fixtures:
        old=original.get(ident,180); was_missing=sample_reason(old['fixture'],old['history'])!='sufficient'
        result=compare(None,None); window=None
        if ident in shared.fixtures:
            for d in (180,270,365):
                x=shared.get(ident,d); f=x['fixture']; h=sorted(x['history'],key=lambda r:utc(r['tarih']))
                if sample_reason(f,h)!='sufficient': continue
                base=predict(f,h,d,.2)
                if base is None: continue
                r=rates(f,h); alt=distribution(*r,'poisson') if r else None
                result=compare(base,alt); window=d; break
        counts[result['status']]+=1; windows[str(window)]+=1
        if was_missing: recovered[result['status']]+=1
        rows[ident]={**result,'window':window,'previously_missing':was_missing}
    return dict(counts=dict(counts),recovered=dict(recovered),windows=dict(windows),n=len(rows),rows=rows,production=False,live_verified=False)

if __name__=='__main__':
    args=[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]
    r=audit(MotorInputs(*args),SharedIdentityInputs(*args)); write(OUT/'stage7_pusula_identity_review.json',r); print(r['counts'],r['recovered'],r['windows'])
