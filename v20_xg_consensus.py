"""Shadow-only model agreement; envelope is not a confidence interval."""
from math import isfinite
from statistics import median
from v20_xg_distribution import distribution_research

LINES = tuple(str(i+0.5) for i in range(1,7))
MODELS = {'poisson','nb_2','nb_5','nb_10'}

def consensus(models):
    if set(models) != MODELS:
        raise ValueError('missing model')
    for m in models.values():
        if set(m) != set(LINES):
            raise ValueError('missing line')
        values = [m[k] for k in LINES]
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not isfinite(v) or not 0 <= v <= 1 for v in values) or values != sorted(values,reverse=True):
            raise ValueError('invalid probabilities')
    result = {}
    for k in LINES:
        v = [m[k] for m in models.values()]
        result[k] = dict(low=min(v), high=max(v), median=median(v), spread=max(v)-min(v))
    # Research threshold only, never fall back to 1.5.
    eligible = [k for k in LINES[1:] if result[k]['low'] >= .65 and result[k]['spread'] <= .10]
    return dict(lines=result, research_candidate=eligible[-1] if eligible else 'RİSKLİ', research_only=True,promotion_allowed=False)

def consensus_research(rows,home,away,cutoff,**kwargs):
    base = distribution_research(rows,home,away,cutoff,**kwargs)
    return dict(research_only=True,promotion_allowed=False,distribution=base,consensus=consensus(base['models']) if base['models'] is not None else None)
