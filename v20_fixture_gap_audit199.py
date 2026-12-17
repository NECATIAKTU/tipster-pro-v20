"""Read-only fixture gap inventory; never promotes predictions or changes routing."""
import json
from pathlib import Path
from collections import Counter


def audit(fixtures, receipt):
    rows = receipt['output']['rows']
    indexed = {}
    for row in rows:
        key = (row['fixture']['lig'], str(row['id']))
        if key in indexed:
            raise ValueError('Duplicate receipt fixture: '+str(key))
        indexed[key] = row
    seen = set()
    gaps = []
    held = []
    counts = Counter()
    for league in fixtures['leagues']:
        if league['status'] != 'REVIEW_REQUIRED':
            held.append({'league': league['league'], 'error': league.get('error')})
        for match in league['fixtures']:
            key = (league['league'], str(match['event_id']))
            if key in seen:
                raise ValueError('Duplicate source fixture: '+str(key))
            seen.add(key)
            row = indexed.get(key)
            status = 'unmatched' if row is None else 'no_output' if not row['predictions'] else 'has_output'
            counts[status] += 1
            if status != 'has_output':
                gaps.append({**match, 'status': status, 'publish': False})
    if indexed.keys() - seen:
        raise ValueError('Receipt contains fixtures outside source scope')
    return {'production': False, 'publication_blocked': True, 'source_checked_at': fixtures['checked_at'], 'counts': dict(counts), 'held': held, 'gaps': gaps}


if __name__ == '__main__':
    base = Path(__file__).parent / 'v20_data/rehearsal194'
    print(json.dumps(audit(json.loads((base/'fixtures_1.json').read_text()), json.loads((base/'receipt.json').read_text())), ensure_ascii=False, indent=2))
