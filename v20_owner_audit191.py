"""Actual provider identity and leakage-free calculation review, one route per owner."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from v20_owner_routes191 import REPRESENTATIVE,validate_routes,review_leagues,daily_routes,fixture_routes
from v20_kabul import read,write,OUT,utc,key
from v20_transfer189 import entries,independent,digest
from v20_provider_calendar188 import provider_day
from v20_daily_source188 import day_response,fixture_detail
from v20_fixture_staging import stage,ALLOWED_LEAGUES
from v20_provider_probe import fetch
from v20_dvm_gate import blocked_keys,is_blocked
from v20_team_registry import audit as team_audit
from v20_motor_inputs import MotorInputs
from v20_snapshot_execution import calculate_data
from v20_ingest_commit import payload_hash
from v20_security import guard
from v20_run_lock import workspace_lock
from motor_ulke_filtresi import sahip,DAGILIM

def calculate_one(history, row, now, aliases, owner):
    """Pass only past records; future kickoff is the sole non-history row."""
    f=dict(lig_kodu=row['league'],ev_sahibi=row['home'],deplasman=row['away'],tarih=row['kickoff'],durum='SCHEDULED')
    if sahip(f['lig_kodu'])!=owner:raise ValueError('Wrong owner')
    cutoff=utc(row['kickoff'])
    if now>=cutoff:raise ValueError('Invalid calculation reference')
    past=[r for r in history if r['lig']==row['league'] and utc(r['tarih'])<now]
    teams=team_audit(past,{row['event_id']:f},aliases,now)
    teams['owner_scope190']=True
    scope=dict(as_of=now.isoformat(),eligible_fixture_ids=[r['id'] for r in teams['rows']],live_verified=False)
    data={'history.json':past,'team_stage5.json':teams,'dvm_stage3.json':scope,'league_stage4.json':dict(scope)}
    if teams['counts'].get('matched',0)!=1:
        return dict(status='TEAM_REVIEW_REQUIRED',history_count=len(past),team_status=teams['rows'][0]['status'] if teams['rows'] else 'MISSING')
    gate=MotorInputs(past,teams,scope,scope)
    x=gate.get(row['event_id'],180); p=x['history']
    assert all(utc(r['tarih'])<now and r['lig']==row['league'] for r in p)
    result=calculate_data({'run_id':'owner-audit191'},data,180)
    q=result['rows'][0]
    main=[m for m in q['predictions'] if m in DAGILIM]
    if any(m!=owner for m in main):raise ValueError('Outside owner calculation output')
    from v20_goal_choice import choose
    pred=q['predictions'].get(owner)
    return dict(status='OWNER_OUTPUT' if pred else 'OWNER_UNAVAILABLE',history_count=len(p),home_count=sum(row['home'] in (r['ev'],r['dep']) for r in p),away_count=sum(row['away'] in (r['ev'],r['dep']) for r in p),owner_output=bool(pred),main_outputs=main,market_eligible=bool(pred and not pred.get('team_history_insufficient') and pred.get('scope')!='league_only' and choose(pred['probabilities'])!='RISKLI'),unavailable=q['unavailable'] if not pred else {},input_sha256=payload_hash(p),outside_owner_outputs=0)

def historical_candidates(history,league):
    rows=[r for r in history if r['lig']==league]; candidates=[]
    for r in sorted(rows,key=lambda r:r['tarih'],reverse=True):
        t=utc(r['tarih']);p=[x for x in rows if t-timedelta(days=180)<=utc(x['tarih'])<t-timedelta(seconds=1)]
        if len(p)<30 or any(sum(n in (x['ev'],x['dep']) for x in p)<5 for n in (r['ev'],r['dep'])):continue
        if sahip(league)=='ASLAN' and min(sum(x['ev']==r['ev'] for x in p),sum(x['dep']==r['dep'] for x in p))<5:continue
        candidates.append(r)
    return candidates

def audit_owner(owner,league,history,aliases,bank,now,get=fetch):
    past_result=None; attempts=[]; blocked=blocked_keys(bank)
    candidates=historical_candidates(history,league); dates=list(dict.fromkeys(provider_day(r['tarih']) for r in candidates))[:3]
    for day in dates:
        try:
            rows,_=entries(league,day,now,get)
            for r in rows:
                exact=[x for x in candidates if key(x)==key(r) and (x['ev_gol'],x['dep_gol'])==(r['ev_gol'],r['dep_gol'])]
                if len(exact)!=1 or is_blocked(r['event_id'],r,blocked):continue
                raw=independent(r,now,get)
                f=dict(league=league,event_id=r['event_id'],home=r['ev'],away=r['dep'],kickoff=r['tarih'])
                result=calculate_one(history,f,utc(r['tarih'])-timedelta(seconds=1),aliases,owner)
                past_result=dict(f,**result,scoreboard_sha256=r['scoreboard_sha256'],summary_sha256=digest(raw),historical_replay=True,score_excluded_from_input=True)
                if result['status']=='OWNER_OUTPUT':break
            attempts.append(dict(day=day.isoformat(),status='OK',source_finals=len(rows)))
        except Exception as e:attempts.append(dict(day=day.isoformat(),status='FAILED',reason=str(e)[:180]))
        if past_result and past_result['status']=='OWNER_OUTPUT':break
    today=provider_day(now); saturday=today+timedelta(days=(5-today.weekday())%7);sun=saturday+timedelta(days=1)
    live=[]; days=[]; seen=set()
    for day in (saturday,sun):
        try:
            raw,obj,_=day_response(league,day,get)
            f=stage(league,now,lambda _:raw,expanded=league not in ALLOWED_LEAGUES)
            if f['status']!='REVIEW_REQUIRED':raise ValueError('Fixture schema rejected')
            days.append(dict(day=day.isoformat(),status='OK',source_events=len(obj['events']),scheduled=len(f['fixtures'])))
            for r in f['fixtures']:
                if r['event_id'] in seen:raise ValueError('Duplicate fixture')
                seen.add(r['event_id'])
                if len(live)>=2:continue
                try:
                    fixture_detail(r,get,lambda:datetime.now(timezone.utc))
                    if is_blocked(r['event_id'],dict(lig=league,ev=r['home'],dep=r['away'],tarih=r['kickoff']),blocked):raise ValueError('DVM quarantine')
                    result=calculate_one(history,r,now,aliases,owner)
                    live.append(dict(event_id=r['event_id'],home=r['home'],away=r['away'],kickoff=r['kickoff'],**result))
                except Exception as e:live.append(dict(event_id=r['event_id'],status='REJECTED',reason=str(e)[:180]))
        except Exception as e:days.append(dict(day=day.isoformat(),status='FAILED',reason=str(e)[:180]))
    return dict(owner=owner,league=league,packaged_history=sum(r['lig']==league for r in history),historical_attempts=attempts,historical=past_result,upcoming_days=days,upcoming=live,upcoming_source_fixtures=sum(d.get('scheduled',0) for d in days))

def run(history,aliases,bank,now,get=fetch,progress=None):
    validate_routes()
    def one(item):
        o,l=item
        r=audit_owner(o,l,history,aliases,bank,now,get)
        if progress:progress(r)
        return r
    with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(one,REPRESENTATIVE.items()))
    return dict(schema=1,production=False,publication_blocked=True,live_verified=False,checked_at=now.isoformat(),history_sha256=payload_hash(history),history_count=len(history),owners=len(rows),historical_confirmed=sum(r['historical'] is not None and r['historical']['status']=='OWNER_OUTPUT' for r in rows),upcoming_confirmed=sum(any(x['status']=='OWNER_OUTPUT' for x in r['upcoming']) for r in rows),upcoming_fixture_count=sum(r['upcoming_source_fixtures'] for r in rows),upcoming_sample_outputs=sum(x['status']=='OWNER_OUTPUT' for r in rows for x in r['upcoming']),outside_owner_outputs=sum((r['historical'] or {}).get('outside_owner_outputs',0)+sum(x.get('outside_owner_outputs',0) for x in r['upcoming']) for r in rows),routes=rows,daily_route_count=len(daily_routes()),fixture_route_count=len(fixture_routes()),review_route_count=len(review_leagues()))

def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    guard()
    with workspace_lock(OUT):
        data=read('v20_data/verified_history189_effective.json')
        if payload_hash(data['records'])!=data['history_sha256']:raise ValueError('History digest mismatch')
        report=run(data['records'],read('dogrulanmis_aliaslar.json'),read('dunya_veri_merkezi/veri_bankasi.json'),datetime.now(timezone.utc),progress=lambda r:print(r['owner'],r['league'],'historical',(r['historical'] or {}).get('status'),'upcoming',r['upcoming_source_fixtures'],[x['status'] for x in r['upcoming']],flush=True))
        write(OUT/'owner_audit191_report.json',report)
    print('Historical owner outputs',report['historical_confirmed'],'upcoming owner outputs',report['upcoming_confirmed'],flush=True)
if __name__=='__main__':main()
