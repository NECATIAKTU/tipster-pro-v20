"""Fail-closed candidate transfer; never overwrites accepted history or publishes."""
from datetime import datetime, timezone, timedelta
import re
from v20_kabul import OUT, read, write, utc, norm, normalize, key
from v20_fixture_staging import ALLOWED_LEAGUES
from v20_owner_routes191 import review_leagues
from v20_dvm_gate import blocked_keys, is_blocked
from v20_run_lock import workspace_lock
from v20_security import guard

def preview(fixtures, results, history, bank, now):
    reports=((fixtures,'fixtures'),(results,'matches'))
    blocked=blocked_keys(bank)
    existing={key(r):r for r in history}
    day_keys={(k[0],utc(k[1]).date(),k[2],k[3]) for k in existing}
    candidates=[]; rejected=[]; seen=set(); collisions=set()
    for report,kind in reports:
        if report.get('production') is not False or report.get('publication_blocked') is not True:
            raise ValueError('Unsafe staging report')
        age=now-utc(report['checked_at'])
        if not timedelta(0)<=age<=timedelta(hours=2): raise ValueError('Stale staging report')
        leagues=report['leagues']; codes=[r['league'] for r in leagues]
        if not codes or len(set(codes))!=len(codes) or any(c not in review_leagues() for c in codes): raise ValueError('Invalid league scope')
        if any(r['status']!='REVIEW_REQUIRED' for r in leagues): raise ValueError('Incomplete source report')
        for group in leagues:
            for raw in group[kind]:
                ident=str(raw.get('event_id','')); league=group['league']; eid=(league,ident)
                try:
                    if not re.fullmatch(r'[0-9]{1,20}',ident) or raw.get('publish') is not False: raise ValueError('Invalid event or publication flag')
                    if eid in seen: collisions.add(eid); raise ValueError('Duplicate event')
                    seen.add(eid)
                    if kind=='fixtures':
                        if raw['league']!=league: raise ValueError('League mismatch')
                        r=normalize(dict(lig=league,ev=raw['home'],dep=raw['away'],tarih=raw['kickoff'],ev_gol=0,dep_gol=0),'ESPN')
                        if not now<utc(r['tarih'])<=now+timedelta(days=7): raise ValueError('Fixture outside window')
                    else:
                        if raw['lig']!=league: raise ValueError('League mismatch')
                        r=normalize(raw,'ESPN')
                        if not now-timedelta(days=7)<=utc(r['tarih'])<now: raise ValueError('Result outside window')
                    if is_blocked(ident,r,blocked): raise ValueError('Quarantined match')
                    k=key(r); old=existing.get(k)
                    if old:
                        if kind=='matches' and (old['ev_gol'],old['dep_gol'])==(r['ev_gol'],r['dep_gol']): raise ValueError('Already present')
                        raise ValueError('Existing match conflict')
                    if (k[0],utc(k[1]).date(),k[2],k[3]) in day_keys: raise ValueError('Possible kickoff conflict')
                    if kind=='fixtures': r.pop('ev_gol'); r.pop('dep_gol')
                    candidates.append(dict(r,event_id=ident,kind=kind,publish=False))
                except (ValueError,TypeError,KeyError,AttributeError) as exc: rejected.append(dict(league=league,event_id=ident,reason=str(exc)))
    # Different source IDs for the same match must not create duplicate candidates.
    counts={}
    for r in candidates:
        k=(r['lig'],utc(r['tarih']).date(),norm(r['ev']),norm(r['dep']))
        counts[k]=counts.get(k,0)+1
    accepted=[]
    for r in candidates:
        k=(r['lig'],utc(r['tarih']).date(),norm(r['ev']),norm(r['dep']))
        if (r['lig'],r['event_id']) in collisions or counts[k]>1:
            rejected.append(dict(league=r['lig'],event_id=r['event_id'],reason='Ambiguous candidate identity'))
        else: accepted.append(r)
    return dict(checked_at=now.isoformat(),production=False,publication_blocked=True,live_verified=False,promoted=0,candidates=accepted,rejected=rejected)

def main():
    guard()
    with workspace_lock(OUT):
        result=preview(read('v20_data/fixture_staging_stage6.json'),read('v20_data/history_staging_stage6.json'),read('v20_data/history.json'),read('dunya_veri_merkezi/veri_bankasi.json'),datetime.now(timezone.utc))
        guard(); write(OUT/'ingest_preview_stage6.json',result)
    print('Review candidates:',len(result['candidates']))
if __name__=='__main__': main()
