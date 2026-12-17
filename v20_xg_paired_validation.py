"""Matched-fixture evaluation with fixed reliability bins; no production promotion."""
from datetime import date
from math import fsum
from v20_xg_walkforward import evaluate
from v20_xg_consensus import LINES, MODELS

WINDOWS=(90,150,180)

def paired_validate(rows, fixtures, split, minimum=30):
    if type(split) is not date or type(minimum) is not int or minimum<1:
        raise ValueError('invalid settings')
    rows, fixtures=list(rows),list(fixtures)
    ids=[f['match_id'] for f in fixtures]
    if len(set(ids))!=len(ids): raise ValueError('duplicate fixture')
    from v20_xg_features import valid_id
    if any(not valid_id(f.get('league_id')) or type(f.get('date')) is not date for f in fixtures):
        raise ValueError('invalid league or date')
    records=[]
    for f in fixtures:
        results={d:evaluate(rows,[f],max_age_days=d) for d in WINDOWS}
        records.append((f,results))
    def summarize(group):
        common=[r for r in group if all(r[1][d]['evaluated']==1 for d in WINDOWS)]
        out={}
        for d in WINDOWS:
            metrics={}
            for m in sorted(MODELS|{'median'}):
                metrics[m]={}
                for k in LINES:
                    pairs=[(r[1][d]['metrics'][m][k]['mean_probability'],r[1][d]['metrics'][m][k]['observed_rate']) for r in common]
                    n=len(pairs); bins=[]
                    for b in range(10):
                        v=[(p,y) for p,y in pairs if min(9,int(p*10))==b]
                        if v:
                            bins.append(dict(bin=b,n=len(v),mean_probability=fsum(p for p,y in v)/len(v),observed_rate=fsum(y for p,y in v)/len(v),sample_sufficient=len(v)>=minimum))
                    metrics[m][k]=dict(n=n,brier=fsum((p-y)**2 for p,y in pairs)/n if n else None,positives=sum(y for p,y in pairs),negatives=sum(1-y for p,y in pairs),bins=bins, sample_sufficient=n>=minimum and sum(y for p,y in pairs)>=minimum and sum(1-y for p,y in pairs)>=minimum)
            out[str(d)]=dict(available=sum(r[1][d]['evaluated'] for r in group),metrics=metrics)
        return dict(total=len(group),matched=len(common),excluded=len(group)-len(common),windows=out)
    def periods(group):
        return {name:summarize([r for r in group if (r[0]['date']<split)==dev]) for name,dev in [('development',True),('holdout',False)]}
    return dict(research_only=True,promotion_allowed=False,split=split.isoformat(),global_results=periods(records),leagues={l:periods([r for r in records if r[0]['league_id']==l]) for l in sorted({f['league_id'] for f in fixtures})})
