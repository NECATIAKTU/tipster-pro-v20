"""Guarded offline acceptance with fresh output contracts and a run receipt."""
import subprocess
import sys
import json
import hashlib
import os
from uuid import uuid4
from collections import Counter
from datetime import datetime, timezone
from v20_security import ROOT, guard
from v20_kabul import write

STEPS=(('v20_kabul.py',),('v20_dvm_audit.py',),('v20_league_registry.py',),('v20_team_registry.py',),('v20_replay.py','--limit','60'),('v20_source_audit.py',),('v20_date_reference.py',),('v20_reference_gate.py',),('v20_event_review.py',),('v20_motor_inputs.py',),('v20_motor_execution.py',),('v20_aslan.py',),('v20_aslan_validation.py',),('v20_legacy_adapter.py',),('v20_special_adapter.py',),('v20_joint_motor_gate.py',))
CONTRACTS={
 'v20_kabul.py':{'audit.json':dict,'history.json':list,'quarantine.json':list,'date_only_reference.json':list,'time_variants_stage6.json':list},
 'v20_dvm_audit.py':{'dvm_stage3.json':dict},
 'v20_league_registry.py':{'league_stage4.json':dict},
 'v20_team_registry.py':{'team_stage5.json':dict},
 'v20_replay.py':{'replay.json':dict},
 'v20_source_audit.py':{'source_stage6.json':dict},
 'v20_date_reference.py':{'date_reference_stage6.json':dict},
 'v20_reference_gate.py':{'reference_gate_stage6.json':dict},
 'v20_event_review.py':{'event_review_stage6.json':dict},
 'v20_motor_inputs.py':{'motor_inputs_stage6.json':dict},
 'v20_motor_execution.py':{'motor_execution_stage6.json':dict},
 'v20_aslan.py':{'aslan_stage6.json':dict},
 'v20_aslan_validation.py':{'aslan_validation.json':dict},
 'v20_legacy_adapter.py':{'legacy_adapter_stage6.json':dict},
 'v20_special_adapter.py':{'special_adapter_stage6.json':dict},
 'v20_joint_motor_gate.py':{'joint_motor_stage6.json':dict},
}
# Per-stage ceilings in seconds; they do not delay a successful stage.
STAGE_TIMEOUTS = {step[0]: 600 for step in STEPS}
for name in ('v20_replay.py','v20_motor_execution.py','v20_aslan.py','v20_aslan_validation.py','v20_legacy_adapter.py','v20_special_adapter.py'):
    STAGE_TIMEOUTS[name] = 1800
STAGE_TIMEOUTS['v20_joint_motor_gate.py'] = 900

def validate_outputs(out, contracts, started):
    hashes={}
    for name,kind in contracts.items():
        p=out/name
        if p.is_symlink() or not p.is_file() or p.stat().st_mtime_ns < started:
            raise RuntimeError('Missing or stale stage output: '+name)
        raw=p.read_bytes(); obj=json.loads(raw)
        if not isinstance(obj,kind): raise RuntimeError('Invalid output type: '+name)
        if isinstance(obj,dict) and any(obj.get(k) is True for k in ('production','production_eligible','live_verified')):
            raise RuntimeError('Unexpected production claim: '+name)
        hashes[name]=hashlib.sha256(raw).hexdigest()
    return hashes

def validate_final_receipt(out, steps):
    """Reject outputs changed by a subsequent stage before granting acceptance."""
    for step in steps:
        for name, expected in step['outputs'].items():
            p=out/name
            if p.is_symlink() or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
                raise RuntimeError('Stage output changed after validation: '+name)

def validate_league_chain(dvm, league, team):
    if len({dvm['as_of'],league['as_of'],team['as_of']})!=1:
        raise RuntimeError('Snapshot time mismatch')
    ids=sorted(r['id'] for r in team['rows'])
    if len(ids)!=len(set(ids)) or ids!=dvm['eligible_fixture_ids'] or ids!=league['eligible_fixture_ids']:
        raise RuntimeError('DVM/league/team eligibility mismatch')
    expected=Counter(r['league'] for r in team['rows'])
    rows=league['leagues']; codes=[r['kod'] for r in rows]
    if len(codes)!=len(set(codes)) or not set(expected)<=set(codes):
        raise RuntimeError('League identity mismatch')
    if any(r['fikstur_anlik']!=expected[r['kod']] or r['aktif'] or r['tahmin_uygun'] for r in rows):
        raise RuntimeError('League fixture coverage or activation mismatch')
    if league['summary']['fixture_snapshot']!=len(expected):
        raise RuntimeError('League summary mismatch')

def validate_team_chain(history, bank, aliases, team, now):
    from v20_team_registry import audit
    from v20_dvm_gate import eligible_fixtures
    expected=audit(history,eligible_fixtures(bank,now),aliases,now)
    if team != expected:
        raise RuntimeError('Team identity or input mismatch')
    roster={(r['lig'],name) for r in history for name in (r['ev'],r['dep'])}
    for row in team['rows']:
        if row['status']=='matched':
            if any((row['league'],row['match'][side]['team']) not in roster for side in ('home','away')):
                raise RuntimeError('Matched team missing from canonical history')
            if row['team_ids']['home']==row['team_ids']['away']:
                raise RuntimeError('Same team identity')
        elif row['team_ids'] is not None:
            raise RuntimeError('Unresolved team has prediction identity')


def _run(steps=STEPS, *, check=guard, execute=subprocess.run, output_dir=None):
    # Injected executors in unit tests need not create real reports.
    import time
    out=output_dir if output_dir is not None else (ROOT/'v20_data' if execute is subprocess.run else None)
    receipt={'run_id':uuid4().hex,'status':'RUNNING','production':False,'started':datetime.now(timezone.utc).isoformat(),'steps':[]}
    if out is not None: write(out/'joint_receipt.json',receipt)
    try:
        check()
        for step in steps:
            check(); started=time.time_ns()
            try:
                execute([sys.executable,*step],cwd=ROOT,check=True,timeout=STAGE_TIMEOUTS.get(step[0],600),env=dict(os.environ,V20_SNAPSHOT_UTC=receipt["started"]))
                hashes=validate_outputs(out,CONTRACTS[step[0]],started) if out is not None else {}
                if step[0]=='v20_team_registry.py' and out is not None:
                    dvm=json.loads((out/'dvm_stage3.json').read_text())
                    team=json.loads((out/'team_stage5.json').read_text())
                    league=json.loads((out/'league_stage4.json').read_text())
                    validate_league_chain(dvm,league,team)
                    from v20_kabul import read, utc
                    validate_team_chain(json.loads((out/'history.json').read_text()),read('dunya_veri_merkezi/veri_bankasi.json'),read('dogrulanmis_aliaslar.json'),team,utc(receipt['started']))
                if step[0]=='v20_replay.py' and out is not None:
                    replay=json.loads((out/'replay.json').read_text())
                    if replay.get('source_sha256')!=hashlib.sha256((out/'history.json').read_bytes()).hexdigest():
                        raise RuntimeError('Replay source mismatch')
            finally:
                check()
            receipt['steps'].append({'step':step[0],'outputs':hashes})
            if out is not None: write(out/'joint_receipt.json',receipt)
        if out is not None: validate_final_receipt(out,receipt['steps'])
    except BaseException as exc:
        receipt['status']='FAILED'
        receipt['error_type']=type(exc).__name__
        if isinstance(exc,subprocess.TimeoutExpired):
            receipt['timeout_seconds']=exc.timeout
            receipt['failed_step']=step[0]
        if out is not None: write(out/'joint_receipt.json',receipt)
        raise
    receipt['status']='PASSED_OFFLINE'; receipt['finished']=datetime.now(timezone.utc).isoformat()
    if out is not None: write(out/'joint_receipt.json',receipt)
    return receipt

def run(steps=STEPS, *, check=guard, execute=subprocess.run, output_dir=None):
    from v20_run_lock import workspace_lock
    out = output_dir if output_dir is not None else (ROOT/'v20_data' if execute is subprocess.run else None)
    if out is None:
        return _run(steps, check=check, execute=execute, output_dir=output_dir)
    with workspace_lock(out):
        from v20_rollback import begin, recover, discard
        recover(out)
        begin(out,(name for step in steps for name in CONTRACTS.get(step[0],{})))
        try:
            result=_run(steps,check=check,execute=execute,output_dir=output_dir)
        except BaseException as exc:
            failure={"error_type":type(exc).__name__}
            if isinstance(exc,subprocess.TimeoutExpired):
                failure.update(timeout_seconds=exc.timeout,failed_step=next((s[0] for s in steps if s[0] in exc.cmd),None))
            recover(out,failure)
            raise
        discard(out)
        return result

if __name__=='__main__':
    run()
