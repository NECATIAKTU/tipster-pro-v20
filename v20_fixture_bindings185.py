"""Independent provider fixture IDs -> isolated V20 bound-lock rehearsal.

Never writes live locks, production bindings, result or coupon archives.
"""
import argparse, hashlib, json, re
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from v20_current_execution import validate_receipt
from v20_ingest_commit import payload_hash
from v20_kabul import utc, norm, write, OUT
from v20_goal_choice import choose
from v20_team_identity import canonical
from v20_results184 import valid_binding, validate_bindings, matches_lock, fetch_event, REG
from v20_lock_store import commit_local_locks, load_ledger
from v20_provider_probe import fetch
from v20_security import guard
from motor_ulke_filtresi import izin_var

MAX_BATCH=40

def stable_id(league,event):
    if not isinstance(league,str) or not re.fullmatch(r'[a-z0-9]+(?:\.[a-z0-9]+)+',league) or not isinstance(event,str) or not re.fullmatch(r'[0-9]{1,20}',event):
        raise ValueError('Invalid provider league or event ID')
    return f'espn:{league}:{event}'

def canonical_name(league,x):
    return norm(canonical(league,x))

def evidence_for(receipt):
    return dict(receipt_sha256=receipt['sha256'],calculation_sha256=payload_hash({k:v for k,v in receipt['output'].items() if k!='current_input'}),production=False,publication_blocked=True)

def candidate_rows(receipt,evidence,now):
    validate_receipt(receipt)
    if evidence!=evidence_for(receipt):raise ValueError('Independent calculation evidence mismatch')
    if now.tzinfo is None or now.utcoffset() is None:raise ValueError('Aware reference time required')
    output=receipt['output'];as_of=utc(output['as_of']);meta=output['current_input']
    if not timedelta(0)<=now-as_of<=timedelta(hours=2):raise ValueError('Receipt expired or future dated')
    recheck=meta.get('fixture_recheck')
    if not recheck or recheck.get('production') is not False or recheck.get('publication_blocked') is not True or any(recheck.get('counts',{}).get(k)!=0 for k in ('changed','missing','expired','new')):
        raise ValueError('Stable independent fixture recheck required')
    identities=meta.get('fixture_identities')
    if not isinstance(identities,dict):raise ValueError('Provider identity evidence missing; legacy receipt not binding-safe')
    rows=[];skips=Counter();used=set();seen_events=set()
    for r in output['rows']:
        f=r['fixture'];league=f['lig'];src=identities[r['id']]
        mid=stable_id(league,src['event_id'])
        if mid in used:raise ValueError('Duplicate namespaced match ID')
        used.add(mid)
        ekey=src['event_id']
        if ekey in seen_events:raise ValueError('Provider event ID ambiguous across leagues')
        seen_events.add(ekey)
        if utc(f['tarih'])<=now:
            skips['expired_fixture']+=1;continue
        if any(canonical_name(league,src[side])!=canonical_name(league,f[field]) for side,field in (('home','ev'),('away','dep'))):
            skips['team_identity_conflict']+=1;continue
        picks=[]
        for motor,p in r['predictions'].items():
            if p.get('publish') is not False:raise ValueError('Unsafe prediction')
            if not izin_var(motor,league):
                skips['outside_motor_country']+=1;continue
            if p.get('scope')=='league_only' or p.get('team_history_insufficient'):
                skips['insufficient_team_history']+=1;continue
            try:choice=choose(p['probabilities'])
            except (ValueError,TypeError,KeyError):
                skips['invalid_probability_vector']+=1;continue
            if choice=='RISKLI':skips['no_eligible_market']+=1;continue
            picks.append({'engine':motor,'id':mid,'kickoff':f['tarih'],'probabilities':p['probabilities']})
        if picks:rows.append((mid,src,f,picks))
        else:skips['fixture_without_eligible_pick']+=1
    rows.sort(key=lambda x:(utc(x[2]['tarih']),x[0]))
    return rows,skips

def provider_binding(mid,src,f,receipt_sha,clock,get):
    now=clock()
    if now.tzinfo is None or now.utcoffset() is None:raise ValueError('Aware provider reference required')
    b=dict(match_id=mid,provider='ESPN',event_id=src['event_id'],league=f['lig'],
           home=f['ev'],away=f['dep'],home_team_id=src['home_team_id'],away_team_id=src['away_team_id'],
           kickoff=utc(f['tarih']).isoformat(),bound_at=now.astimezone(timezone.utc).isoformat(),
           source_receipt_id=src['event_id'],receipt_sha256=receipt_sha,source_identity_sha256=payload_hash(src))
    valid_binding(mid,b)
    raw,comp,_=fetch_event(b,get)
    t=comp['status']['type']
    if t.get('name')!='STATUS_SCHEDULED' or t.get('completed') is not False:
        raise ValueError('Not independently confirmed scheduled fixture')
    b['bound_at']=clock().astimezone(timezone.utc).isoformat()
    valid_binding(mid,b)
    b['binding_sha256']=hashlib.sha256(raw).hexdigest()
    return b

def rehearse_bound(receipt,evidence,now,get=fetch,*,clock=None,limit=MAX_BATCH):
    if clock is None:clock=lambda:datetime.now(timezone.utc)
    if type(limit) is not int or not 1<=limit<=MAX_BATCH:raise ValueError('Invalid provider request budget')
    rows,skips=candidate_rows(receipt,evidence,now)
    bindings={};candidates=[];rejected=[]
    for mid,src,f,picks in rows[:limit]:
        try:
            b=provider_binding(mid,src,f,receipt['sha256'],clock,get)
            bindings[mid]=b;candidates.extend(picks)
        except Exception as exc:
            rejected.append({'id':mid,'reason':type(exc).__name__+': '+str(exc)[:160]})
    locked_at=clock()
    if not now<=locked_at or locked_at.tzinfo is None or locked_at.utcoffset() is None:raise ValueError('Rehearsal clock moved backwards')
    # A match can start while others are being checked. Never produce a late lock.
    kept={mid:b for mid,b in bindings.items() if utc(b['bound_at'])<=locked_at<utc(b['kickoff'])}
    skips['expired_during_rehearsal']=len(bindings)-len(kept)
    bindings=kept;candidates=[r for r in candidates if r['id'] in bindings]
    registry={'schema_version':1,'bindings':bindings};validate_bindings(registry)
    with TemporaryDirectory(prefix='v20-bound-rehearsal-') as tmp:
        path=Path(tmp);write(path/REG,registry);write(path/'locks.json',{})
        count=commit_local_locks(path,candidates,locked_at)
        raw=(path/'locks.json').read_bytes();retry=commit_local_locks(path,candidates,locked_at)
        ledger=load_ledger(path/'locks.json')
        restored=validate_bindings(json.loads((path/REG).read_bytes()))
        if count!=len(candidates) or retry or raw!=(path/'locks.json').read_bytes() or restored!=bindings or any(not matches_lock(restored[r['id']],r) for r in ledger.values()):
            raise RuntimeError('Bound lock rehearsal readback mismatch')
        if set(restored)!={r['id'] for r in ledger.values()}:raise RuntimeError('Binding/lock coverage mismatch')
        motor_counts=Counter(r['engine'] for r in ledger.values())
        ledger_sha=payload_hash(ledger)
    return dict(production=False,publication_blocked=True,live_verified=False,locked=False,rehearsal=True,
                receipt_sha256=receipt['sha256'],checked_at=locked_at.isoformat(),
                eligible_fixtures=len(rows),provider_attempts=min(len(rows),limit),
                deferred_fixtures=max(0,len(rows)-limit),confirmed_fixture_count=len(bindings),
                temporary_locked_count=count,retry_added=retry,motor_counts=dict(motor_counts),
                skips=dict(skips),rejected=rejected,binding_evidence=list(bindings.values()),
                temporary_ledger_sha256=ledger_sha,
                reasons=['LIVE_AUTHORIZATION_MISSING','OFFLINE_RECEIPT_PUBLICATION_BLOCKED'])

def diagnostic(out=OUT):
    """Actual packaged data audit without network or fake confirmation."""
    file=out/'offline_motor_outputs_180.json'
    data=json.loads(file.read_text()) if file.is_file() else {}
    rows=data.get('rows',[])
    if not isinstance(rows,list):raise ValueError('Invalid offline rows')
    return dict(production=False,publication_blocked=True,live_verified=False,locked=False,rehearsal=False,
                mode='packaged_offline_diagnostic',fixture_count=len(rows),
                composite_research_ids=sum(isinstance(r.get('id'),str) and '|' in r['id'] for r in rows),
                numeric_research_ids=sum(isinstance(r.get('id'),str) and re.fullmatch(r'[0-9]{1,20}',r['id']) is not None for r in rows),
                confirmed_fixture_count=0,temporary_locked_count=0,
                current_receipt_available=(out/'current_offline_execution.json').is_file(),
                reasons=['NO_INDEPENDENT_LIVE_BINDING_RUN','OFFLINE_RECEIPT_PUBLICATION_BLOCKED'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--receipt',type=Path);p.add_argument('--online',action='store_true');p.add_argument('--report-out',type=Path);a=p.parse_args()
    guard()
    if a.online:
        if a.receipt is None or a.receipt.is_symlink() or not a.receipt.is_file():p.error('Online rehearsal requires an explicit current receipt')
        receipt=json.loads(a.receipt.read_text())
        from v20_receipt_recompute import verify_calculation
        evidence=verify_calculation(receipt)
        report=rehearse_bound(receipt,evidence,datetime.now(timezone.utc))
    else:report=diagnostic()
    if a.report_out:
        target=OUT/'fixture_binding185_report.json'
        if a.report_out.resolve()!=target.resolve() or target.is_symlink():p.error('Report output must be the stage 185 report path')
        write(target,report)
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
