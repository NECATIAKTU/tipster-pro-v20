"""Read-only recovery from the V20 validated bank, scoped to identical leagues.
Existing LAB records and locked predictions are never rewritten.
"""
from collections import defaultdict, Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from v20_kabul import normalize, utc, read
from v20_dvm_gate import blocked_keys, is_blocked
from mersin_lab.team_keys import team_key


def merge_history(local, central, blocked=(), now=None):
    now = now or datetime.now(timezone.utc)
    blocked = set(blocked)
    local = list(local)
    report = Counter()
    by_league = Counter()
    known = defaultdict(list)
    candidates = defaultdict(list)
    def signature(r):
        return (r['lig'], utc(r['tarih']).date(), team_key(r['lig'], r['ev']), team_key(r['lig'], r['dep']))
    for raw in local:
        try:
            r = normalize(raw, 'LAB')
            known[signature(r)].append(r)
        except (ValueError, TypeError, KeyError, AttributeError):
            report['invalid_local'] += 1
    for raw in central:
        try:
            sources = raw.get('kaynaklar', [])
            if not isinstance(sources, list) or not sources or not set(sources) <= {'DVM','MERSIN','V18_ESPN'}:
                raise ValueError('unapproved snapshot provenance')
            r = normalize(raw, 'V20_SHARED')
            # Check provider identity before normalization discards it, and
            # check both original and canonical team names.
            ident = raw.get('id') or raw.get('event_id')
            if utc(r['tarih']) >= now or is_blocked(ident, raw, blocked) or is_blocked(ident, r, blocked):
                raise ValueError('future or quarantined')
            sig = signature(r)
            if sig[2] == sig[3]: raise ValueError('same team')
            candidates[sig].append(r)
        except (ValueError, TypeError, KeyError, AttributeError):
            report['rejected'] += 1
    additions = []
    for sig, rows in sorted(candidates.items()):
        versions = {(r['tarih'],r['ev_gol'],r['dep_gol']) for r in rows + known[sig]}
        if len(versions) != 1:
            report['conflict'] += 1
            continue
        if sig in known and known[sig]:
            report['duplicate'] += 1
            continue
        r = dict(rows[0]); r['id'] = 'v20-shared:' + sha256(repr(sig).encode()).hexdigest()
        additions.append(r); by_league[r['lig']] += 1
    return list(local) + additions, dict(report, added=len(additions), by_league=dict(sorted(by_league.items())))


def recover(local):
    local = list(local)
    try:
        return merge_history(local, read('v20_data/history.json'), blocked_keys(read('dunya_veri_merkezi/veri_bankasi.json')))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        # Optional recovery failure never stops the existing LAB input.
        return list(local), {'added': 0, 'status': 'BASE_ONLY', 'error': str(exc)}
