"""Research-only matched evaluation of locked Olympus forecasts."""
from collections import defaultdict, Counter
from datetime import datetime
from statistics import mean
from olympus_lab.config import ENGINES, GOAL_LINES
from v20_olympus_stage8_audit import vector


def instant(value):
    try:
        d = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return d if d.utcoffset() is not None else None
    except (AttributeError, ValueError, TypeError, OverflowError):
        return None


def audit_locked(rows):
    groups = defaultdict(dict)
    seen = set()
    conflicts = set()
    excluded = Counter()
    for r in rows:
        if not isinstance(r, dict) or r.get('engine') not in ENGINES or not isinstance(r.get('match_id'), str) or not r['match_id'].strip():
            excluded['invalid_identity'] += 1
            continue
        mid, engine = r['match_id'], r['engine']
        key = (mid, engine)
        if key in seen:
            conflicts.add(mid)
            excluded['duplicate'] += 1
            continue
        seen.add(key)
        if r.get('status') != 'TAMAMLANDI':
            excluded['not_completed'] += 1
            continue
        locked, kickoff = instant(r.get('locked_at')), instant(r.get('kickoff'))
        if locked is None or kickoff is None or locked >= kickoff:
            excluded['invalid_lock_time'] += 1
            continue
        actual = r.get('actual_score')
        v = vector(r)
        if not isinstance(actual, (list, tuple)) or len(actual) != 2 or any(type(x) is not int or x < 0 for x in actual) or v is None:
            excluded['invalid_result_or_probability'] += 1
            continue
        groups[mid][engine] = (tuple(actual), kickoff, v, r.get("score"))
    common = []
    for mid, g in groups.items():
        if mid in conflicts or len(g) != len(ENGINES):
            excluded['incomplete_or_duplicate_match'] += 1
        elif len({(v[0], v[1]) for v in g.values()}) != 1:
            excluded['conflicting_result_or_kickoff'] += 1
        else:
            common.append(g)
    scores = {}
    for e in ENGINES:
        scores[e] = {str(line): mean((g[e][2][i] - int(sum(g[e][0]) > line)) ** 2 for g in common) if common else None for i,line in enumerate(GOAL_LINES)}
    score_metrics = {}
    for e in ENGINES:
        valid = []
        for g in common:
            actual, _, _, predicted = g[e]
            if isinstance(predicted, (list, tuple)) and len(predicted) == 2 and all(type(x) is int and x >= 0 for x in predicted):
                valid.append((actual, tuple(predicted)))
        correct = sum(a == p for a, p in valid)
        score_metrics[e] = {'evaluated': len(valid), 'missing_or_invalid': len(common) - len(valid),
                            'correct': correct, 'incorrect': len(valid) - correct,
                            'accuracy': correct / len(valid) if valid else None,
                            'total_goals_mae': mean(abs(sum(a) - sum(p)) for a, p in valid) if valid else None}
    return {'score_metrics_by_engine': score_metrics, 'research_only': True, 'production_gate': False, 'common_matches': len(common), 'excluded': dict(excluded), 'brier_by_engine': scores}
