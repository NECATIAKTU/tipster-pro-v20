"""Fail-closed offline receipt reader. Shared reports are not a production snapshot."""
import hashlib
import json
from v20_run_lock import workspace_lock


def verify_receipt(out, steps, contracts):
    with workspace_lock(out):
        return verify_receipt_locked(out, steps, contracts)

def verify_receipt_locked(out, steps, contracts):
    """Internal helper: caller must hold workspace_lock for the entire read."""
    from v20_rollback import JOURNAL
    if (out/JOURNAL).exists() or (out/JOURNAL).is_symlink():
        raise RuntimeError('Pending rollback journal')
    p = out / 'joint_receipt.json'
    if p.is_symlink() or not p.is_file():
        raise RuntimeError('Missing acceptance receipt')
    receipt = json.loads(p.read_text())
    if receipt.get('status') != 'PASSED_OFFLINE' or receipt.get('production') is not False or not receipt.get('finished') or not receipt.get('run_id'):
        raise RuntimeError('No completed offline transaction')
    rows = receipt.get('steps', [])
    if [r['step'] for r in rows] != [s[0] for s in steps]:
        raise RuntimeError('Incomplete acceptance transaction')
    for row in rows:
        if set(row['outputs']) != set(contracts[row['step']]):
            raise RuntimeError('Incomplete output manifest')
        for name, expected in row['outputs'].items():
            p = out / name
            if p.is_symlink() or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
                raise RuntimeError('Uncommitted or changed output: ' + name)
    return receipt

if __name__ == '__main__':
    from v20_acceptance_runner import ROOT, STEPS, CONTRACTS
    print('Verified offline transaction:', verify_receipt(ROOT/'v20_data', STEPS, CONTRACTS)['run_id'])
