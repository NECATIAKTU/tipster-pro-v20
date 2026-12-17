"""Explicit, existing-registry owner routes for the all-main-motor audit."""
from motor_ulke_filtresi import DAGILIM,sahip

REPRESENTATIVE={
    'PUSULA X':'eng.1','ATLAS X':'esp.1','TEMPO X':'ger.1',
    'MATRIX X':'ita.1','ASLAN':'tur.1','ZEUS X':'ned.2',
    'ATHENA X':'arg.1','APOLLO X':'jpn.1','ODIN X':'mex.1','HADES X':'col.1',
}
ADDITIONAL=('esp.1','jpn.1','mex.1','col.1','usa.1')
EXTRA_DAILY=('usa.1',)  # independently verified ODIN alternate fixture in 191

def validate_routes():
    if set(REPRESENTATIVE)!=set(DAGILIM) or len(set(REPRESENTATIVE.values()))!=len(DAGILIM) or any(sahip(l)!=m for m,l in REPRESENTATIVE.items()):
        raise ValueError('Invalid representative owner routes')
    return tuple(REPRESENTATIVE.values())

def review_leagues():
    from v20_fixture_staging import ALLOWED_LEAGUES
    return tuple(dict.fromkeys(ALLOWED_LEAGUES+ADDITIONAL))

def daily_routes():
    from v20_owner_review187 import CANDIDATES
    return tuple(dict.fromkeys(CANDIDATES+validate_routes()+EXTRA_DAILY))

def fixture_routes():
    from v20_fixture_staging import LEAGUES
    return tuple(dict.fromkeys(LEAGUES+daily_routes()))
