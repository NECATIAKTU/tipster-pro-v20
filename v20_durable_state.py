"""One portable review + calculation state; no production authorization."""
import json
from pathlib import Path
from v20_ingest_commit import NAME, payload_hash, identity, valid_transition
from v20_ingest_restore import validate
from v20_kabul import OUT, utc, write, normalize, key
from v20_security import guard
from v20_run_lock import workspace_lock


def check_review_continuity(old, new):
    validate(old); validate(new)
    if utc(new['checked_at']) < utc(old['checked_at']):
        raise ValueError('Review state moved backwards')
    incoming={identity(r):r for r in new['records']}
    for r in old['records']:
        n=incoming.get(identity(r))
        if n==r: continue
        if n and valid_transition(r,n) and n.get('previous_fixture')==r: continue
        raise ValueError('Review state lost or changed prior record')


def validate_state(state):
    from v20_current_execution import validate_receipt
    if set(state)!={'schema','review','receipt','sha256'} or state['schema']!=1:
        raise ValueError('Invalid durable state')
    if state['sha256']!=payload_hash({k:v for k,v in state.items() if k!='sha256'}):
        raise ValueError('Durable state digest mismatch')
    review=validate(state['review']); receipt=validate_receipt(state['receipt'])
    if receipt['output']['current_input'].get('review_sha256') != review['sha256']:
        raise ValueError('Review and calculation belong to different states')
    if utc(review['checked_at'])>utc(receipt['output']['as_of']):
        raise ValueError('Review newer than calculation')
    history={key(r):r for r in receipt['inputs']['history.json']}
    for r in review['records']:
        if r['kind']!='matches': continue
        n=normalize(r,'ESPN'); h=history.get(key(n))
        if h is None or (h['ev_gol'],h['dep_gol'])!=(n['ev_gol'],n['dep_gol']):
            raise ValueError('Review result missing from calculation history')
    return state


def make_state(review, receipt):
    body=dict(schema=1,review=review,receipt=receipt)
    return validate_state(dict(body,sha256=payload_hash(body)))


def load_state(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file(): raise ValueError('Unsafe state file')
    return validate_state(json.loads(path.read_text(encoding='utf-8')))


def restore_state(path, out):
    state=load_state(path); dest=out/NAME
    if dest.is_symlink(): raise ValueError('Unsafe review destination')
    if dest.exists(): check_review_continuity(json.loads(dest.read_text()),state['review'])
    write(dest,state['review'])
    return len(state['review']['records'])


def commit_checkpoint(path, state):
    """Publish a validated, monotonic local checkpoint under the workspace lock."""
    from v20_current_execution import check_continuity
    path=Path(path)
    validate_state(state)
    if path.is_symlink(): raise ValueError('Unsafe checkpoint destination')
    if path.exists():
        previous=load_state(path)
        if previous == state: return False
        check_review_continuity(previous['review'],state['review'])
        check_continuity(previous['receipt'],state['receipt'])
    write(path,state)
    return True


def migrate_legacy(review_path, receipt_path, destination):
    """Combine matching legacy artifacts without overwriting any existing backup."""
    paths=[Path(p) for p in (review_path, receipt_path)]
    if any(p.is_symlink() or not p.is_file() for p in paths):
        raise ValueError('Unsafe legacy input')
    destination=Path(destination)
    state=make_state(*(json.loads(p.read_text(encoding='utf-8')) for p in paths))
    if destination.exists() or destination.is_symlink():
        raise ValueError('Destination already exists')
    # Exclusive publication of a fully written temporary file, no overwrite race.
    import os,tempfile
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staged=Path(tmp)/'state.json'
        write(staged,state)
        os.link(staged,destination)
        fd=os.open(destination.parent,os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    return state


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('state',type=Path); a=p.parse_args()
    guard()
    with workspace_lock(OUT): print('Restored durable review records:',restore_state(a.state,OUT))
