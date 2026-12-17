"""Read-only audit of arena records, separated by publication eligibility."""
from collections import Counter
from olympus_lab.config import ENGINES, GOAL_LINES
from motor_ulke_filtresi import izin_var
from v20_olympus_stage8_audit import vector
from v20_olympus_locked_audit import instant


def audit(rows):
    rows = list(rows)
    ids = Counter(r['match_id'] for r in rows if isinstance(r, dict) and isinstance(r.get('match_id'), str) and r['match_id'].strip())
    counts = {e: Counter() for e in ENGINES}
    errors = Counter()
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get('match_id'), str) or not r['match_id'].strip() or not isinstance(r.get('engines'), dict):
            errors['invalid_row'] += 1
            continue
        if ids[r['match_id']] != 1:
            errors['duplicate_row'] += 1
            continue
        for e in ENGINES:
            c = counts[e]
            if not izin_var(e, r.get('league')):
                c['outside_publication_scope'] += int(e in r['engines'])
                continue
            c['eligible_matches'] += 1
            p = r['engines'].get(e)
            if vector(p) is None:
                c['missing_or_invalid'] += 1
                continue
            c['valid_vectors'] += 1
            locked, kickoff = instant(p.get('locked_at')), instant(r.get('kickoff'))
            if locked is None or kickoff is None or locked >= kickoff:
                c['invalid_lock'] += 1
                continue
            c['pre_match_vectors'] += 1
            if p.get('status') != 'TAMAMLANDI':
                c['unsettled'] += 1
                continue
            # Arena does not certify settlement timestamps or locked selected lines.
            c['completed_unverified'] += 1
    return {'research_only': True, 'production_gate': False, 'rows': len(rows), 'errors': dict(errors), 'engines': {e: dict(c) for e,c in counts.items()}}
