"""Match-level Pusula review, separate from official picks and old engines."""
from v20_pusula_v3 import predict, LINES
from v20_pusula_v4 import rates, distribution
from v20_pusula_opportunities import classify
from v20_kabul import utc
from v20_pusula_recovery import recover

def review(fixture, history, days):
    base=predict(fixture,history,days,.2)
    decision=classify(base)
    if base is None:
        return dict(decision=decision,opportunities=[],recovery=recover(base,None,decision),production=False,publish=False,locked=False)
    from datetime import timedelta
    t=utc(fixture['tarih'])
    rows=sorted((r for r in history if r['lig']==fixture['lig'] and t-timedelta(days=days)<=utc(r['tarih'])<t),key=lambda r:utc(r['tarih']))
    params=rates(fixture,rows)
    alt=distribution(*params,'poisson') if params else None
    score=base.get('experimental_score')
    opportunities=[]
    for i,line in enumerate(LINES[1:],1):
        p=base['probabilities'][i]; q=alt['probabilities'][i] if alt else None
        reasons=[]
        if p>=.65 and score is not None and sum(score)<=line: reasons.append('score_conflict')
        if .60<=p<.65: reasons.append('near_threshold')
        if q is not None and q>=.65 and p<.65: reasons.append('alternative_model_signal')
        if reasons: opportunities.append(dict(line=line,probability=p,alternative_probability=q,reasons=reasons,review_only=True))
    return dict(decision=decision,opportunities=opportunities,recovery=recover(base,alt,decision),production=False,publish=False,locked=False)
