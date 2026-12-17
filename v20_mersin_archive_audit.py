"""Read-only Mersin probability audit; never a production gate."""
from collections import Counter, defaultdict
from math import isfinite
from statistics import mean
from v20_olympus_locked_audit import instant

ENGINES = ('PUSULA X', 'ATLAS X', 'TEMPO X', 'MATRIX X', 'MERSIN')
LINES = tuple(str(x + .5) for x in range(1, 7))

def audit(predictions, history):
    results = defaultdict(list)
    counts = Counter()
    for r in history:
        if isinstance(r, dict) and isinstance(r.get('lig'), str) and isinstance(r.get('id'), str):
            results[(r['lig'], r['id'])].append(r)
    ids = Counter(r.get('id') for r in predictions if isinstance(r, dict) and isinstance(r.get('id'), str))
    samples = {e: [] for e in ENGINES}
    common = []
    for r in predictions:
        if not isinstance(r, dict) or not isinstance(r.get('id'), str) or not isinstance(r.get('lig'), str):
            counts['invalid_identity'] += 1; continue
        mid, league = r['id'], r['lig']
        if ids[mid] != 1 or not mid.startswith(league + '|'):
            counts['invalid_or_duplicate_identity'] += 1; continue
        kickoff, lock, calc = (instant(r.get(k)) for k in ('tarih','kilit_zamani','hesaplama_zamani'))
        if not all((kickoff, lock, calc)) or not calc <= lock < kickoff:
            counts['invalid_lock'] += 1; continue
        found = results[(league, mid.split('|',1)[1])]
        if len(found) != 1:
            counts['missing_or_ambiguous_result'] += 1; continue
        h = found[0]; goals = (h.get('ev_gol'), h.get('dep_gol'))
        if instant(h.get('tarih')) != kickoff or h.get('ev') != r.get('ev_sahibi') or h.get('dep') != r.get('deplasman') or any(type(g) is not int or g < 0 for g in goals):
            counts['result_mismatch'] += 1; continue
        counts['matched'] += 1
        motors = r.get('motorlar'); valid = {}
        for e in ENGINES:
            v = motors.get(e) if isinstance(motors, dict) else None
            if not isinstance(v, dict): continue
            p = [v.get(k) for k in LINES]
            if any(type(x) not in (int,float) or not 0 <= x <= 100 for x in p) or any(a < b for a,b in zip(p,p[1:])): continue
            valid[e] = tuple(x/100 for x in p)
            samples[e].append((sum(goals), valid[e]))
        if len(valid) == len(ENGINES): common.append((sum(goals),valid))
    def metrics(rows):
        return {'n':len(rows),'brier':{k:mean((p[i] - (g > float(k)))**2 for g,p in rows) if rows else None for i,k in enumerate(LINES)}}
    return {'research_only':True,'production_gate':False,'counts':dict(counts),'common_matches':len(common),'individual':{e:metrics(samples[e]) for e in ENGINES},'common':{e:metrics([(g,v[e]) for g,v in common]) for e in ENGINES}}
