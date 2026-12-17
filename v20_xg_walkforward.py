"""Offline chronological evaluation; verified final regulation scores required.
No tuning, publishing or lock mutation. Date-only history excludes same-day data.
"""
from datetime import date
from math import fsum
from v20_xg_features import HistoryIndex, valid_id
from v20_xg_consensus import consensus_research, LINES, MODELS


def evaluate(rows, fixtures, **kwargs):
    rows = list(rows)
    index = HistoryIndex(rows)
    fixtures = list(fixtures)
    seen = set()
    for f in fixtures:
        mid, h, a, d = (f[k] for k in ('match_id','home_id','away_id','date'))
        if not all(map(valid_id,(mid,h,a))) or mid in seen or h == a or type(d) is not date:
            raise ValueError('invalid fixture identity')
        seen.add(mid)
        if f.get('final_verified') is not True or any(type(f.get(k)) is not int or f[k]<0 for k in ('home_goals','away_goals')):
            raise ValueError('verified regulation score required')
        for r in index.by_match.get(mid,()):
            if r['date'] != d or r['team_id'] != (h if r['venue']=='home' else a):
                raise ValueError('fixture/history mismatch')
    scores = {m:{k:[] for k in LINES} for m in sorted(MODELS | {'median'})}
    picks = {k:[0,0] for k in LINES[1:]}
    evaluated = skipped = risky = 0
    for f in sorted(fixtures,key=lambda f:(f['date'],f['match_id'])):
        history = [r for r in rows if r['date'] < f['date'] and r['match_id'] != f['match_id']]
        result = consensus_research(history,f['home_id'],f['away_id'],f['date'],**kwargs)
        c = result['consensus']
        if c is None:
            skipped += 1
            continue
        evaluated += 1
        total = f['home_goals'] + f['away_goals']
        models = dict(result['distribution']['models'],median={k:c['lines'][k]['median'] for k in LINES})
        for m, probabilities in models.items():
            for k,p in probabilities.items():
                scores[m][k].append((p,int(total>float(k))))
        pick = c['research_candidate']
        if pick == 'RİSKLİ': risky += 1
        else:
            picks[pick][0] += 1
            picks[pick][1] += int(total>float(pick))
    def metric(pairs):
        n=len(pairs)
        return dict(n=n,brier=fsum((p-y)**2 for p,y in pairs)/n if n else None,
                    mean_probability=fsum(p for p,y in pairs)/n if n else None,
                    observed_rate=fsum(y for p,y in pairs)/n if n else None)
    return dict(research_only=True,promotion_allowed=False,total=len(fixtures),evaluated=evaluated,
                skipped=skipped,risky=risky,metrics={m:{k:metric(v) for k,v in lines.items()} for m,lines in scores.items()},
                candidates={k:dict(n=n,hits=w,hit_rate=w/n if n else None) for k,(n,w) in picks.items()})
