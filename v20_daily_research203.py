import re
from v20_fixture_bindings185 import candidate_rows, evidence_for
from v20_goal_choice import choose
from v20_ingest_commit import payload_hash
from v20_kabul import utc
from v20_results184 import validate_bindings

def build_daily(receipt, report, now):
    checked = utc(report['checked_at'])
    if (report.get('receipt_sha256') != receipt['sha256']
            or report.get('production') is not False
            or report.get('publication_blocked') is not True
            or report.get('rehearsal') is not True
            or report.get('locked') is not False
            or not utc(receipt['output']['as_of']) <= checked <= now):
        raise ValueError('Invalid fixture research evidence')

    records = report['binding_evidence']
    bindings = {b['match_id']: b for b in records}

    if len(bindings) != len(records) or len(bindings) != report['confirmed_fixture_count']:
        raise ValueError('Binding count mismatch')

    validate_bindings({
        'schema_version': 1,
        'bindings': bindings
    })

    candidates, _ = candidate_rows(
        receipt, evidence_for(receipt), checked
    )

    rows = []
    seen = set()

    for mid, src, fixture, picks in candidates:
        if mid not in bindings:
            continue

        b = bindings[mid]

        if (b['receipt_sha256'] != receipt['sha256']
                or b['source_identity_sha256'] != payload_hash(src)
                or b['event_id'] != src['event_id']
                or b['league'] != fixture['lig']
                or b['home'] != fixture['ev']
                or b['away'] != fixture['dep']
                or b['home_team_id'] != src['home_team_id']
                or b['away_team_id'] != src['away_team_id']
                or utc(b['kickoff']) != utc(fixture['tarih'])
                or not utc(b['bound_at']) <= checked < utc(b['kickoff'])
                or not re.fullmatch(r'[0-9a-f]{64}', b['binding_sha256'])):
            raise ValueError('Binding evidence mismatch')

        seen.add(mid)

        if utc(fixture['tarih']) <= now:
            continue

        for p in picks:
            rows.append(dict(
                engine=p['engine'],
                id=src['event_id'],
                league=fixture['lig'],
                home=fixture['ev'],
                away=fixture['dep'],
                kickoff=fixture['tarih'],
                market=choose(p['probabilities'])
            ))

    if seen != set(bindings):
        raise ValueError('Unmatched fixture binding')

    return dict(
        schema=203,
        production=False,
        publication_blocked=True,
        locked=False,
        as_of=receipt['output']['as_of'],
        rows=rows
    )
