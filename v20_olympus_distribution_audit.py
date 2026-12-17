"""Read-only consistency checks for archived Olympus score distributions."""
from collections import Counter
from math import fsum, isfinite
from olympus_lab.config import ENGINES, GOAL_LINES
from v20_olympus_stage8_audit import vector


def inspect_prediction(row, tolerance=1e-6):
    if not isinstance(row, dict):
        return ['invalid_record']
    flags = []
    dist = row.get('distribution')
    if not isinstance(dist, list) or not dist:
        return ['missing_distribution']
    cells = {}
    for cell in dist:
        if not isinstance(cell, (list, tuple)) or len(cell) != 3:
            return ['invalid_cell']
        h, a, p = cell
        if type(h) is not int or type(a) is not int or min(h,a)<0 or type(p) not in (int,float) or not 0 <= p <= 1:
            return ['invalid_cell']
        if (h,a) in cells:
            return ['duplicate_score_cell']
        cells[h,a] = p
    if abs(fsum(cells.values())-1)>tolerance:
        flags.append('distribution_mass')
    probs = vector(row)
    if probs is None:
        flags.append('invalid_goal_probabilities')
    elif any(abs(fsum(p for (h,a),p in cells.items() if h+a>line)-v)>tolerance for line,v in zip(GOAL_LINES,probs)):
        flags.append('goal_probability_mismatch')
    score = row.get('score')
    if not isinstance(score,(tuple,list)) or len(score)!=2 or any(type(n) is not int or n<0 for n in score) or tuple(score) not in cells:
        flags.append('invalid_score')
    else:
        p = row.get('score_probability')
        if type(p) not in (int,float) or not 0<=p<=1 or abs(p-cells[tuple(score)])>tolerance:
            flags.append('score_probability_mismatch')
    return flags


def audit_distributions(rows):
    counts = {engine:Counter() for engine in ENGINES}
    seen=set(); duplicates=0; invalid=0
    for row in rows:
        if not isinstance(row,dict) or row.get('engine') not in ENGINES or not isinstance(row.get('match_id'),str) or not row['match_id'].strip():
            invalid+=1; continue
        key=(row['engine'],row['match_id'])
        if key in seen:
            duplicates+=1; continue
        seen.add(key)
        c=counts[key[0]]; c['records']+=1
        flags=inspect_prediction(row)
        c['flagged' if flags else 'consistent']+=1
        c.update(flags)
    return {'research_only':True,'production_gate':False,'duplicate_records':duplicates,'invalid_records':invalid,'engines':{k:dict(v) for k,v in counts.items()}}
