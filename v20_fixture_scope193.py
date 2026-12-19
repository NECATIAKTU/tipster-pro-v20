"""Isolate exactly two confirmed unavailable fixture endpoints, never fake empty coverage."""
from v20_hades_routes192 import fixture_routes192

HELD = {'ger.3','pol.1'}
ERROR = 'HTTP Error 400: Bad Request'


def partition(report):
    requested=fixture_routes192()
    groups=report['leagues']
    if tuple(r['league'] for r in groups)!=requested:
        raise ValueError('Incomplete or different all-owner fixture scope')
    good=[];held={}
    for row in groups:
        l=row['league']
        if row['status']=='REVIEW_REQUIRED':good.append(row)
        elif l in HELD and row.get('error')==ERROR and row.get('fixtures')==[]:
            held[l]='HTTP_400'
        else:
            raise ValueError(
                f"Fixture verification failed: {l}, "
                f"status={row.get('status')}, "
                f"error={row.get('error')}"
            )
    proof=dict(requested=list(requested),verified=[r['league'] for r in good],held=held)
    validate_scope(proof)
    return dict(report,leagues=good),proof


def validate_scope(proof):
    if set(proof)!= {'requested','verified','held'} or tuple(proof['requested'])!=fixture_routes192():
        raise ValueError('Invalid all-owner fixture coverage')
    held=proof['held']
    if not isinstance(held,dict) or any(l not in HELD or v!='HTTP_400' for l,v in held.items()):
        raise ValueError('Unapproved fixture route exclusion')
    if proof['verified']!=[l for l in proof['requested'] if l not in held]:
        raise ValueError('Verified fixture coverage mismatch')
    return proof
