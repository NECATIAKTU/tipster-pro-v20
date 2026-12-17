"""Fresh source fixture + independently checked history, isolated offline calculation."""
from datetime import datetime, timezone
from v20_kabul import OUT, read, write, utc, key
from v20_fixture_staging import report, LEAGUES
from v20_verified_history import build
from v20_verified_execution import overlay
from v20_provider_probe import fetch
from v20_dvm_gate import blocked_keys, is_blocked
from v20_team_registry import audit
from v20_snapshot_execution import calculate_data
from v20_snapshot_reader import load_snapshot
from v20_ingest_commit import NAME, payload_hash
from v20_run_lock import workspace_lock
from v20_security import guard


def prepare(base, review, bank, aliases, now, get=fetch, leagues=LEAGUES, *, expanded=False, recheck_clock=None, daily_feed190=None, coverage193=False):
    candidate=build(review,base,bank,now,get)
    if candidate['rejected']: raise ValueError('History verification incomplete')
    history,added,_=overlay(base,candidate,now)
    staged=report(leagues,now,get,expanded=expanded)
    coverage=None
    if coverage193:
        from v20_fixture_scope193 import partition
        if not daily_feed190 or daily_feed190.get('scope_version')!=192 or recheck_clock is None:
            raise ValueError('Fixture coverage policy requires 192 daily feed and fresh recheck')
        staged,coverage=partition(staged)
    if any(r['status']!='REVIEW_REQUIRED' for r in staged['leagues']):
        raise ValueError('Fixture source verification incomplete')
    recheck=None
    if recheck_clock is not None:
        from v20_fixture_recheck import compare
        checked_at=recheck_clock()
        fresh=report(leagues,checked_at,get,expanded=expanded)
        if coverage193:
            fresh,fresh_coverage=partition(fresh)
            if fresh_coverage!=coverage:
                raise ValueError('Fixture route availability changed; rerun required')
        recheck=compare(staged,fresh,recheck_clock())
        if any(recheck["counts"][k] for k in ("changed","missing","expired","new")):
            raise ValueError("Fixture changed during preparation; rerun required")
    blocked=blocked_keys(bank); fixtures={}; source_identities={}; seen=set(); finished={key(r) for r in history}
    for group in staged['leagues']:
        for r in group['fixtures']:
            ident=r['event_id']; league=r['league']
            row=dict(lig_kodu=league,ev_sahibi=r['home'],deplasman=r['away'],tarih=r['kickoff'],durum='SCHEDULED')
            k=key(dict(lig=league,ev=r['home'],dep=r['away'],tarih=r['kickoff']))
            if is_blocked(ident,row,blocked) or k in finished: continue
            if ident in fixtures or k in seen: raise ValueError('Duplicate fresh fixture')
            fixtures[ident]=row; source_identities[ident]=dict(r,provider='ESPN'); seen.add(k)
    if daily_feed190 is not None:
        from v20_history_view190 import make_view,effective_history
        if daily_feed190['review_sha256']!=review['sha256'] or utc(daily_feed190['checked_at'])>now:raise ValueError('Daily review metadata mismatch')
        marker=make_view(history,now,get)
        teams=audit(effective_history(history,marker),fixtures,aliases,now)
        teams.update(history_view190=marker,owner_scope190=True)
    else:
        teams=audit(history,fixtures,aliases,now)
    ids=sorted(r['id'] for r in teams['rows'])
    scope=dict(as_of=now.isoformat(),eligible_fixture_ids=ids,live_verified=False)
    identities={r['id']:source_identities[r['id']] for r in teams['rows'] if r['status']=='matched'}
    data={'history.json':history,'team_stage5.json':teams,'dvm_stage3.json':scope,'league_stage4.json':dict(scope)}
    return data,dict(**({'fixture_coverage193':coverage} if coverage193 else {}),**({'daily_feed190':daily_feed190,'effective_history_sha256':marker['effective_sha256']} if daily_feed190 is not None else {}),fixture_identities=identities,fixture_identity_checked_at=staged['checked_at'],fixture_recheck=recheck,history_added=added,review_sha256=review['sha256'],history_sha256=payload_hash(history),fixture_count=len(ids),matched_count=teams['counts'].get('matched',0),production=False,publication_blocked=True)



INPUT_NAMES = ('history.json', 'team_stage5.json', 'dvm_stage3.json', 'league_stage4.json')


def validate_receipt(receipt):
    """Validate the recorded calculation inputs and outputs; not a live authorization."""
    from v20_motor_inputs import MotorInputs
    if receipt.get('schema') != 1 or set(receipt) != {'schema','inputs','output','sha256'}:
        raise ValueError('Invalid current execution receipt')
    body = {k:v for k,v in receipt.items() if k != 'sha256'}
    if payload_hash(body) != receipt['sha256']:
        raise ValueError('Current receipt digest mismatch')
    data, output = receipt['inputs'], receipt['output']
    if set(data) != set(INPUT_NAMES): raise ValueError('Missing or unexpected calculation input')
    gate = MotorInputs(*(data[n] for n in INPUT_NAMES))
    meta = output['current_input']
    if any(output.get(k) is not v for k,v in {'production':False,'live_verified':False,'publication_blocked':True}.items()):
        raise ValueError('Unsafe current output')
    if meta.get('production') is not False or meta.get('publication_blocked') is not True:
        raise ValueError('Unsafe input metadata')
    if (meta['history_sha256'] != payload_hash(data['history.json']) or
        output['as_of'] != gate.now.isoformat() or
        meta['matched_count'] != len(gate.fixtures) or
        meta['fixture_count'] != len(data['team_stage5.json']['rows'])):
        raise ValueError('Calculation input mismatch')
    teams=data['team_stage5.json']
    opted='history_view190' in teams
    if opted!=('daily_feed190' in meta) or opted!=(teams.get('owner_scope190') is True):
        raise ValueError('Daily history view and owner scope mismatch')
    if opted:
        info=meta['daily_feed190']; marker=teams['history_view190']
        if info.get('production') is not False or info.get('publication_blocked') is not True or info.get('live_verified') is not False or info.get('review_sha256')!=meta['review_sha256'] or meta.get('effective_history_sha256')!=marker['effective_sha256'] or utc(info['checked_at'])>gate.now:
            raise ValueError('Daily feed receipt mismatch')
        if info.get('scope_version') in (191,192):
            from v20_owner_routes191 import daily_routes
            from v20_daily_ingest190 import owner_audit
            from v20_hades_routes192 import daily_routes192
            routes=daily_routes192() if info.get('scope_version')==192 else daily_routes()
            if info.get('owner_audit')!=owner_audit(routes) or info.get('league_count')!=len(routes) or set(info.get('route_windows',{}))!=set(routes) or info.get('day_queries')!=sum(len(w['days']) for w in info['route_windows'].values()):raise ValueError('All-owner feed scope mismatch')
    if 'fixture_coverage193' in meta:
        from v20_fixture_scope193 import validate_scope
        coverage=validate_scope(meta['fixture_coverage193'])
        if not opted or meta['daily_feed190'].get('scope_version')!=192:
            raise ValueError('Fixture coverage requires 192 daily feed')
        if any(r['league'] not in coverage['verified'] for r in teams['rows']):
            raise ValueError('Unverified fixture league in calculation')
        counts=(meta.get('fixture_recheck') or {}).get('counts',{})
        if any(counts.get(k)!=0 for k in ('changed','missing','expired','new')):
            raise ValueError('Fixture coverage recheck incomplete')
    if 'fixture_identities' in meta:
        import re
        identities=meta['fixture_identities']
        if not isinstance(identities,dict) or set(identities)!=set(gate.fixtures) or utc(meta['fixture_identity_checked_at'])!=gate.now:
            raise ValueError('Source identity coverage/time mismatch')
        for ident,r in identities.items():
            f=gate.fixtures[ident]
            if not isinstance(r,dict) or r.get('provider')!='ESPN' or r.get('publish') is not False or r.get('event_id')!=ident or r.get('league')!=f['lig'] or utc(r['kickoff'])!=utc(f['tarih']):
                raise ValueError('Source fixture identity mismatch')
            if any(not isinstance(r.get(k),str) or not re.fullmatch(r'[0-9]{1,20}',r[k]) for k in ('event_id','home_team_id','away_team_id')) or r['home_team_id']==r['away_team_id']:
                raise ValueError('Source provider team IDs invalid')
            if any(not isinstance(r.get(k),str) or not r[k].strip() for k in ('home','away')):
                raise ValueError('Source team names invalid')
    if output['window'] not in (90,150,180): raise ValueError('Invalid window')
    rows = output['rows']
    if sorted(r['id'] for r in rows) != sorted(gate.fixtures): raise ValueError('Output fixture mismatch')
    for row in rows:
        if row['fixture'] != gate.fixtures[row['id']] or any(p.get('publish') is not False for p in row['predictions'].values()):
            raise ValueError('Unsafe or mismatched output row')
        if opted:
            from motor_ulke_filtresi import DAGILIM,sahip
            if any(n in DAGILIM and n!=sahip(row['fixture']['lig']) for n in row['predictions']):
                raise ValueError('Outside owner output')
    return receipt


def make_receipt(data, meta, result):
    body = dict(schema=1, inputs=data, output=dict(result,current_input=meta))
    return validate_receipt(dict(body, sha256=payload_hash(body)))


def check_history_continuity(previous, history, now):
    """Prior receipts are evidence only: all retained matches must be rederived."""
    validate_receipt(previous)
    if utc(previous['output']['as_of']) >= now:
        raise ValueError('Prior calculation must be older')
    old = {key(r): r for r in previous['inputs']['history.json']}
    new = {key(r): r for r in history}
    if len(old) != len(previous['inputs']['history.json']) or len(new) != len(history):
        raise ValueError('Duplicate history in receipt')
    if any(new.get(k) != r for k,r in old.items()):
        raise ValueError('Previously calculated history lost or changed; reconcile before continuing')
    return len(old), len(new)-len(old)


def check_continuity(previous, current):
    validate_receipt(current)
    old_daily=previous['output'].get('current_input',{}).get('daily_feed190',{})
    new_daily=current['output'].get('current_input',{}).get('daily_feed190',{})
    if old_daily.get('scope_version')==192 and new_daily.get('scope_version')!=192:
        raise ValueError('Salvador daily mode cannot be dropped')
    if old_daily.get('scope_version')==191 and new_daily.get('scope_version') not in (191,192):
        raise ValueError('All-owner daily mode cannot be dropped')
    if 'daily_feed190' in previous['output'].get('current_input',{}) and 'daily_feed190' not in current['output'].get('current_input',{}):
        raise ValueError('Daily feed mode cannot be dropped from durable state')
    return check_history_continuity(previous,current['inputs']['history.json'],utc(current['output']['as_of']))

def run_lock_rehearsal(receipt, now, evidence=None):
    """Return diagnostic evidence only, bound to the exact receipt."""
    from v20_lock_rehearsal import rehearse
    report = dict(rehearse(receipt, now), receipt_sha256=receipt["sha256"])
    if evidence is not None:
        report["independent_calculation"] = evidence
    from v20_current_readiness import assess_current
    report["release_readiness"] = assess_current(receipt, report, now)
    return report

def initial_review194(directory, now, *, state_out=None):
    """Explicit seed-only first start, no existing review or state may be discarded."""
    from pathlib import Path
    from v20_hades_routes192 import validate_seed
    from v20_transfer189 import review_bank
    directory=Path(directory)
    protected=[directory/NAME,directory/'current_state.json']
    if state_out is not None:
        protected.append(Path(state_out))
    if any(p.exists() or p.is_symlink() for p in protected):
        raise ValueError('Existing state/review found; restore instead of bootstrapping')
    seed_path=directory/'verified_review192.json'
    if not seed_path.is_file() or seed_path.is_symlink():
        raise ValueError('Missing verified seed')
    import json
    seed=json.loads(seed_path.read_text(encoding='utf-8'))
    validate_seed(seed)
    checked=utc(seed['checked_at'])
    from datetime import timedelta
    if not timedelta(0)<=now-checked<=timedelta(days=7):
        raise ValueError('Verified seed out of recovery window; recover before bootstrapping')
    # The seed will be independently verified by daily update before a single
    # record is committed. Its empty predecessor exists only in memory.
    return review_bank([],now)


def main():
    import argparse, json
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument('--bootstrap-hades194',action='store_true',help='Explicit fresh seed-only bootstrap; never replaces prior state')
    parser.add_argument('--hades-feed192',action='store_true',help='Opt-in independently verified Salvador recovery and daily continuation (offline only)')
    parser.add_argument('--owner-feed191',action='store_true',help='Opt-in daily representative routes for all ten main owners (offline only)')
    parser.add_argument('--daily-feed190',action='store_true',help='Opt-in verified 21-league daily update, offline only')
    parser.add_argument('--previous-receipt', type=Path)
    parser.add_argument('--previous-state', type=Path)
    parser.add_argument('--state-out', type=Path) 
    from v20_owner_review187 import OPTIONS, review_scope
    scope_group=parser.add_mutually_exclusive_group()
    scope_group.add_argument('--expanded-leagues', action='store_true', help='Use expanded fixture scope; fail closed on source errors')
    scope_group.add_argument('--owner-review', choices=OPTIONS, help='Use explicit owner review scope only')
    parser.add_argument("--lock-rehearsal", action="store_true", help="Exercise temporary ledger; never publish")
    parser.add_argument("--fixture-binding-rehearsal", action="store_true", help="Verify provider identity and rehearse bound locks; never publish")
    parser.add_argument("--verify-calculation", action="store_true", help="Recompute receipt independently; never publish")
    args = parser.parse_args()
    if args.fixture_binding_rehearsal and not args.verify_calculation: parser.error("Fixture binding requires independent calculation verification")
    if args.bootstrap_hades194 and (not args.hades_feed192 or not args.verify_calculation or args.previous_state is not None or args.previous_receipt is not None or args.owner_review or args.expanded_leagues):
        parser.error("Seed-only bootstrap requires 192 full scope, independent calculation and no prior state inputs")
    from v20_acceptance_runner import CONTRACTS
    guard()
    with workspace_lock(OUT):
        manifest,data=load_snapshot(OUT/'offline_snapshot.zip',CONTRACTS)
        now=datetime.now(timezone.utc)
        if utc(data['team_stage5.json']['as_of'])>now: raise ValueError('Future snapshot')
        review=initial_review194(OUT,now,state_out=args.state_out) if args.bootstrap_hades194 else read('v20_data/'+NAME)
        from v20_durable_state import load_state, make_state, check_review_continuity, commit_checkpoint
        previous=None
        checkpoint=OUT/'current_state.json'
        if checkpoint.is_symlink(): raise ValueError('Unsafe local checkpoint')
        if checkpoint.exists() and args.previous_state is None and args.previous_receipt is None:
            args.previous_state=checkpoint
        if args.previous_state is not None:
            if args.previous_receipt is not None: raise ValueError('Select only one prior state')
            state=load_state(args.previous_state)
            check_review_continuity(state['review'],review)
            previous=state['receipt']
        elif args.previous_receipt is not None:
            if args.previous_receipt.is_symlink(): raise ValueError('Unsafe prior receipt')
            previous=json.loads(args.previous_receipt.read_text())
        bank=read('dunya_veri_merkezi/veri_bankasi.json')
        daily=None
        previous_daily=previous['output']['current_input'].get('daily_feed190',{}) if previous else {}
        hades=args.hades_feed192 or previous_daily.get('scope_version')==192
        all_owners=hades or args.owner_feed191 or previous_daily.get('scope_version')==191
        if args.daily_feed190 or all_owners or previous_daily:
            from v20_daily_ingest190 import update
            seed=read('v20_data/verified_review192.json' if hades else 'v20_data/verified_review191.json' if all_owners else 'v20_data/verified_review189.json')
            start=utc(previous['output']['current_input']['daily_feed190']['checked_at']) if previous and 'daily_feed190' in previous['output']['current_input'] else utc(seed['checked_at'])
            review,daily=update(review,seed,data['history.json'],bank,now,start,owner_feed191=all_owners,hades_feed192=hades,previous_routes=previous_daily.get('owner_audit',{}).get('routes'))
            # Calculation time must follow completed source verification.
            now=datetime.now(timezone.utc)
        scope={'leagues':review_scope(args.owner_review)} if args.owner_review else {'leagues': __import__('v20_fixture_coverage').scope(), 'expanded': True} if args.expanded_leagues else {}
        if daily is not None and not scope:
            from v20_owner_review187 import CANDIDATES
            if hades:
                from v20_hades_routes192 import fixture_routes192
                scope={'leagues':fixture_routes192(),'expanded':True,'coverage193':True}
            elif all_owners:
                from v20_owner_routes191 import fixture_routes
                scope={'leagues':fixture_routes(),'expanded':True}
            else:
                scope={'leagues':tuple(dict.fromkeys(LEAGUES+CANDIDATES))}
        current,meta=prepare(data['history.json'],review,bank,read('dogrulanmis_aliaslar.json'),now,daily_feed190=daily,recheck_clock=lambda:datetime.now(timezone.utc),**scope)
        if previous is not None:
            retained, added=check_history_continuity(previous,current['history.json'],now)
            print('Prior history retained:',retained,'new:',added)
        result=calculate_data(manifest,current,180)
        receipt=make_receipt(current,meta,result)
        evidence = None
        if args.verify_calculation:
            from v20_receipt_recompute import verify_calculation
            evidence = verify_calculation(receipt)
        rehearsal = run_lock_rehearsal(receipt, datetime.now(timezone.utc), evidence) if args.lock_rehearsal else None
        bound_report=None
        if args.fixture_binding_rehearsal:
            from v20_fixture_bindings185 import rehearse_bound
            bound_report=rehearse_bound(receipt,evidence,datetime.now(timezone.utc))
        panel=None
        if hades and evidence is not None and 'fixture_coverage193' in meta:
            from v20_current_panel193 import build_panel
            panel=build_panel(receipt,evidence)
        state=make_state(review,receipt)
        guard()
        commit_checkpoint(checkpoint,state)
        if daily is not None:
            write(OUT/NAME,review)
            write(OUT/'daily_feed190_report.json',daily)
        write(OUT/'current_offline_execution.json',receipt)
        if panel is not None:
            from v20_current_panel193 import FILE as PANEL_FILE
            write(OUT/PANEL_FILE,panel)
        if rehearsal is not None:
            write(OUT/'current_lock_rehearsal.json', rehearsal)
        if bound_report is not None:
            write(OUT/'fixture_binding185_report.json',bound_report)
        if args.state_out is not None and args.state_out.resolve()!=checkpoint.resolve():
            commit_checkpoint(args.state_out,state)
if __name__=='__main__': main()
