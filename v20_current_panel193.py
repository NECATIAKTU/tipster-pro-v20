"""Project a recomputed all-owner receipt into a small, read-only mobile feed."""
from collections import Counter
from datetime import timedelta
from math import isfinite

from motor_ulke_filtresi import DAGILIM, sahip
from v20_current_execution import validate_receipt
from v20_ingest_commit import payload_hash
from v20_kabul import utc
from v20_fixture_scope193 import validate_scope

FILE = 'current_panel193.json'
LINES = ('1.5','2.5','3.5','4.5','5.5','6.5')


def build_panel(receipt, evidence):
    """Do not manufacture picks, results, scores, or publish permissions."""
    validate_receipt(receipt)
    output = receipt['output']
    meta = output['current_input']
    core = {k:v for k,v in output.items() if k != 'current_input'}
    if evidence != dict(receipt_sha256=receipt['sha256'],
                        calculation_sha256=payload_hash(core),
                        production=False,publication_blocked=True):
        raise ValueError('Current panel requires exact independent calculation evidence')
    feed = meta.get('daily_feed190',{})
    if feed.get('scope_version') != 192 or output['window'] != 180:
        raise ValueError('Current panel requires all-owner 192 feed')
    coverage=validate_scope(meta.get('fixture_coverage193',{}))
    recheck = meta.get('fixture_recheck') or {}
    counts = recheck.get('counts',{})
    if any(counts.get(k) != 0 for k in ('changed','missing','expired','new')):
        raise ValueError('Fresh fixture recheck required')
    as_of = utc(output['as_of'])
    rows=[]; totals=Counter()
    for r in output['rows']:
        f = r['fixture']
        owner = sahip(f['lig'])
        source = meta['fixture_identities'][r['id']]
        if owner is None or f['lig'] not in coverage['verified'] or utc(f['tarih']) <= as_of:
            raise ValueError('Unknown owner or expired current fixture')
        predictions={}
        for motor,p in r['predictions'].items():
            if motor in DAGILIM and motor != owner:
                raise ValueError('Outside country output')
            v=p['probabilities']
            if p['publish'] is not False or set(v)!=set(LINES):
                raise ValueError('Invalid research probability contract')
            nums=[v[k] for k in LINES]
            if any(type(n) not in (int,float) or not isfinite(n) or not 0<=n<=100 for n in nums) or any(a+1e-7<b for a,b in zip(nums,nums[1:])):
                raise ValueError('Invalid goal probabilities')
            predictions[motor]=dict(probabilities={k:v[k] for k in LINES},publish=False)
            totals[motor]+=1
        rows.append(dict(id=r['id'],fixture=f,owner=owner,
                         source_identity={k:source[k] for k in ('event_id','home_team_id','away_team_id')},
                         predictions=predictions))
    if dict(totals)!=output['counts']:
        raise ValueError('Motor output count mismatch')
    return dict(schema=193,mode='current_offline_research',production=False,
                publication_blocked=True,live_verified=False,
                as_of=output['as_of'],valid_until=(as_of+timedelta(hours=24)).isoformat(),
                receipt_sha256=receipt['sha256'],calculation_sha256=evidence['calculation_sha256'],
                scope_version=192,daily_route_count=feed['league_count'],
                fixture_coverage=coverage,fixture_count=len(rows),counts=dict(totals),rows=rows)
