"""Connect validated offline motor receipts to an in-memory lock rehearsal only."""
from collections import Counter
from v20_current_execution import validate_receipt
from v20_kabul import lock, utc


def collect_candidates(receipt, now):
    validate_receipt(receipt)
    output = receipt['output']
    if now.tzinfo is None or now.utcoffset() is None or now < utc(output['as_of']):
        raise ValueError('Invalid rehearsal time')
    ledger = {}; skipped = Counter(); counts = Counter()
    for row in output['rows']:
        kickoff = row['fixture']['tarih']
        for engine, prediction in row['predictions'].items():
            if utc(kickoff) <= now:
                skipped['expired'] += 1
                continue
            if prediction.get('scope') == 'league_only' or prediction.get('team_history_insufficient'):
                skipped['insufficient_team_history'] += 1
                continue
            try:
                lock(ledger, engine, row['id'], kickoff, prediction['probabilities'], now)
            except (ValueError, KeyError, TypeError):
                skipped['invalid_prediction'] += 1
                continue
            counts[engine] += 1
    return ledger, dict(production=False, publication_blocked=True, locked=False,
                rehearsal=True, as_of=now.isoformat(), counts=dict(counts),
                skipped=dict(skipped), candidate_count=len(ledger))


def preview(receipt, now):
    return collect_candidates(receipt, now)[1]
