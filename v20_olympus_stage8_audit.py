"""Read-only pairwise Olympus audit; never used as a production gate."""
from itertools import combinations
from statistics import mean
from olympus_lab.config import ENGINES, GOAL_LINES


def vector(p):
    try:
        values = tuple(p['probabilities'][str(k)] for k in GOAL_LINES)
        if all(type(v) in (int,float) and 0 <= v <= 1 for v in values) and all(a >= b for a,b in zip(values,values[1:])):
            return values
    except (KeyError, TypeError):
        pass
    return None


def audit(rows):
    pairs = list(combinations(ENGINES,2))
    samples = {pair: [] for pair in pairs}
    seen = set(); duplicates = 0; invalid = 0
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('match_id'),str) or not row['match_id'].strip() or not isinstance(row.get('engines'),dict):
            invalid += 1; continue
        if row['match_id'] in seen:
            duplicates += 1; continue
        seen.add(row['match_id'])
        vectors = {n:vector(row['engines'].get(n)) for n in ENGINES}
        for a,b in pairs:
            if vectors[a] is not None and vectors[b] is not None:
                samples[a,b].append((vectors[a],vectors[b]))
    return {'research_only':True,'production_gate':False,'unique_matches':len(seen),'duplicate_rows':duplicates,'invalid_rows':invalid,
            'engine_roles':{n:('ensemble' if n=='CHAOS X' else 'base_model') for n in ENGINES},
            'pairs':[{'engines':[a,b],'matches':len(s),'identical_vectors':sum(x==y for x,y in s),
                      'mean_absolute_difference_pp':{str(k):100*mean(abs(x[i]-y[i]) for x,y in s) if s else None for i,k in enumerate(GOAL_LINES)}} for (a,b),s in samples.items()]}
