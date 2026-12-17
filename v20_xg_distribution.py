"""Shadow-only total-goal distribution sensitivity; not calibrated forecasts."""
from math import exp, expm1, log1p, isfinite
from v20_xg_matchup import matchup


def tails(mu, dispersion=None):
    if isinstance(mu, bool) or not isinstance(mu, (int,float)) or not isfinite(mu) or not 0 <= mu <= 30:
        raise ValueError('invalid mean')
    if dispersion is not None and (isinstance(dispersion,bool) or not isinstance(dispersion,(int,float)) or not isfinite(dispersion) or not 0.1 <= dispersion <= 100):
        raise ValueError('invalid dispersion')
    if dispersion is None:
        p = exp(-mu)
        ratio = lambda k: mu/k
    else:
        r = dispersion
        p = exp(-r*log1p(mu/r))
        ratio = lambda k: (r+k-1)/k * mu/(r+mu)
    cdf = p
    out = {}
    for k in range(1,7):
        p *= ratio(k)
        cdf += p
        out[str(k+0.5)] = max(0., min(1., 1-cdf))
    return out


def distribution_research(rows, home, away, cutoff, **kwargs):
    base = matchup(rows,home,away,cutoff,**kwargs)
    result = dict(research_only=True,promotion_allowed=False,matchup=base,models=None,spread=None)
    if base['diagnostics'] is None:
        return result
    mu = base['diagnostics']['total_pressure']
    models = {'poisson':tails(mu), 'nb_2':tails(mu,2), 'nb_5':tails(mu,5), 'nb_10':tails(mu,10)}
    result['models'] = models
    result['spread'] = {k:max(m[k] for m in models.values())-min(m[k] for m in models.values()) for k in models['poisson']}
    return result
