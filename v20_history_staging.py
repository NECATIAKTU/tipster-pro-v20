"""Read-only ESPN completed-match staging; never promotes records automatically."""
import argparse, json, re
from datetime import datetime, timezone, timedelta
from v20_fixture_staging import LEAGUES, ALLOWED_LEAGUES
from v20_owner_routes191 import review_leagues
from v20_owner_review187 import OPTIONS, review_scope
from v20_provider_probe import fetch, LIMIT
from v20_kabul import utc, norm, write, OUT, key, read
from v20_team_identity import canonical
from v20_regulation_status188 import regulation_final
from v20_provider_calendar188 import provider_day,provider_days
from v20_security import guard
from v20_run_lock import workspace_lock


def stage(league, now, days=7, get=fetch):
    if league not in review_leagues() or type(days) is not int or not 1 <= days <= 7 or now.utcoffset() != timedelta(0):
        raise ValueError('Invalid league, UTC or window')
    start=now-timedelta(days=days)
    url=f'https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard?dates={provider_day(start):%Y%m%d}-{provider_day(now):%Y%m%d}&limit=500'
    raw=get(url)
    if len(raw)>LIMIT: raise ValueError('Response too large')
    obj=json.loads(raw)
    if not any(x.get('slug')==league for x in obj['leagues']): raise ValueError('League not confirmed')
    events=obj['events']
    if not isinstance(events,list) or len(events)>=500: raise ValueError('Invalid or potentially truncated response')
    rows=[]; rejected=[]; seen=set(); duplicates=set()
    for e in events:
        ident=''
        try:
            ident=str(e['id'])
            if not re.fullmatch(r'[0-9]{1,20}',ident): raise ValueError('Invalid event identity')
            if ident in seen:
                duplicates.add(ident); raise ValueError('Duplicate event identity')
            seen.add(ident)
            comps=e['competitions']
            if len(comps)!=1 or str(comps[0]['id'])!=ident: raise ValueError('Competition identity')
            c=comps[0]; status=c['status']['type']
            if type(status.get('completed')) is not bool or not isinstance(status.get('name'),str) or not status['name'].startswith('STATUS_'): raise ValueError('Invalid status schema')
            if not regulation_final(c['status']): raise ValueError('Not confirmed final')
            kickoff=utc(c['date'])
            if utc(e['date'])!=kickoff: raise ValueError('Inconsistent kickoff')
            if not start<=kickoff<now: raise ValueError('Outside requested window')
            teams=c['competitors']
            if len(teams)!=2 or {t['homeAway'] for t in teams}!={'home','away'}: raise ValueError('Team roles')
            by={t['homeAway']:t for t in teams}
            h,a=(by[k] for k in ('home','away'))
            names=[canonical(league,t['team']['displayName']) for t in (h,a)]
            ids=[str(t['team']['id']) for t in (h,a)]
            if any(not n.strip() for n in names) or norm(names[0])==norm(names[1]) or ids[0]==ids[1] or any(not re.fullmatch(r'[0-9]{1,20}',i) for i in ids): raise ValueError('Team identity')
            scores=[str(t['score']) for t in (h,a)]
            if any(not re.fullmatch(r'[0-9]{1,2}',s) or int(s)>30 for s in scores): raise ValueError('Score invalid')
            rows.append(dict(lig=league,event_id=ident,ev=names[0],dep=names[1],tarih=kickoff.isoformat(),ev_gol=int(scores[0]),dep_gol=int(scores[1]),kaynaklar=['ESPN'],publish=False))
        except (ValueError,KeyError,TypeError,AttributeError) as exc: rejected.append({'event_id':ident,'reason':str(exc)})
    # Ordinary non-target statuses and window boundaries are not corrupt records.
    errors=[r for r in rejected if r['reason'] not in ('Not confirmed final', 'Outside requested window')]
    return {'league':league,'status':'FAILED' if errors else 'REVIEW_REQUIRED','matches':[] if errors else [r for r in rows if r['event_id'] not in duplicates],'rejected':rejected}


def stage_daily(league, now, days=7, get=fetch):
    """Retry failed date ranges as individual provider dates; refuse incomplete windows."""
    if league not in review_leagues() or type(days) is not int or not 1 <= days <= 7 or now.utcoffset() != timedelta(0):
        raise ValueError('Invalid league, UTC or window')
    try:
        result=stage(league,now,days,get)
        if result['status']=='REVIEW_REQUIRED':
            result['request_mode']='range'
            return result
    except Exception:
        pass
    def daily_get(url):
        merged={'leagues':[{'slug':league}],'events':[]}
        for provider_date in provider_days(now-timedelta(days=days),now):
            day=provider_date.strftime('%Y%m%d')
            raw=get(url.split('?')[0]+'?dates='+day+'&limit=500')
            if len(raw)>LIMIT: raise ValueError('Daily response too large')
            obj=json.loads(raw)
            if not any(x.get('slug')==league for x in obj['leagues']): raise ValueError('Daily league not confirmed')
            events=obj['events']
            if not isinstance(events,list) or len(events)>=500: raise ValueError('Daily response truncated')
            # Never admit a provider response from a different requested date.
            for event in events:
                if provider_day(event['date'])!=provider_date: raise ValueError('Daily event date mismatch')
            merged['events'].extend(events)
        return json.dumps(merged).encode()
    result=stage(league,now,days,daily_get)
    result['request_mode']='daily_fallback'
    return result


def report(leagues,now,history,days=7,get=fetch):
    existing={key(r):r for r in history}; same_day={ (k[0],utc(k[1]).date(),k[2],k[3]) for k in existing }
    results=[]
    for league in leagues:
        try:
            result=stage_daily(league,now,days,get)
            for r in result['matches']:
                k=key(r); old=existing.get(k)
                r['review_status']=('EXACT_EXISTING' if (old['ev_gol'],old['dep_gol'])==(r['ev_gol'],r['dep_gol']) else 'SCORE_CONFLICT') if old else ('TIME_REVIEW' if (k[0],utc(k[1]).date(),k[2],k[3]) in same_day else 'NEW_REVIEW_REQUIRED')
            results.append(result)
        except Exception as exc: results.append({'league':league,'status':'FAILED','error':str(exc)[:300],'matches':[]})
    return {'checked_at':now.isoformat(),'production':False,'live_verified':False,'publication_blocked':True,'promoted':0,'leagues':results}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--league',choices=review_leagues(),action='append'); p.add_argument('--days',type=int,choices=range(1,8),default=7); p.add_argument('--owner-review',choices=OPTIONS); args=p.parse_args()
    if args.owner_review and args.league:p.error('Select only one review scope')
    guard()
    with workspace_lock(OUT):
        history=read('v20_data/history.json')
        result=report(review_scope(args.owner_review) if args.owner_review else args.league or LEAGUES,datetime.now(timezone.utc),history,args.days)
        write(OUT/'history_staging_stage6.json',result); guard()
    print(json.dumps(result,ensure_ascii=False))
    if any(r['status']=='FAILED' for r in result['leagues']): raise SystemExit(1)
if __name__=='__main__': main()
