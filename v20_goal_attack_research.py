"""Goal-only walk-forward attack/defence challenger. No production writes."""
from collections import defaultdict, deque
from itertools import groupby
from math import exp, sqrt, isfinite, fsum
from olympus_lab.config import GOAL_LINES
from olympus_lab.history_bridge import identity


def probabilities(rate):
    """Poisson survival probabilities; avoid cancellation in rare goal tails."""
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not isfinite(rate) or rate < 0 or rate > 200:
        raise ValueError('invalid total goal expectation')
    term = exp(-rate)
    terms = [term]
    for k in range(1, 7):
        term *= rate / k
        terms.append(term)
    out = []
    for k in range(1, 7):
        cdf = fsum(terms[:k+1])
        if cdf < .5:
            out.append(1-cdf)
            continue
        # Direct upper-tail sum, including goals beyond 7.
        n = k+1
        t = terms[k]*rate/n
        tail = [t]
        while t > 0:
            n += 1
            t *= rate/n
            tail.append(t)
            if n > rate and t <= fsum(tail)*1e-16:
                break
        out.append(min(1., fsum(tail)))
    return out


def evaluate(history):
    leagues = defaultdict(lambda: [0, 0, 0])
    teams = defaultdict(lambda: deque(maxlen=15))
    results = defaultdict(lambda: [0, 0., 0, 0])
    skipped = 0
    seen = set()
    rows = []
    for r in history:
        key = (r['league'], r['date'], identity(r['league'], r['home']), identity(r['league'], r['away']))
        if key in seen:
            raise ValueError('duplicate match')
        seen.add(key)
        rows.append((key, r))
    for day, batch in groupby(sorted(rows, key=lambda pair: pair[0][1]), key=lambda pair: pair[0][1]):
        batch = list(batch)
        for (league, _, home, away), r in batch:
            n, hg, ag = leagues[league]
            h, a = teams[league, home, 'H'], teams[league, away, 'A']
            if n < 30 or min(len(h), len(a)) < 5:
                skipped += 1
                continue
            lh, la = max(.05, hg/n), max(.05, ag/n)
            def rate(sample, index, prior):
                return (sum(x[index] for x in sample)+5*prior)/(len(sample)+5)
            ha, hd = rate(h, 0, lh), rate(h, 1, la)
            aa, ad = rate(a, 0, la), rate(a, 1, lh)
            models = {'GEOMETRIC':sqrt(ha*ad)+sqrt(aa*hd), 'MULTIPLICATIVE':ha*ad/lh+aa*hd/la}
            actual = r['home_goals']+r['away_goals']
            for model, mu in models.items():
                for line, p in zip(GOAL_LINES, probabilities(mu)):
                    s = results[model,line]; y = actual > line
                    s[0] += 1; s[1] += (p-y)**2
                    if p >= .65:
                        s[2] += 1; s[3] += y
        # Only earlier calendar days enter any prediction.
        for (league, _, home, away), r in batch:
            h, a = r['home_goals'], r['away_goals']
            leagues[league][0] += 1; leagues[league][1] += h; leagues[league][2] += a
            teams[league,home,'H'].append((h,a)); teams[league,away,'A'].append((a,h))
    return {'research_only':True,'skipped':skipped,'models':{model:{str(line):{'n':s[0],'brier':s[1]/s[0],'qualified':s[2],'correct':s[3]} for (m,line),s in results.items() if m==model} for model in ('GEOMETRIC','MULTIPLICATIVE')}}
