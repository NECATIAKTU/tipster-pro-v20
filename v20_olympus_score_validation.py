"""Matched, chronological score research; no production changes."""
from collections import defaultdict, Counter
from math import fsum
from olympus_lab.config import ENGINES
from v20_olympus_score_challenger import candidates
from v20_olympus_locked_audit import instant


def evaluate(rows):
    groups = defaultdict(list)
    for r in rows:
        if isinstance(r, dict) and isinstance(r.get('match_id'), str) and r['match_id'].strip() and r.get('engine') in ENGINES:
            groups[r['match_id']].append(r)
    excluded = Counter()
    metrics = {e: defaultdict(Counter) for e in ENGINES}
    common = 0
    for rs in groups.values():
        if len(rs) != len(ENGINES) or {r['engine'] for r in rs} != set(ENGINES):
            excluded['incomplete_or_duplicate'] += 1; continue
        if any(r.get('status') != 'TAMAMLANDI' for r in rs):
            excluded['not_completed'] += 1; continue
        prepared = []
        for r in rs:
            lock, kick, end = (instant(r.get(k)) for k in ('locked_at','kickoff','settled_at'))
            actual = r.get('actual_score')
            if not (lock and kick and end and lock < kick < end and isinstance(actual,(list,tuple)) and len(actual)==2 and all(type(n) is int and n>=0 for n in actual)):
                break
            try:
                cs = candidates(r)
                cells = {(h,a):p for h,a,p in r['distribution']}
                # Median total minimizes expected absolute total-goal error.
                mass = defaultdict(list)
                for (h,a),p in cells.items(): mass[h+a].append(p)
                acc = 0
                for total in sorted(mass):
                    acc += fsum(mass[total])
                    if acc >= .5: break
                cs['total_median'] = max((s for s in cells if sum(s)==total),key=lambda s:(cells[s],-s[0]))
            except (ValueError, TypeError, KeyError):
                break
            prepared.append((r['engine'],kick,tuple(actual),cs))
        if len(prepared)!=len(ENGINES) or len({(p[1],p[2]) for p in prepared})!=1:
            excluded['invalid_or_conflicting_result'] += 1; continue
        common += 1
        for e,_,actual,cs in prepared:
            for name,s in cs.items():
                c=metrics[e][name]; c['count']+=1; c['correct']+=int(s==actual); c['total_absolute_error']+=abs(sum(s)-sum(actual)); c['one_one']+=int(s==(1,1))
    return {'research_only':True,'production_gate':False,'common_matches':common,'excluded':dict(excluded),'engines':{e:{n:dict(c) for n,c in m.items()} for e,m in metrics.items()}}
