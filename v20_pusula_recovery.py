"""Shadow recovery of rejected matches; no new locked selections."""
from v20_pusula_v3 import LINES

def recover(base, alt, decision):
    if base is None:
        return dict(status='missing_data', lines=[], publish=False, locked=False)
    score=base.get('experimental_score')
    lines=[]
    for i,l in enumerate(LINES[1:],1):
        p=base['probabilities'][i]; q=alt['probabilities'][i] if alt else None
        conflict=None if score is None else sum(score)<=l
        if p>=.65 and conflict: tag='score_warning'
        elif p>=.65: tag='threshold_met'
        elif q is not None and q>=.65: tag='alternative_review'
        elif p>=.60: tag='near_threshold'
        else: tag='low_probability_archive'
        lines.append(dict(line=l, probability=p, alternative_probability=q, score_conflict=conflict, status=tag))
    status='eligible' if decision['reason']=='eligible' else next((tag for tag in ('score_warning','alternative_review','near_threshold') if any(x['status']==tag for x in lines)),'low_probability_archive')
    return dict(status=status,lines=lines,publish=False,locked=False)
