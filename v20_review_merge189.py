"""Explicit append-only restoration of newly verified review rows, not production."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from v20_kabul import OUT, read, write, utc
from v20_transfer189 import near, independent, review_bank
from v20_ingest_commit import NAME,identity,valid_transition,same_result
from v20_ingest_restore import validate
from v20_verified_history import build
from v20_provider_probe import fetch
from v20_daily_source188 import BASE
from v20_security import guard
from v20_run_lock import workspace_lock

def merge(previous,incoming,history,bank,now,get=fetch):
    validate(previous);validate(incoming)
    if any(utc(x['checked_at'])>now for x in (previous,incoming)):
        raise ValueError('Future review')
    if any(r['kind']!='matches' for r in incoming['records']):raise ValueError('Only historical results allowed')
    def source(r):
        return f"{BASE}/{r['lig']}/summary?event={r['event_id']}",independent(r,now,get)
    with ThreadPoolExecutor(max_workers=4) as pool:
        cached=dict(pool.map(source,incoming['records']))
    candidate=build(incoming,history,bank,now,lambda url:cached[url])
    if candidate['rejected']:raise ValueError('Result verification rejected')
    old={identity(r):r for r in previous['records']}
    for r in incoming['records']:
        ident=identity(r)
        if ident in old:
            p=old[ident]
            if same_result(p,r) or same_result(r,{k:v for k,v in p.items() if k!='previous_fixture'}):continue
            if valid_transition(p,r):
                if any(k in p and p[k]!=r.get(k) for k in ('home_team_id','away_team_id')):raise ValueError('Fixture provider identity changed')
                old[ident]=dict(r,previous_fixture=p);continue
            raise ValueError('Existing review identity changed')
        if any(near(r,x) for x in old.values()):raise ValueError('Existing review team/date collision')
        old[ident]=r
    return review_bank(sorted(old.values(),key=identity),now)

def main():
    guard()
    with workspace_lock(OUT):
        path=OUT/NAME
        if path.is_symlink():raise ValueError('Unsafe review bank path')
        now=datetime.now(timezone.utc)
        # Existing deployments must restore their prior bank, never reset it.
        if not path.exists() and (OUT/'current_state.json').exists():raise ValueError('Restore prior review bank before merging')
        prior=validate(json.loads(path.read_text())) if path.exists() else review_bank([],now)
        incoming=read('v20_data/verified_review189.json')
        result=merge(prior,incoming,read('v20_data/history.json'),read('dunya_veri_merkezi/veri_bankasi.json'),now)
        guard();write(path,result)
    print('Review records before:',len(prior['records']),'after:',len(result['records']))
if __name__=='__main__':main()
