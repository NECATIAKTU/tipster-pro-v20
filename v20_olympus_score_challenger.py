"""Research-only score alternatives; never changes locked picks or probabilities."""
from collections import Counter, defaultdict
from math import fsum
from olympus_lab.config import ENGINES
from v20_olympus_distribution_audit import inspect_prediction
from v20_olympus_locked_audit import instant


def candidates(row):
    if inspect_prediction(row):
        raise ValueError('Invalid distribution')
    cells = {(h,a):p for h,a,p in row['distribution']}
    totals = defaultdict(list)
    for (h,a),p in cells.items():
        totals[h+a].append(p)
    masses = {n:fsum(ps) for n,ps in totals.items()}
    total = max(masses, key=lambda n:(masses[n],-n))
    score = max((s for s in cells if sum(s)==total), key=lambda s:(cells[s],-s[0]))
    mode = max(cells,key=lambda s:(cells[s],-sum(s),-s[0]))
    return {'locked':tuple(row['score']), 'joint_mode':mode,'total_mode':score}


def audit(rows):
    grouped = defaultdict(list)
    for r in rows:
        if isinstance(r,dict) and r.get('engine') in ENGINES and isinstance(r.get('match_id'),str) and r['match_id'].strip():
            grouped[r['engine'],r['match_id']].append(r)
    report = {e:{m:Counter() for m in ('locked','joint_mode','total_mode')} for e in ENGINES}
    excluded=Counter()
    for (e,_), rs in grouped.items():
        if len(rs)!=1:
            excluded['duplicate']+=1; continue
        r=rs[0]
        lock,kick=instant(r.get('locked_at')),instant(r.get('kickoff'))
        if lock is None or kick is None or lock>=kick:
            excluded['invalid_lock']+=1; continue
        try: cs=candidates(r)
        except (ValueError,TypeError,KeyError):
            excluded['invalid_distribution']+=1; continue
        actual=r.get('actual_score')
        settled=r.get('status')=='TAMAMLANDI' and isinstance(actual,(list,tuple)) and len(actual)==2 and all(type(x) is int and x>=0 for x in actual)
        for m,s in cs.items():
            c=report[e][m]; c['count']+=1; c['one_one']+=int(s==(1,1)); c['three_plus']+=int(sum(s)>=3)
            if settled:
                c['settled']+=1; c['correct']+=int(s==tuple(actual)); c['total_absolute_error']+=abs(sum(s)-sum(actual))
    return {'research_only':True,'production_gate':False,'excluded':dict(excluded),'engines':{e:{m:dict(c) for m,c in methods.items()} for e,methods in report.items()}}
