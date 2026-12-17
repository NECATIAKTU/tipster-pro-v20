"""Atomic offline motor-input snapshot. Never grants live or publication approval."""
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path
from v20_run_lock import workspace_lock
from v20_transaction import verify_receipt_locked


def export_snapshot(out, target, steps, contracts):
    out, target = Path(out), Path(target)
    if target.parent.resolve() != out.resolve() or target.name != 'offline_snapshot.zip':
        raise ValueError('Only the dedicated offline snapshot destination is allowed')
    with workspace_lock(out):
        receipt = verify_receipt_locked(out, steps, contracts)
        entries = {}
        for step in receipt['steps']:
            for name, digest in step['outputs'].items():
                if Path(name).name != name or name in entries:
                    raise ValueError('Invalid or duplicate snapshot entry')
                raw = (out/name).read_bytes()
                if hashlib.sha256(raw).hexdigest() != digest:
                    raise RuntimeError('Output changed during snapshot: '+name)
                entries[name] = raw
        manifest = {'status':'OFFLINE_ONLY','production':False,'live_verified':False,
                    'publication_blocked':True,'run_id':receipt['run_id'],
                    'files':{name:hashlib.sha256(raw).hexdigest() for name,raw in entries.items()}}
        fd, tmp = tempfile.mkstemp(dir=out, prefix='.snapshot-', suffix='.tmp')
        os.close(fd)
        try:
            with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
                for name, raw in entries.items(): z.writestr(name, raw)
                z.writestr('snapshot_manifest.json',json.dumps(manifest,sort_keys=True))
            with zipfile.ZipFile(tmp) as z:
                if z.testzip() is not None: raise RuntimeError('Corrupt snapshot')
            with open(tmp,'rb') as f: os.fsync(f.fileno())
            os.replace(tmp,target)
            directory=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
            try: os.fsync(directory)
            finally: os.close(directory)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
        return manifest

if __name__=='__main__':
    from v20_acceptance_runner import ROOT, STEPS, CONTRACTS
    from v20_security import guard
    guard()
    print(export_snapshot(ROOT/'v20_data',ROOT/'v20_data/offline_snapshot.zip',STEPS,CONTRACTS))
    guard()
