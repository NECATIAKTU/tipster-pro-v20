"""Read-only single-day source audit for all owner-review routes.

A successful response is not production permission. Empty dates are not failures;
past scheduled events are not results. No provider record is persisted.
"""
import argparse
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone,timedelta,date
from v20_kabul import OUT,utc,write,norm
from v20_owner_review187 import CANDIDATES, OPTIONS, review_scope
from v20_fixture_staging import stage as fixture_stage
from v20_history_staging import stage as history_stage
from v20_provider_probe import fetch,LIMIT,failure_kind
from v20_fixture_bindings185 import stable_id
from v20_results184 import fetch_event
from v20_team_identity import canonical
from v20_provider_calendar188 import provider_day, ESPN_ZONE
from v20_regulation_status188 import regulation_final
from v20_security import guard
from v20_run_lock import workspace_lock
from motor_ulke_filtresi import sahip

BASE='https://site.api.espn.com/apis/site/v2/sports/soccer'
MAX_SUMMARIES_PER_LEAGUE=2

def day_response(league,day,get):
    raw=get(f'{BASE}/{league}/scoreboard?dates={day:%Y%m%d}&limit=500')
    if not isinstance(raw,bytes) or len(raw)>LIMIT:raise ValueError('Invalid daily response size')
    obj=json.loads(raw)
    if not any(l.get('slug')==league for l in obj['leagues']):raise ValueError('League not confirmed')
    events=obj['events']
    if not isinstance(events,list) or len(events)>=500:raise ValueError('Invalid or potentially truncated response')
    statuses=Counter()
    ids=set()
    for ev in events:
        ident=str(ev['id'])
        if not re.fullmatch(r'[0-9]{1,20}',ident) or ident in ids:raise ValueError('Invalid or duplicate event ID')
        ids.add(ident)
        if provider_day(ev['date'])!=day:raise ValueError('Daily event date mismatch')
        c=ev['competitions']
        if len(c)!=1 or str(c[0]['id'])!=ident or utc(c[0]['date'])!=utc(ev['date']):raise ValueError('Competition identity mismatch')
        t=c[0]['status']['type']
        if type(t['completed']) is not bool or not isinstance(t['name'],str) or not t['name'].startswith('STATUS_'):raise ValueError('Invalid status schema')
        statuses[t['name']]+=1
    return raw,obj,statuses

def fixture_detail(r,get,clock):
    if utc(r['kickoff'])<=clock():raise ValueError('Fixture no longer future')
    b=dict(match_id=stable_id(r['league'],r['event_id']),provider='ESPN',event_id=r['event_id'],league=r['league'],home=r['home'],away=r['away'],home_team_id=r['home_team_id'],away_team_id=r['away_team_id'],kickoff=r['kickoff'])
    _,comp,_=fetch_event(b,get)
    t=comp['status']['type']
    if t.get('name')!='STATUS_SCHEDULED' or t.get('completed') is not False or utc(r['kickoff'])<=clock():
        raise ValueError('Fixture no longer independently scheduled')
    return True

def inspect_day(league,day,now,get,packaged,role):
    info=dict(day=day.isoformat(),role=role,status='FAILED',event_count=0,scheduled=0,final=0,archived_exact=0,archived_score_conflict=0,archived_time_conflict=0,archived_not_found=0,status_counts={})
    try:
        raw,obj,statuses=day_response(league,day,get)
        f=fixture_stage(league,now,lambda _:raw)
        # The historical date is an explicit sampling window, not a lock time.
        end=min(now,datetime.combine(day+timedelta(days=1),datetime.min.time(),tzinfo=ESPN_ZONE).astimezone(timezone.utc))
        h=history_stage(league,end,2,lambda _:raw) if day<=now.date() else {'status':'REVIEW_REQUIRED','matches':[]}
        if f['status']=='FAILED' or h['status']=='FAILED':raise ValueError('Existing fixture/history schema gate rejected daily response')
        finals=h['matches']
        same_day=[r for r in packaged if provider_day(r['tarih'])==day] if role=='archive_sample' else []
        # Reconcile only exact canonical team roles; do not fuzzy-match similar names.
        for old in same_day:
            matches=[r for r in finals if norm(canonical(league,r['ev']))==norm(canonical(league,old['ev'])) and norm(canonical(league,r['dep']))==norm(canonical(league,old['dep']))]
            exact=[r for r in matches if utc(r['tarih'])==utc(old['tarih'])]
            if len(exact)==1:
                if (exact[0]['ev_gol'],exact[0]['dep_gol'])==(old['ev_gol'],old['dep_gol']):info['archived_exact']+=1
                else:info['archived_score_conflict']+=1
            elif matches:info['archived_time_conflict']+=1
            else:info['archived_not_found']+=1
        info.update(status='DATA' if obj['events'] else 'EMPTY',event_count=len(obj['events']),scheduled=len(f['fixtures']),final=len(finals),status_counts=dict(statuses))
        return info,f['fixtures']
    except Exception as exc:
        info.update(error_kind=failure_kind(exc),error=str(exc)[:200])
        return info,[]

def audit_league(league,now,packaged,get=fetch,clock=None):
    clock=clock or (lambda:datetime.now(timezone.utc))
    today=provider_day(now)
    saturday=today+timedelta(days=(5-today.weekday())%7)
    samples=[(today,'today')]
    if saturday!=today:samples.append((saturday,'next_saturday'))
    sunday=today+timedelta(days=(6-today.weekday())%7)
    if sunday!=today:samples.append((sunday,'next_sunday'))
    previous=[r for r in packaged if utc(r['tarih'])<now]
    if previous:
        archive_day=max(provider_day(r['tarih']) for r in previous)
        # Guarantee a separate past date, not a repeated query for today.
        if archive_day<today:samples.append((archive_day,'archive_sample'))
    days=[];scheduled={}
    for day,role in samples:
        result,rows=inspect_day(league,day,now,get,packaged,role);days.append(result)
        for row in rows:scheduled[row['event_id']]=row
    checks=[]
    for r in sorted(scheduled.values(),key=lambda x:(utc(x['kickoff']),x['event_id']))[:MAX_SUMMARIES_PER_LEAGUE]:
        try:fixture_detail(r,get,clock);checks.append({'status':'IDENTITY_CONFIRMED'})
        except Exception as exc:checks.append({'status':'REJECTED','error_kind':failure_kind(exc),'error':str(exc)[:200]})
    succeeded=sum(r['status']!='FAILED' for r in days)
    return dict(league=league,owner=sahip(league),status='COMPLETE_SAMPLE' if succeeded==len(days) else 'PARTIAL_SAMPLE' if succeeded else 'UNREACHABLE_SAMPLE',days=days,sampled_days=len(days),successful_days=succeeded,scheduled_count=len(scheduled),final_count=sum(d['final'] for d in days),identity_attempts=len(checks),identity_confirmed=sum(x['status']=='IDENTITY_CONFIRMED' for x in checks),identity_checks=checks,packaged_history_count=len(packaged))

def audit(leagues,now,history,get=fetch,clock=None,progress=None):
    if not leagues or len(set(leagues))!=len(leagues) or any(l not in CANDIDATES for l in leagues):raise ValueError('Invalid review scope')
    if now.utcoffset()!=timedelta(0):raise ValueError('UTC reference required')
    by={l:[r for r in history if r['lig']==l] for l in leagues}
    out={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        fs={pool.submit(audit_league,l,now,by[l],get,clock):l for l in leagues}
        for f in as_completed(fs):
            result=f.result();out[fs[f]]=result
            if progress:progress(result)
    return dict(stage=188,mode='real_read_only_daily_sample',checked_at=now.isoformat(),production=False,publication_blocked=True,live_verified=False,scope=list(leagues),max_summaries_per_league=MAX_SUMMARIES_PER_LEAGUE,routes=[out[l] for l in leagues],note='Sampled daily dates only; not a complete seven-day window. Source event IDs and scores are never stored or promoted; independently confirmed summaries are identity evidence only.')


def recheck_identity_samples(report,now,get=fetch,clock=None,progress=None):
    """Fresh scoreboard + summary after parser repair; preserve prior diagnostic."""
    if report.get('stage')!=188 or report.get('mode')!='real_read_only_daily_sample' or report.get('production') is not False or report.get('publication_blocked') is not True or report.get('live_verified') is not False:
        raise ValueError('Unsafe source report')
    if any(r['league'] not in CANDIDATES for r in report['routes']):raise ValueError('Invalid route')
    clock=clock or (lambda:datetime.now(timezone.utc))
    def one(r):
        candidates={};fresh_days=[]
        for d in r['days']:
            if not d['scheduled']:continue
            i,rows=inspect_day(r['league'],date.fromisoformat(d['day']),now,get,[],d['role'])
            fresh_days.append(dict(day=i['day'],status=i['status'],scheduled=i['scheduled']))
            for row in rows:candidates[row['event_id']]=row
            if len(candidates)>=MAX_SUMMARIES_PER_LEAGUE:break
        checks=[]
        for f in sorted(candidates.values(),key=lambda x:(utc(x['kickoff']),x['event_id']))[:MAX_SUMMARIES_PER_LEAGUE]:
            try:fixture_detail(f,get,clock);checks.append({'status':'IDENTITY_CONFIRMED'})
            except Exception as exc:checks.append({'status':'REJECTED','error_kind':failure_kind(exc),'error':str(exc)[:200]})
        q={'league':r['league'],'prior_attempts':r['identity_attempts'],'prior_confirmed':r['identity_confirmed'],'fresh_days':fresh_days,'attempts':len(checks),'confirmed':sum(c['status']=='IDENTITY_CONFIRMED' for c in checks),'checks':checks}
        return q
    result={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        fs={pool.submit(one,r):r['league'] for r in report['routes']}
        for f in as_completed(fs):
            row=f.result();result[fs[f]]=row
            if progress:progress(row)
    report=dict(report,post_repair_recheck={'checked_at':now.isoformat(),'schema':'exact_singular_or_list','production':False,'publication_blocked':True,'routes':[result[r['league']] for r in report['routes']]})
    return report


def historical_detail(league,row,raw,get):
    """Confirm completed source result on the summary endpoint, with exact provider team IDs."""
    event=next(e for e in json.loads(raw)['events'] if str(e['id'])==row['event_id'])
    teams={x['homeAway']:x for x in event['competitions'][0]['competitors']}
    b=dict(event_id=row['event_id'],league=league,home=row['ev'],away=row['dep'],
           home_team_id=str(teams['home']['team']['id']),away_team_id=str(teams['away']['team']['id']),kickoff=row['tarih'])
    _,comp,verified=fetch_event(b,get)
    if not regulation_final(comp['status']):raise ValueError('Summary result not regulation final')
    scores=[verified[role]['score'] for role in ('home','away')]
    if any(type(x) not in (int,str) or not re.fullmatch(r'[0-9]{1,2}',str(x)) or int(x)>30 for x in scores):raise ValueError('Invalid summary score')
    if [int(x) for x in scores]!=[row['ev_gol'],row['dep_gol']]:raise ValueError('Summary score mismatch')
    return True

def recheck_history_and_dates(report,now,history,get=fetch,clock=None,progress=None):
    """Repeat archive dates and previously rejected dates using repaired provider calendar/status."""
    if report.get('stage')!=188 or report.get('production') is not False or report.get('publication_blocked') is not True or report.get('live_verified') is not False:
        raise ValueError('Unsafe source report')
    clock=clock or (lambda:datetime.now(timezone.utc))
    def one(route):
        league=route['league']
        if league not in CANDIDATES:raise ValueError('Invalid route')
        old=[v for v in history if v['lig']==league and utc(v['tarih'])<now]
        pending=[(date.fromisoformat(d['day']),d['role']) for d in route['days'] if d['status']=='FAILED' and d['role']!='archive_sample']
        if old:
            day=max(provider_day(r['tarih']) for r in old)
            if day<provider_day(now):pending.append((day,'archive_sample'))
        days=[];checks=[];fixtures={}
        for day,role in pending:
            try:
                raw,_,_=day_response(league,day,get)
                i,rs=inspect_day(league,day,now,lambda _:raw,old,role)
                days.append(i)
                for r in rs:fixtures[r['event_id']]=r
                if role!='archive_sample' or i['status']=='FAILED':continue
                end=min(now,datetime.combine(day+timedelta(days=1),datetime.min.time(),tzinfo=ESPN_ZONE).astimezone(timezone.utc))
                h=history_stage(league,end,2,lambda _:raw)
                for row in sorted(h['matches'],key=lambda x:(utc(x['tarih']),x['event_id']))[:MAX_SUMMARIES_PER_LEAGUE]:
                    try:historical_detail(league,row,raw,get);checks.append({'status':'RESULT_CONFIRMED'})
                    except Exception as exc:checks.append({'status':'REJECTED','error_kind':failure_kind(exc),'error':str(exc)[:200]})
            except Exception as exc:
                days.append(dict(day=day.isoformat(),role=role,status='FAILED',event_count=0,scheduled=0,final=0,error_kind=failure_kind(exc),error=str(exc)[:200]))
        fixture_checks=[]
        for r in sorted(fixtures.values(),key=lambda x:(utc(x['kickoff']),x['event_id']))[:MAX_SUMMARIES_PER_LEAGUE]:
            try:fixture_detail(r,get,clock);fixture_checks.append({'status':'IDENTITY_CONFIRMED'})
            except Exception as exc:fixture_checks.append({'status':'REJECTED','error_kind':failure_kind(exc),'error':str(exc)[:200]})
        return dict(league=league,days=days,history_attempts=len(checks),history_confirmed=sum(c['status']=='RESULT_CONFIRMED' for c in checks),history_checks=checks,fixture_attempts=len(fixture_checks),fixture_confirmed=sum(c['status']=='IDENTITY_CONFIRMED' for c in fixture_checks),fixture_checks=fixture_checks)
    out={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        fs={pool.submit(one,r):r['league'] for r in report['routes']}
        for f in as_completed(fs):
            q=f.result();out[fs[f]]=q
            if progress:progress(q)
    return dict(report,calendar_status_recheck=dict(checked_at=now.isoformat(),provider_calendar='America/New_York',actual_kickoff_timezone='UTC',production=False,publication_blocked=True,routes=[out[r['league']] for r in report['routes']]))

def main():
    p=argparse.ArgumentParser();p.add_argument('--owner-review',choices=OPTIONS,default='all');g=p.add_mutually_exclusive_group();g.add_argument('--recheck',action='store_true');g.add_argument('--history-recheck',action='store_true');a=p.parse_args()
    guard()
    history=json.loads((OUT/'history.json').read_text())
    with workspace_lock(OUT):
        if a.history_recheck:
            r=recheck_history_and_dates(json.loads((OUT/'daily_source188_report.json').read_text()),datetime.now(timezone.utc),history,progress=lambda row:print(json.dumps({k:row[k] for k in ('league','history_attempts','history_confirmed','fixture_attempts','fixture_confirmed')}),flush=True))
        elif a.recheck:
            r=recheck_identity_samples(json.loads((OUT/'daily_source188_report.json').read_text()),datetime.now(timezone.utc),progress=lambda row:print(json.dumps({k:row[k] for k in ('league','prior_attempts','prior_confirmed','attempts','confirmed')}),flush=True))
        else:
            r=audit(review_scope(a.owner_review),datetime.now(timezone.utc),history,progress=lambda row:print(json.dumps({k:row[k] for k in ('league','status','sampled_days','successful_days','scheduled_count','final_count','identity_confirmed')}),flush=True))
        guard();write(OUT/'daily_source188_report.json',r)
    print('SOURCE_AUDIT_COMPLETE',flush=True)
if __name__=='__main__':main()
