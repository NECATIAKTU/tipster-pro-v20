"""Bounded Salvador archive recovery with fresh independent provider verification.

No edits to source archives, original engines or production locks.
"""
import argparse,json,re
from datetime import datetime,timedelta,timezone,date
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from v20_provider_calendar188 import provider_day,ESPN_ZONE
from v20_provider_probe import fetch,LIMIT,failure_kind
from v20_daily_source188 import BASE,day_response,fixture_detail
from v20_history_staging import stage
from v20_transfer189 import entries as daily_entries,independent,digest,review_row,review_bank,near
from v20_kabul import read,write,OUT,utc,key,normalize
from v20_ingest_commit import identity,payload_hash
from v20_dvm_gate import blocked_keys,is_blocked
from v20_verified_history import build
from v20_verified_execution import overlay
from v20_durable_state import check_review_continuity
from v20_security import guard
from v20_run_lock import workspace_lock
from v20_owner_audit191 import calculate_one
from motor_ulke_filtresi import sahip

LEAGUE='slv.1'
TARGET=('7229','131295')
MIN_LEAGUE=30
MIN_TEAM=5
MAX_DAYS=90
WINDOW=6

def window_entries(first,last,now,get=fetch):
    if last<first or (last-first).days>=WINDOW or last>provider_day(now):
        raise ValueError('Invalid archive window')
    url=f'{BASE}/{LEAGUE}/scoreboard?dates={first:%Y%m%d}-{last:%Y%m%d}&limit=500'
    try:
        raw=get(url)
        if not isinstance(raw,bytes) or len(raw)>LIMIT:raise ValueError('Invalid response size')
        obj=json.loads(raw)
        if not any(l.get('slug')==LEAGUE for l in obj['leagues']):raise ValueError('League not confirmed')
        events=obj['events']
        if not isinstance(events,list) or len(events)>=500:raise ValueError('Truncated response')
        ids=set()
        for e in events:
            eid=str(e['id'])
            if eid in ids or not re.fullmatch('[0-9]{1,20}',eid):raise ValueError('Duplicate/invalid event ID')
            ids.add(eid)
            if not first<=provider_day(e['date'])<=last:raise ValueError('Out-of-window source event')
        end=min(now,datetime.combine(last+timedelta(days=1),datetime.min.time(),tzinfo=ESPN_ZONE).astimezone(timezone.utc))
        parsed=stage(LEAGUE,end,7,lambda _:raw)
        if parsed['status']!='REVIEW_REQUIRED':raise ValueError('History schema rejected')
        index={str(e['id']):e for e in events}
        rows=[]
        for r in parsed['matches']:
            teams={t['homeAway']:t['team'] for t in index[r['event_id']]['competitions'][0]['competitors']}
            rows.append(dict(r,home_team_id=str(teams['home']['id']),away_team_id=str(teams['away']['id']),scoreboard_sha256=digest(raw)))
        return dict(first=first.isoformat(),last=last.isoformat(),status='OK',mode='range',event_count=len(events),rows=rows)
    except Exception as range_error:
        rows=[];n=0
        for i in range((last-first).days+1):
            day=first+timedelta(days=i)
            try:
                result,count=daily_entries(LEAGUE,day,now,get);rows.extend(result);n+=count
            except Exception as exc:return dict(first=first.isoformat(),last=last.isoformat(),status='FAILED',mode='daily_fallback',error_kind=failure_kind(exc),error=str(exc)[:200],rows=[])
        return dict(first=first.isoformat(),last=last.isoformat(),status='OK',mode='daily_fallback',range_error=str(range_error)[:160],event_count=n,rows=rows)

def sample_depth(rows):
    return dict(league=len(rows),target_team_counts={t:sum(t in (r['home_team_id'],r['away_team_id']) for r in rows) for t in TARGET})

def sufficient(rows):
    depth=sample_depth(rows)
    return depth['league']>=MIN_LEAGUE and min(depth['target_team_counts'].values())>=MIN_TEAM

def provider_scan(now,get=fetch,progress=None,max_days=MAX_DAYS):
    if type(max_days) is not int or not WINDOW<=max_days<=MAX_DAYS:raise ValueError('Invalid days')
    last=provider_day(now);windows=[];seen=set();rows=[]
    remaining=max_days
    while remaining>0:
        batch=[]
        for _ in range(4):
            if remaining<=0:break
            length=min(WINDOW,remaining);first=last-timedelta(days=length-1)
            batch.append((first,last));last=first-timedelta(days=1);remaining-=length
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda p:window_entries(*p,now,get),batch))
        for w in results:
            windows.append(w)
            if w['status']!='OK':continue
            for r in w['rows']:
                eid=identity(r)
                if eid in seen:raise ValueError('Duplicate provider event across archive windows')
                seen.add(eid);rows.append(r)
        if progress:progress(windows,sample_depth(rows))
        if sufficient(rows):break
    return windows,rows

def verify_records(rows,history,bank,now,get=fetch,progress=None):
    """Independently verify every proposed result, retain only unambiguous rows."""
    blocked=blocked_keys(bank)
    retained=[];held=[];known=0
    ids=Counter(identity(r) for r in rows)
    def check(row):
        try:
            if row['lig']!=LEAGUE or utc(row['tarih'])>=now or ids[identity(row)]!=1:raise ValueError('Wrong/duplicate event')
            if is_blocked(row['event_id'],row,blocked):raise ValueError('DVM quarantine')
            record=review_row(row);review_bank([record],now)
            collisions=[r for r in history if near(row,r)]
            if collisions:
                if len(collisions)==1 and key(collisions[0])==key(row) and (collisions[0]['ev_gol'],collisions[0]['dep_gol'])==(row['ev_gol'],row['dep_gol']):return row,None,None,'ALREADY_PRESENT'
                raise ValueError('Archive collision')
            raw=independent(row,now,get)
            return row,record,raw,None
        except Exception as exc:return row,None,None,str(exc)[:200]
    evidence=[];cache={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for n,(r,record,raw,error) in enumerate(pool.map(check,rows),1):
            if error=='ALREADY_PRESENT':known+=1
            elif error:held.append(dict(event_id=r['event_id'],home=r['ev'],away=r['dep'],reason=error))
            else:
                retained.append(record);cache[f"{BASE}/{LEAGUE}/summary?event={record['event_id']}"]=raw
                evidence.append(dict(event_id=record['event_id'],scoreboard_sha256=r['scoreboard_sha256'],summary_sha256=digest(raw)))
            if progress and (n%10==0 or n==len(rows)):progress(n,len(rows),len(retained),len(held))
    # Check all new rows against each other; do not guess conflicting identities.
    for i,r in enumerate(retained):
        if any(near(r,s) for s in retained[:i]):raise ValueError('New match/day collision')
    bank_review=review_bank(sorted(retained,key=identity),now)
    candidate=build(bank_review,history,bank,now,lambda url:cache[url])
    if candidate['rejected']:raise ValueError('Verified candidate rejected')
    effective,added,deferred=overlay(history,candidate,now)
    if deferred or added!=len(retained):raise ValueError('Unexpected verified transfer count')
    return bank_review,effective,evidence,held,known

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--days',type=int,default=MAX_DAYS);a=p.parse_args()
    guard()
    with workspace_lock(OUT):
        previous=read('v20_data/verified_history191_effective.json');prior=read('v20_data/verified_review191.json');bank=read('dunya_veri_merkezi/veri_bankasi.json')
        history=previous['records'];now=datetime.now(timezone.utc)
        if previous['history_sha256']!=payload_hash(history) or previous['review_sha256']!=prior['sha256']:raise ValueError('Previous evidence mismatch')
        if any(r['lig']==LEAGUE for r in history):raise ValueError('Expected original Salvador coverage gap')
        if sahip(LEAGUE)!='HADES X':raise ValueError('Wrong league owner')
        windows,rows=provider_scan(now,progress=lambda w,d:print('Scan',len(w),'windows',d,flush=True),max_days=a.days)
        print('Candidate count',len(rows),flush=True)
        review,effective,evidence,held,known=verify_records(rows,history,bank,now,progress=lambda n,t,v,h:print('Verified',n,'/',t,'accepted',v,'held',h,flush=True))
        new_seed=review_bank(sorted(prior['records']+review['records'],key=identity),now)
        check_review_continuity(prior,new_seed)
        depth=sample_depth(review['records'])
        report=dict(production=False,publication_blocked=True,live_verified=False,checked_at=now.isoformat(),league=LEAGUE,owner='HADES X',window_count=len(windows),successful_windows=sum(w['status']=='OK' for w in windows),covered_days=sum((date.fromisoformat(w['last'])-date.fromisoformat(w['first'])).days+1 for w in windows if w['status']=='OK'),windows=[{k:v for k,v in w.items() if k!='rows'}|{'candidate_count':len(w['rows'])} for w in windows],candidate_count=len(rows),verified_count=len(review['records']),held=held,known=known,depth=depth,evidence=evidence,review_sha256=new_seed['sha256'],old_effective_sha256=previous['history_sha256'],history_sha256=payload_hash(effective),history_before=len(history),history_after=len(effective),fixture=None)
        f=read('v20_data/owner_hades191_report.json')['salvador_fixture']
        try:
            fixture_detail(f,fetch,lambda:datetime.now(timezone.utc))
            calculation=calculate_one(effective,f,datetime.now(timezone.utc),read('dogrulanmis_aliaslar.json'),'HADES X')
            report['fixture']=dict(f,history_status=calculation['status'],calculation=calculation,source_summary_reconfirmed=True)
        except Exception as e:report['fixture']=dict(f,history_status='REJECTED',reason=str(e)[:200])
        write(OUT/'hades_history192_report.json',report)
        write(OUT/'verified_review192.json',new_seed)
        write(OUT/'verified_history192_effective.json',dict(production=False,publication_blocked=True,live_verified=False,checked_at=now.isoformat(),base_sha256=previous['base_sha256'],previous_effective_sha256=previous['history_sha256'],review_sha256=new_seed['sha256'],history_sha256=payload_hash(effective),records=effective))
    print('Complete',report['verified_count'],depth,report['fixture']['history_status'],flush=True)
if __name__=='__main__':main()
