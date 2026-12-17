"""Add Salvador only after recovery; keep all older route contracts stable."""
from motor_ulke_filtresi import sahip
from v20_owner_routes191 import daily_routes,fixture_routes

LEAGUE='slv.1'
TARGET=('7229','131295')

def daily_routes192():
    if sahip(LEAGUE)!='HADES X':raise ValueError('Invalid Salvador owner')
    return tuple(dict.fromkeys(daily_routes()+(LEAGUE,)))

def fixture_routes192():
    return tuple(dict.fromkeys(fixture_routes()+(LEAGUE,)))

def validate_seed(seed):
    from v20_ingest_restore import validate
    validate(seed)
    rows=[r for r in seed['records'] if r['lig']==LEAGUE and r['kind']=='matches']
    if len(rows)<30 or any(sum(t in (r.get('home_team_id'),r.get('away_team_id')) for r in rows)<5 for t in TARGET):
        raise ValueError('Salvador seed insufficient; keep recovery review separate')
    return rows
