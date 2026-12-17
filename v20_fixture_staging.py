"""Explicit, read-only ESPN fixture staging. No production or archive writes."""
import argparse, json, re
from datetime import datetime, timezone, timedelta
from v20_provider_probe import fetch, LIMIT
from v20_kabul import utc, norm, write, OUT
from v20_team_identity import canonical
from v20_provider_calendar188 import provider_day,provider_days
from v20_security import guard
from v20_run_lock import workspace_lock
from v20_recovery_scope import RECOVERY_LEAGUES
from v20_owner_review187 import CANDIDATES, OPTIONS, review_scope

# Initial scope: known Aslan countries plus existing local fixture leagues.
LEAGUES = ('eng.1','eng.2','ger.1','ger.2','ger.3','tur.1','tur.2','gre.1','pol.1','rsa.1')

ALLOWED_LEAGUES = tuple(dict.fromkeys(LEAGUES + RECOVERY_LEAGUES + CANDIDATES))

def stage(league, now, get=fetch, *, expanded=False):
    allowed=ALLOWED_LEAGUES
    if expanded:
        from v20_fixture_coverage import scope
        allowed=scope(recovery=True)
    if league not in allowed or now.utcoffset()!=timedelta(0): raise ValueError('Invalid league or UTC reference')
    until=now+timedelta(days=7)
    url=f'https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard?dates={provider_day(now):%Y%m%d}-{provider_day(until):%Y%m%d}&limit=500'
    raw=get(url)
    if len(raw)>LIMIT: raise ValueError('Response too large')
    obj=json.loads(raw)
    if not any(x.get('slug')==league for x in obj['leagues']): raise ValueError('League not confirmed')
    events=obj['events']
    if not isinstance(events,list) or len(events)>=500: raise ValueError('Invalid or potentially truncated response')
    rows=[]; rejected=[]; seen=set()
    for e in events:
        try:
            ident=str(e['id']); comps=e['competitions']
            if not re.fullmatch(r'[0-9]{1,20}',ident) or len(comps)!=1 or str(comps[0]['id'])!=ident: raise ValueError('Event identity')
            if ident in seen: raise ValueError('Duplicate event identity')
            seen.add(ident); c=comps[0]; status=c['status']['type']
            if type(status.get('completed')) is not bool or not isinstance(status.get('name'),str) or not status['name'].startswith('STATUS_'): raise ValueError('Invalid status schema')
            if status.get('completed') is not False or status.get('name')!='STATUS_SCHEDULED': raise ValueError('Not scheduled')
            kickoff=utc(c['date'])
            if utc(e['date'])!=kickoff: raise ValueError('Inconsistent kickoff')
            if not now<kickoff<=until: raise ValueError('Outside requested window')
            teams=c['competitors']
            if len(teams)!=2 or {t['homeAway'] for t in teams}!={'home','away'}: raise ValueError('Team roles')
            by={t['homeAway']:t['team'] for t in teams}; home,away=[canonical(league,by[k]['displayName']) for k in ('home','away')]
            ids=[str(by[k]['id']) for k in ('home','away')]
            if not home.strip() or not away.strip() or norm(home)==norm(away) or ids[0]==ids[1] or any(not re.fullmatch(r'[0-9]{1,20}',i) for i in ids): raise ValueError('Team identity')
            rows.append(dict(league=league,event_id=ident,home=home,away=away,home_team_id=ids[0],away_team_id=ids[1],kickoff=kickoff.isoformat(),publish=False))
        except (ValueError,KeyError,TypeError,AttributeError) as exc: rejected.append({'event_id':str(e.get('id','')) if isinstance(e,dict) else '', 'reason':str(exc)})
    # Duplicate IDs are ambiguous, even if the first occurrence looked valid.
    duplicates={r['event_id'] for r in rejected if r['reason']=='Duplicate event identity'}
    rows=[r for r in rows if r['event_id'] not in duplicates]
    # Ordinary non-target statuses and window boundaries are not corrupt records.
    errors=[r for r in rejected if r['reason'] not in ('Not scheduled', 'Outside requested window')]
    return {'league':league,'status':'FAILED' if errors else 'REVIEW_REQUIRED','fixtures':[] if errors else rows,'rejected':rejected}

def stage_daily(league, now, get=fetch, *, expanded=False):
    """Fallback to daily requests when a range fails; never accept partial coverage."""
    try:
        result=stage(league,now,get,expanded=expanded)
        if result['status']!='FAILED': return result
    except Exception:
        pass
    def daily_get(url):
        merged=None
        for provider_date in provider_days(now,now+timedelta(days=7)):
            day=provider_date.strftime('%Y%m%d')
            raw=get(url.split('?')[0]+'?dates='+day+'&limit=500')
            if len(raw)>LIMIT: raise ValueError('Daily response too large')
            obj=json.loads(raw)
            if not any(x.get('slug')==league for x in obj['leagues']): raise ValueError('Daily league not confirmed')
            events=obj['events']
            if not isinstance(events,list) or len(events)>=500: raise ValueError('Daily response truncated')
            if any(provider_day(e['date'])!=provider_date for e in events):raise ValueError('Daily event date mismatch')
            if merged is None: merged={'leagues':obj['leagues'],'events':[]}
            merged['events'].extend(events)
        return json.dumps(merged).encode()
    result=stage(league,now,daily_get,expanded=expanded)
    result['request_mode']='daily_fallback'
    return result

def report(leagues,now,get=fetch, *, expanded=False):
    from concurrent.futures import ThreadPoolExecutor
    def collect(league):
        try: return stage_daily(league,now,get,expanded=expanded)
        except Exception as exc: return {'league':league,'status':'FAILED','error':str(exc)[:300],'fixtures':[]}
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(collect,leagues))
    return {'checked_at':now.isoformat(),'production':False,'live_verified':False,'publication_blocked':True,'leagues':results}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--league',choices=ALLOWED_LEAGUES,action='append'); p.add_argument('--owner-review',choices=OPTIONS); args=p.parse_args()
    if args.owner_review and args.league:p.error('Select only one review scope')
    guard()
    with workspace_lock(OUT):
        result=report(review_scope(args.owner_review) if args.owner_review else args.league or LEAGUES,datetime.now(timezone.utc)); write(OUT/'fixture_staging_stage6.json',result); guard()
    print(json.dumps(result,ensure_ascii=False))
    if any(r['status']=='FAILED' for r in result['leagues']): raise SystemExit(1)
if __name__=='__main__': main()
