"""Persistent review bank, not production history. Atomic single-file transaction."""
from datetime import datetime, timezone
import hashlib, json
from v20_kabul import OUT, read, write, utc, norm, key
from v20_ingest_preview import preview
from v20_run_lock import workspace_lock
from v20_security import guard

NAME='ingest_review_bank.json'
def identity(r): return (r['lig'],r['event_id'])
def day_identity(r): return (r['lig'],utc(r['tarih']).date(),norm(r['ev']),norm(r['dep']))
def payload_hash(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()).hexdigest()
def same_result(old, new):
    previous={k:v for k,v in old.items() if k!='previous_fixture'}
    # Legacy stages have no provider team IDs. Preserve the stronger stored
    # identity when an otherwise identical legacy result is replayed.
    if all(k not in new for k in ('home_team_id','away_team_id')):
        previous={k:v for k,v in previous.items() if k not in ('home_team_id','away_team_id')}
    return previous == new

def valid_transition(old, new):
    return (old.get('kind')=='fixtures' and new.get('kind')=='matches'
            and identity(old)==identity(new) and key(old)==key(new)
            and old.get('publish') is False and new.get('publish') is False
            and not any(k in old for k in ('ev_gol','dep_gol','previous_fixture'))
            and all(type(new.get(k)) is int and 0<=new[k]<=30 for k in ('ev_gol','dep_gol')))

def commit(out, fixtures, results, history, bank, now):
    # Caller holds workspace lock; revalidate source reports, never trust cached preview.
    report=preview(fixtures,results,history,bank,now)
    path=out/NAME
    if path.is_symlink(): raise ValueError('Unsafe review bank path')
    previous=[]
    if path.exists():
        from v20_ingest_restore import validate
        old=validate(json.loads(path.read_text()))
        if utc(old['checked_at'])>now:
            raise ValueError('Future previous review bank')
        previous=old['records']
    rows={identity(r):r for r in previous}
    days={day_identity(r):identity(r) for r in previous}
    if len(rows)!=len(previous) or len(days)!=len(previous): raise ValueError('Duplicate previous review records')
    added=0; unchanged=0; completed=0
    for r in report['candidates']:
        k=identity(r); d=day_identity(r)
        if k in rows:
            old=rows[k]
            if same_result(old,r):
                unchanged+=1; continue
            if valid_transition(old,r) and utc(r['tarih'])<now:
                rows[k]=dict(r,previous_fixture=old); completed+=1; continue
            raise ValueError('Existing review event changed; manual reconciliation required')
        if d in days: raise ValueError('Existing review match collision')
        rows[k]=r; days[d]=k; added+=1
    records=sorted(rows.values(),key=identity)
    result=dict(checked_at=now.isoformat(),production=False,publication_blocked=True,live_verified=False,promoted=0,added=added,unchanged=unchanged,completed=completed,records=records,sha256=payload_hash(records),rejected=report['rejected'])
    write(path,result)
    return result

def main():
    guard()
    with workspace_lock(OUT):
        result=commit(OUT,read('v20_data/fixture_staging_stage6.json'),read('v20_data/history_staging_stage6.json'),read('v20_data/history.json'),read('dunya_veri_merkezi/veri_bankasi.json'),datetime.now(timezone.utc))
        guard()
    print('Review bank records:',len(result['records']))
if __name__=='__main__': main()
