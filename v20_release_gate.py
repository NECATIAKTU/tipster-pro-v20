"""Read-only release readiness: offline calculations cannot authorize publishing."""
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
import hashlib, json, math
from v20_kabul import utc, write, OUT
from v20_snapshot_reader import load_snapshot
from v20_security import guard
from v20_run_lock import workspace_lock


def assess(manifest, data, output, now, provider=None):
    reasons=['OFFLINE_SNAPSHOT_NOT_AUTHORIZED','LIVE_PRODUCTION_NOT_IMPLEMENTED']
    if output.get('run_id') != manifest['run_id']: raise ValueError('Run ID mismatch')
    if any(output.get(k) is not False for k in ('production','live_verified')) or output.get('publication_blocked') is not True:
        raise ValueError('Unsafe motor output')
    dvm=data['dvm_stage3.json']; as_of=utc(dvm['as_of'])
    if utc(output['as_of'])!=as_of: raise ValueError('Reference time mismatch')
    if as_of>now: raise ValueError('Future snapshot')
    ids=[row['id'] for row in output['rows']]
    eligible=dvm['eligible_fixture_ids']
    if len(eligible)!=len(set(eligible)): raise ValueError('Duplicate eligible fixture')
    expected=set(eligible)
    if 'team_stage5.json' in data:
        from v20_motor_inputs import MotorInputs
        gate=MotorInputs(*(data[n] for n in ('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))
        expected=set(gate.fixtures)
        for row in output['rows']:
            if row['id'] not in expected or row.get('fixture')!=gate.fixtures[row['id']]:
                raise ValueError('Output fixture identity mismatch')
    if len(ids)!=len(set(ids)) or set(ids)!=expected: raise ValueError('Fixture coverage mismatch')
    actual=Counter()
    for row in output['rows']:
        for name,p in row['predictions'].items():
            if p.get('publish') is not False: raise ValueError('Unsafe prediction')
            actual[name]+=1
    if dict(actual)!=output['counts']: raise ValueError('Motor count mismatch')
    special=output['special_groups']
    if set(special)!={'TOP_ELIT','YILDIZ','FIRSAT','GOL_KESIF'}: raise ValueError('Invalid special groups')
    if set(special['YILDIZ'])!={'2.5','3.5','4.5','5.5','6.5'}: raise ValueError('Invalid star lines')
    for rows in [special[k] for k in ('TOP_ELIT','FIRSAT','GOL_KESIF')]+list(special['YILDIZ'].values()):
        for row in rows:
            if row['id'] not in set(ids) or any(row.get(k) is not False for k in ('publish','production','locked')): raise ValueError('Unsafe special output')
    discovery=special['GOL_KESIF']
    if len(discovery)>20 or len({r['id'] for r in discovery})!=len(discovery):
        raise ValueError('Invalid discovery capacity or duplicates')
    for row in discovery:
        if row.get('cizgi') not in (3.5,4.5,5.5,6.5):
            raise ValueError('Invalid discovery line')
        for field in ('model_yuzdesi','kalibrasyon_tahmini'):
            value=row.get(field)
            if type(value) not in (int,float) or not math.isfinite(value) or not 65<=value<=100:
                raise ValueError('Invalid discovery probability')
        if not as_of<utc(row['tarih'])<=as_of+timedelta(days=7):
            raise ValueError('Invalid discovery time')
    if dvm.get('snapshot_stale') is not False: reasons.append('STALE_FIXTURE_SOURCE')
    if dvm.get('live_verified') is not True: reasons.append('FIXTURES_NOT_LIVE_VERIFIED')
    if not provider or provider.get('live_verified') is not True: reasons.append('PROVIDERS_NOT_LIVE_VERIFIED')
    return {'run_id':manifest['run_id'],'checked_at':now.isoformat(),'fixture_count':len(ids),'eligible_fixture_count':len(eligible),'unmatched_fixture_count':len(eligible)-len(ids),'motor_counts':dict(actual),'production':False,'publication_blocked':True,'status':'BLOCKED','reasons':reasons}


def main():
    from v20_acceptance_runner import CONTRACTS
    guard()
    with workspace_lock(OUT):
        path=OUT/'offline_snapshot.zip'; raw=OUT/'offline_motor_outputs_180.json'
        manifest,data=load_snapshot(path,CONTRACTS)
        output=json.loads(raw.read_bytes())
        provider_path=OUT/'provider_probe_stage6.json'
        provider=json.loads(provider_path.read_bytes()) if provider_path.exists() else None
        report=assess(manifest,data,output,datetime.now(timezone.utc),provider)
        report['snapshot_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        report['output_sha256']=hashlib.sha256(raw.read_bytes()).hexdigest()
        write(OUT/'release_readiness_stage6.json',report)
        print(json.dumps(report))
if __name__=='__main__': main()
