"""Read-only settlement chronology and coverage; never a production gate."""
from collections import Counter
from olympus_lab.config import ENGINES
from v20_olympus_locked_audit import instant, audit_locked


def audit_settlement(rows):
    counts = {e: Counter() for e in ENGINES}
    rows = list(rows)
    identities = Counter((r["match_id"], r["engine"]) for r in rows
                         if isinstance(r, dict) and isinstance(r.get("engine"), str)
                         and r["engine"] in ENGINES and isinstance(r.get("match_id"), str)
                         and r["match_id"].strip())
    conflicts = {mid for (mid, engine), count in identities.items() if count > 1}
    eligible = []
    invalid = 0
    for row in rows:
        if not isinstance(row, dict) or row.get('engine') not in ENGINES:
            invalid += 1
            continue
        c = counts[row['engine']]
        c['records'] += 1
        if row.get('status') != 'TAMAMLANDI':
            c['not_completed'] += 1
            continue
        c['completed'] += 1
        kickoff, settled = instant(row.get('kickoff')), instant(row.get('settled_at'))
        if kickoff is None or settled is None or settled <= kickoff:
            c['invalid_settlement_time'] += 1
            continue
        c['chronology_valid'] += 1
        mid = row.get('match_id')
        if isinstance(mid, str) and mid in conflicts:
            c['duplicate_match_excluded'] += 1
            continue
        eligible.append(row)
    return {'research_only': True, 'production_gate': False,
            'invalid_records': invalid, 'duplicate_match_ids': len(conflicts), 'by_engine': {e: dict(c) for e,c in counts.items()},
            'matched_audit': audit_locked(eligible)}
