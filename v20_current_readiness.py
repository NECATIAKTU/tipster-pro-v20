"""Diagnostic release blockers for the current receipt; never authorizes publication."""
from v20_current_execution import validate_receipt
from v20_kabul import utc


def assess_current(receipt, rehearsal, now):
    validate_receipt(receipt)
    output = receipt['output']
    if now < utc(output['as_of']):
        raise ValueError('Readiness time precedes calculation')
    if rehearsal.get('receipt_sha256') != receipt['sha256']:
        raise ValueError('Rehearsal receipt mismatch')
    if rehearsal.get('production') is not False or rehearsal.get('publication_blocked') is not True:
        raise ValueError('Unsafe rehearsal')
    from v20_lock_preview import preview
    rehearsal_time = utc(rehearsal['as_of'])
    if rehearsal_time > now:
        raise ValueError('Future rehearsal')
    expected = preview(receipt, rehearsal_time)
    for field in ('counts', 'skipped', 'candidate_count', 'locked', 'rehearsal'):
        if rehearsal.get(field) != expected[field]:
            raise ValueError('Rehearsal candidate mismatch: ' + field)
    current = preview(receipt, now)
    reasons = ['LIVE_PRODUCTION_NOT_IMPLEMENTED', 'LIVE_AUTHORIZATION_MISSING']
    evidence = rehearsal.get('independent_calculation')
    if evidence is None:
        reasons.append('INDEPENDENT_CALCULATION_MISSING')
    else:
        from v20_ingest_commit import payload_hash
        expected_evidence = dict(receipt_sha256=receipt['sha256'],
            calculation_sha256=payload_hash({k:v for k,v in output.items() if k != 'current_input'}),
            production=False, publication_blocked=True)
        if evidence != expected_evidence:
            raise ValueError('Independent calculation evidence mismatch')
    recheck = output['current_input'].get('fixture_recheck')
    if not recheck:
        reasons.append('FIXTURE_RECHECK_MISSING')
    elif any(recheck['counts'].get(k) != 0 for k in ('changed','missing','expired','new')):
        reasons.append('FIXTURE_RECHECK_UNSTABLE')
    if not output['rows']:
        reasons.append('NO_MATCHED_FIXTURES')
    if current['candidate_count'] != expected['candidate_count']:
        reasons.append('LOCK_CANDIDATES_EXPIRED')
    if not current['candidate_count']:
        reasons.append('NO_LOCK_CANDIDATES')
    if rehearsal.get('durable_rehearsal') is not True or rehearsal.get('persisted_in_temporary_workspace') != rehearsal.get('candidate_count') or rehearsal.get('retry_added') != 0:
        reasons.append('DURABLE_REHEARSAL_INCOMPLETE')
    return dict(status='BLOCKED', production=False, publication_blocked=True,
                checked_at=now.isoformat(), current_candidate_count=current['candidate_count'], receipt_sha256=receipt['sha256'], reasons=reasons)
