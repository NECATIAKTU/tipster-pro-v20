"""Reverify review history and feed an isolated motor calculation, never publish.
No source archive or existing snapshot is rewritten. The next run reverifies the
restored review bank; an output artifact is not an authorization token.
"""
from datetime import datetime, timezone
from v20_verified_history import build
from v20_ingest_commit import payload_hash
from v20_kabul import OUT, read, write, key, utc
from v20_snapshot_reader import load_snapshot
from v20_snapshot_execution import calculate_data
from v20_run_lock import workspace_lock
from v20_security import guard
from v20_provider_probe import fetch


def overlay(base, candidate, cutoff):
    if candidate['base_sha256'] != payload_hash(base) or candidate['sha256'] != payload_hash(candidate['records']):
        raise ValueError('History digest mismatch')
    if candidate.get('production') is not False or candidate.get('publication_blocked') is not True or candidate.get('live_verified') is not False:
        raise ValueError('Unsafe history candidate')
    before={key(r):r for r in base}; after={key(r):r for r in candidate['records']}
    if len(before)!=len(base) or len(after)!=len(candidate['records']) or any(after.get(k)!=r for k,r in before.items()):
        raise ValueError('Base history modified')
    additions=[r for k,r in after.items() if k not in before]
    if len(additions)!=len(candidate['verified_additions']): raise ValueError('Addition count mismatch')
    eligible=[r for r in additions if utc(r['tarih'])<cutoff]
    return sorted(base+eligible,key=key), len(eligible), len(additions)-len(eligible)


def execute(path, contracts, review, bank, now, get=fetch, days=180, audit_path=None):
    manifest,data=load_snapshot(path,contracts)
    cutoff=utc(data['team_stage5.json']['as_of'])
    if cutoff>now: raise ValueError('Future snapshot')
    base=data['history.json']
    candidate=build(review,base,bank,now,get)
    if candidate['rejected']: raise ValueError('History verification incomplete')
    history,added,deferred=overlay(base,candidate,cutoff)
    result=calculate_data(manifest,dict(data,**{'history.json':history}),days)
    output=dict(result,verified_history_added=added,verified_history_deferred=deferred,history_sha256=payload_hash(history),review_sha256=candidate['review_sha256'])
    if audit_path is not None:
        # Persist evidence, not an authorization to skip re-verification next run.
        write(audit_path,dict(production=False,publication_blocked=True,live_verified=False,run_id=manifest['run_id'],as_of=cutoff.isoformat(),candidate=candidate,used_history_sha256=output['history_sha256'],added=added,deferred=deferred))
    return output


def main():
    from v20_acceptance_runner import CONTRACTS
    from v20_ingest_commit import NAME
    guard()
    with workspace_lock(OUT):
        result=execute(OUT/'offline_snapshot.zip',CONTRACTS,read('v20_data/'+NAME),read('dunya_veri_merkezi/veri_bankasi.json'),datetime.now(timezone.utc),audit_path=OUT/'verified_history_audit.json')
        guard(); write(OUT/'verified_history_motor_outputs.json',result)
    print('Verified history additions used:',result['verified_history_added'])
if __name__=='__main__': main()
