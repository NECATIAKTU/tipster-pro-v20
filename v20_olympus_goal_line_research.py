"""Compare goal-only selection policies on immutable pre-match archives.
Research only: does not modify picks, thresholds, or publication.
"""
from collections import Counter, defaultdict
from olympus_lab.config import ENGINES, GOAL_LINES
from v20_olympus_locked_audit import instant
from v20_olympus_stage8_audit import vector


def compare(rows, threshold=.65):
    if type(threshold) not in (int, float) or not 0 < threshold <= 1:
        raise ValueError('invalid threshold')
    grouped = defaultdict(list)
    for r in rows:
        if isinstance(r, dict) and r.get('engine') in ENGINES and isinstance(r.get('match_id'), str) and r['match_id'].strip():
            grouped[r['engine'], r['match_id']].append(r)
    out = {}
    for e in ENGINES:
        counts = Counter(); policies = {k: Counter() for k in ('MAX_PROBABILITY','HIGHEST_QUALIFIED')}
        for (engine, _), records in grouped.items():
            if engine != e: continue
            if len(records) != 1:
                counts['duplicate'] += 1; continue
            r = records[0]; v = vector(r)
            lock, kick = instant(r.get('locked_at')), instant(r.get('kickoff'))
            if v is None or lock is None or kick is None or lock >= kick:
                counts['invalid'] += 1; continue
            counts['valid'] += 1
            eligible = [(line,p) for line,p in zip(GOAL_LINES,v) if line >= 2.5 and p >= threshold]
            if not eligible:
                counts['no_qualified_line'] += 1; continue
            counts['qualified'] += 1
            a = max(eligible, key=lambda x:(x[1],x[0])); b = max(eligible)
            if a != b: counts['different_choice'] += 1
            actual = r.get('actual_score')
            settled = r.get('status') == 'TAMAMLANDI' and isinstance(actual,(list,tuple)) and len(actual)==2 and all(type(x) is int and x>=0 for x in actual)
            for name,(line,p) in zip(policies,(a,b)):
                stats=policies[name]; stats['line_'+str(line)] += 1
                if settled:
                    stats['evaluated'] += 1; stats['correct' if sum(actual)>line else 'wrong'] += 1
        out[e]={'coverage':dict(counts),'policies':{k:dict(v) for k,v in policies.items()}}
    return {'research_only':True,'production_gate':False,'threshold':threshold,'engines':out}
