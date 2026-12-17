"""Restore an explicitly selected prior review artifact; never promote to production."""
import argparse,json,re
from pathlib import Path
from v20_ingest_commit import NAME, identity, day_identity, payload_hash, valid_transition
from v20_kabul import OUT, write, utc
from v20_run_lock import workspace_lock
from v20_security import guard
from v20_fixture_staging import ALLOWED_LEAGUES
from v20_owner_routes191 import review_leagues

def validate(data):
    if any(data.get(k) is not v for k,v in {'production':False,'publication_blocked':True,'live_verified':False}.items()) or data.get('promoted')!=0:
        raise ValueError('Not a review-only bank')
    rows=data['records']
    if not isinstance(rows,list) or data.get('sha256')!=payload_hash(rows): raise ValueError('Invalid bank digest')
    utc(data['checked_at'])
    for r in rows:
        if r.get('publish') is not False or r['lig'] not in review_leagues() or not re.fullmatch(r'[0-9]{1,20}',r['event_id']) or r['kind'] not in ('fixtures','matches'):
            raise ValueError('Invalid review record')
        if not r['ev'].strip() or not r['dep'].strip() or r['ev']==r['dep']: raise ValueError('Invalid teams')
        if 'home_team_id' in r or 'away_team_id' in r:
            if any(not isinstance(r.get(k),str) or not re.fullmatch(r'[0-9]{1,20}',r[k]) for k in ('home_team_id','away_team_id')) or r['home_team_id']==r['away_team_id']:raise ValueError('Invalid provider team IDs')
        if r['kind']=='matches' and any(type(r.get(k)) is not int or not 0<=r[k]<=30 for k in ('ev_gol','dep_gol')): raise ValueError('Invalid score')
        if r['kind']=='fixtures' and any(k in r for k in ('ev_gol','dep_gol','previous_fixture')): raise ValueError('Unexpected fixture score or transition')
        if 'previous_fixture' in r and not valid_transition(r['previous_fixture'],r): raise ValueError('Invalid fixture transition')
    if len({identity(r) for r in rows})!=len(rows) or len({day_identity(r) for r in rows})!=len(rows): raise ValueError('Duplicate records')
    return data

def restore(source,out):
    source=Path(source); dest=out/NAME
    if source.is_symlink() or dest.is_symlink(): raise ValueError('Unsafe path')
    data=validate(json.loads(source.read_text()))
    if dest.exists():
        old=validate(json.loads(dest.read_text()))
        incoming={identity(r):r for r in data['records']}
        for r in old['records']:
            n=incoming.get(identity(r))
            if n==r: continue
            if n and valid_transition(r,n) and n.get('previous_fixture')==r: continue
            raise ValueError('Restore would discard or alter existing records')
    write(dest,data)
    return len(data['records'])

def main():
    p=argparse.ArgumentParser(); p.add_argument('source',type=Path); a=p.parse_args(); guard()
    with workspace_lock(OUT): print('Restored review records:',restore(a.source,OUT))
    guard()
if __name__=='__main__': main()
