"""Independent locked-pick audit. Never reconstruct a pick from probabilities."""
from collections import Counter, defaultdict
from v20_olympus_locked_audit import instant
from v20_mersin_archive_audit import ENGINES, LINES
from mersin_lab.motor_ulke_filtresi import izin_var


def audit(predictions, history, now):
    cutoff = instant(now)
    if cutoff is None:
        raise ValueError('invalid cutoff')
    scores = defaultdict(list)
    for r in history:
        if isinstance(r, dict):
            scores[(r.get('lig'), str(r.get('id')))].append(r)
    ids = Counter((r.get('lig'), r.get('id')) for r in predictions if isinstance(r, dict))
    report = {e: Counter() for e in ENGINES}
    for r in predictions:
        if not isinstance(r, dict):
            continue
        league, mid = r.get('lig'), r.get('id')
        if not isinstance(league, str) or not isinstance(mid, str) or not mid.startswith(league+'|'):
            continue
        motors = r.get('motorlar')
        if not isinstance(motors, dict):
            continue
        for e in ENGINES:
            v = motors.get(e)
            if not isinstance(v, dict):
                continue
            c = report[e]
            c['records'] += 1
            if not izin_var(e, league):
                c['unauthorized'] += 1; continue
            k,l,a = (instant(r.get(x)) for x in ('tarih','kilit_zamani','hesaplama_zamani'))
            if ids[(league,mid)] != 1 or not all((k,l,a)) or not a <= l < k or l > cutoff:
                c['invalid_lock'] += 1; continue
            pick = v.get('kilitli_secim')
            if pick not in LINES[1:]:
                c['no_explicit_locked_pick'] += 1; continue
            p = v.get(pick)
            if type(p) not in (int,float) or not 65 <= p <= 100:
                c['invalid_pick'] += 1; continue
            found = scores[(league,mid.split('|',1)[1])]
            if k >= cutoff or not found:
                c['pending'] += 1; continue
            if len(found) != 1:
                c['ambiguous_result'] += 1; continue
            h=found[0]; g=(h.get('ev_gol'),h.get('dep_gol'))
            if instant(h.get('tarih')) != k or h.get('ev') != r.get('ev_sahibi') or h.get('dep') != r.get('deplasman') or any(type(x) is not int or x < 0 for x in g):
                c['result_mismatch'] += 1; continue
            c['correct' if sum(g)>float(pick) else 'incorrect'] += 1
    return {e:{**dict(c),'success':round(100*c['correct']/(c['correct']+c['incorrect']),2) if c['correct']+c['incorrect'] else None} for e,c in report.items()}
