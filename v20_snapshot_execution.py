"""Recompute offline motor outputs from one verified snapshot, never publish."""
from collections import Counter
from v20_snapshot_reader import load_snapshot
from v20_motor_inputs import MotorInputs
from v20_special_adapter import candidates, groups, calibration
from v20_security import verify_archives
from v20_kabul import read
from pathlib import Path
from v20_motor_execution import execute as labs
from v20_legacy_adapter import execute as legacy
from v20_aslan import predict as aslan
from v20_kabul import write
from v20_run_lock import workspace_lock
from v20_pusula_review import review as pusula_review


def calculate(path, contracts, days):
    if days not in (90,150,180): raise ValueError('Unsupported window')
    manifest, data = load_snapshot(path, contracts)
    return calculate_data(manifest, data, days)

def calculate_data(manifest, data, days):
    if days not in (90,150,180): raise ValueError("Unsupported window")
    gate = MotorInputs(*(data[n] for n in ("history.json", "team_stage5.json", "dvm_stage3.json", "league_stage4.json")))
    verify_archives()
    archive = read("v18_dogrulanan_sonuclar.json")
    records = archive if isinstance(archive, list) else next((v for v in archive.values() if isinstance(v, list) and v and isinstance(v[0], dict) and "mac" in v[0]), [])
    special_errors = {}
    try:
        stats = calibration(records, gate.now)
    except Exception as exc:
        stats = None
        special_errors["calibration"] = "ENGINE_ERROR:" + type(exc).__name__
    special = []
    rows=[]
    for ident in sorted(gate.fixtures):
        def attempt(fn, fallback):
            try:
                return fn()
            except Exception as exc:
                return fallback('ENGINE_ERROR:' + type(exc).__name__)
        try:
            x=gate.get(ident,days)
        except Exception as exc:
            reason='INPUT_ERROR:' + type(exc).__name__
            rows.append(dict(id=ident,fixture=dict(gate.fixtures[ident]),predictions={},unavailable={'input':reason},radar=None,pusula_review=None))
            continue
        empty=lambda reason: dict(predictions={},unavailable={'execution':reason})
        def checked_motor(fn):
            result = fn()
            if (not isinstance(result, dict) or
                    not isinstance(result.get('predictions'), dict) or
                    not isinstance(result.get('unavailable'), dict) or
                    any(not isinstance(p, dict) for p in result['predictions'].values())):
                raise ValueError('Malformed motor output')
            return result
        def checked_aslan():
            result = aslan(x['fixture'], x['history'])
            if not isinstance(result, dict) or not isinstance(result.get('status'), str):
                raise ValueError('Malformed ASLAN output')
            return result
        a=attempt(lambda: checked_motor(lambda: labs(gate,ident,days)),empty)
        b=attempt(lambda: checked_motor(lambda: legacy(gate,ident,days)),empty)
        c=attempt(checked_aslan,lambda reason: {'status':reason})
        if set(a['predictions']) & set(b['predictions']): raise ValueError('Duplicate motor')
        predictions={**a['predictions'],**b['predictions']}
        if c['status']=='OK': predictions['ASLAN']=c
        # Keep original mathematics and supplemental lab outputs; only route
        # the ten country-owned main motor results to their designated owner.
        outside=[]
        if gate.owner_scope190 is True:
            from motor_ulke_filtresi import DAGILIM,sahip
            owner=sahip(x['fixture']['lig'])
            outside=[n for n in predictions if n in DAGILIM and n!=owner]
            predictions={n:p for n,p in predictions.items() if n not in outside}
        if any(p.get('publish') is not False for p in predictions.values()): raise ValueError('Publication forbidden')
        unavailable={'labs':a['unavailable'],'legacy':b['unavailable'],'aslan':c['status']}
        if outside:unavailable['owner_scope190']={n:'OUTSIDE_ASSIGNED_COUNTRY' for n in outside}
        def optional_failure(name, reason, fallback):
            unavailable[name]=reason
            return fallback
        if 'calibration' in special_errors:
            unavailable['special'] = special_errors['calibration']
        else:
            line_errors={}
            special.extend(attempt(lambda: list(candidates(gate, ident, days, stats,line_errors)),lambda reason: optional_failure('special',reason,[])))
            if line_errors: unavailable['special_lines']=line_errors
        review=attempt(lambda: pusula_review(x['fixture'],x['history'],days),lambda reason: optional_failure('pusula_review',reason,None))
        rows.append(dict(id=ident,fixture=x['fixture'],predictions=predictions,unavailable=unavailable,radar=a.get('radar'),pusula_review=review))
    if any(r.get("publish") is not False or r.get("production") is not False or r.get("locked") is not False for r in special):
        raise ValueError("Unsafe special candidate")
    try:
        special_groups = groups(special, gate.now)
    except Exception as exc:
        special_errors['groups'] = 'ENGINE_ERROR:' + type(exc).__name__
        special_groups = {'TOP_ELIT': [], 'YILDIZ': {}, 'FIRSAT': [], 'GOL_KESIF': []}
    return dict(run_id=manifest['run_id'],as_of=gate.now.isoformat(),window=days,production=False,live_verified=False,publication_blocked=True,special_groups=special_groups,**({"special_errors": special_errors} if special_errors else {}),counts=dict(Counter(n for r in rows for n in r['predictions'])),rows=rows)

if __name__=='__main__':
    import argparse
    from v20_acceptance_runner import ROOT, CONTRACTS
    from v20_security import guard
    p=argparse.ArgumentParser(); p.add_argument('--days',type=int,choices=(90,150,180),default=180); args=p.parse_args()
    guard(); out=ROOT/'v20_data'
    with workspace_lock(out):
        result=calculate(out/'offline_snapshot.zip',CONTRACTS,args.days)
        write(out/f'offline_motor_outputs_{args.days}.json',result)
    print(result['counts'])
