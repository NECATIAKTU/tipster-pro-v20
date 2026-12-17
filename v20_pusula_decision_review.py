"""Shadow decision review. Never publishes or changes locks or model probabilities."""
from collections import defaultdict, Counter
from math import isfinite
from v20_kabul import utc, read, write, OUT
from v20_pusula_v3 import features, LINES
from v20_pusula_selection import select


def review(result):
    strict = select(result)  # preserves validation and original rule
    if result is None:
        return dict(strict=strict, candidate=None, score_warning=False, publish=False, locked=False)
    p = result['probabilities']
    score = result.get('experimental_score')
    eligible = [(l, x) for l, x in zip(LINES[1:], p[1:]) if x >= .65]
    line, probability = eligible[-1] if eligible else (None, None)
    return dict(strict=strict, candidate=None if line is None else dict(line=line, probability=probability),
                score_warning=line is not None and score is not None and sum(score) <= line,
                modal_score=list(score) if score is not None else None, publish=False, locked=False)


def compare(cases):
    groups=defaultdict(Counter)
    for league, p, s, goals in cases:
        r=review(dict(probabilities=p, experimental_score=s))
        for key in ('ALL',league):
            c=groups[key]; c['matches']+=1
            if r['candidate'] is None:
                c['below_threshold']+=1; continue
            line=r['candidate']['line']; good=int(goals>line)
            c['advisory_selected']+=1; c['advisory_hits']+=good
            if r['score_warning']:
                c['recovered']+=1; c['recovered_hits']+=good
            else:
                c['strict_selected']+=1; c['strict_hits']+=good
    keys=('matches','below_threshold','advisory_selected','advisory_hits','strict_selected','strict_hits','recovered','recovered_hits')
    return {k:{**{x:c[x] for x in keys},'strict_wrong':c['strict_selected']-c['strict_hits'],'advisory_wrong':c['advisory_selected']-c['advisory_hits'],'recovered_wrong':c['recovered']-c['recovered_hits']} for k,c in groups.items()}


def audit(history):
    groups=defaultdict(list); cases=[]
    for r in history: groups[r['lig']].append(r)
    for league, rows in groups.items():
        rows.sort(key=lambda r:utc(r['tarih']))
        for i,r in enumerate(rows):
            f=features(r, rows[:i],180)
            if f is not None:
                base, alt, scores,_=f
                cases.append((utc(r['tarih']),league,[.8*x+.2*y for x,y in zip(base,alt)],scores[.2],r['ev_gol']+r['dep_gol']))
    cases.sort(key=lambda x:x[0]); cutoff=cases[int(.7*len(cases))][0]
    return dict(cutoff=cutoff.isoformat(), development=compare([x[1:] for x in cases if x[0]<cutoff]), holdout=compare([x[1:] for x in cases if x[0]>=cutoff]), production=False, reused_archive=True)

if __name__=='__main__':
    report=audit(read('v20_data/history.json')); write(OUT/'stage7_pusula_decision_review.json',report); print(report['development']['ALL']); print(report['holdout']['ALL'])
