"""Source-verified, isolated history recovery. No production or checkpoint writes."""
import argparse, hashlib, json, re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from v20_daily_source188 import day_response, BASE
from v20_history_staging import stage
from v20_provider_calendar188 import ESPN_ZONE, provider_day, provider_days
from v20_kabul import OUT, read, write, utc, key, norm, normalize
from v20_owner_review187 import CANDIDATES
from v20_provider_probe import fetch, failure_kind
from v20_ingest_commit import payload_hash, identity, NAME, day_identity
from v20_ingest_restore import validate
from v20_verified_history import build
from v20_verified_execution import overlay
from v20_event_probe import verify
from v20_dvm_gate import blocked_keys, is_blocked
from v20_team_identity import canonical
from v20_security import guard
from v20_run_lock import workspace_lock

OLD=dict(lig='arg.1',ev='Rosario Central',dep='Boca Juniors',tarih='2026-12-06T20:00:00+00:00',ev_gol=2,dep_gol=0,kaynaklar=['V18_ESPN'])
RETAIN=dict(OLD,tarih='2026-12-07T01:00:00+00:00',kaynaklar=['MERSIN'])

def digest(raw): return hashlib.sha256(raw).hexdigest()

def entries(league,day,now,get):
    raw,obj,_=day_response(league,day,get)
    end=min(now,datetime.combine(day+timedelta(days=1),datetime.min.time(),tzinfo=ESPN_ZONE).astimezone(timezone.utc))
    parsed=stage(league,end,2,lambda _:raw)
    if parsed['status']!='REVIEW_REQUIRED':raise ValueError('History gate rejected response')
    by={str(e['id']):e for e in obj['events']}
    rows=[]
    for r in parsed['matches']:
        teams={t['homeAway']:t['team'] for t in by[r['event_id']]['competitions'][0]['competitors']}
        rows.append(dict(r,home_team_id=str(teams['home']['id']),away_team_id=str(teams['away']['id']),scoreboard_sha256=digest(raw)))
    return rows,len(obj['events'])

def collect(history,now,get=fetch):
    cutoff=max(utc(r['tarih']) for r in history)
    days=provider_days(cutoff,now)
    def route(league):
        dates=list(days)
        if league=='arg.1' and date(2026,12,6) not in dates:dates.append(date(2026,12,6))
        out=[]
        for day in dates:
            try:
                rows,n=entries(league,day,now,get)
                rows=[r for r in rows if utc(r['tarih'])>=cutoff or (league=='arg.1' and day==date(2026,12,6))]
                out.append(dict(day=day.isoformat(),status='OK',rows=rows,event_count=n))
            except Exception as e:out.append(dict(day=day.isoformat(),status='FAILED',rows=[],error_kind=failure_kind(e),error=str(e)[:200]))
        return dict(league=league,days=out)
    with ThreadPoolExecutor(max_workers=4) as pool:routes=list(pool.map(route,CANDIDATES))
    return dict(checked_at=now.isoformat(),cutoff=cutoff.isoformat(),routes=routes)

def review_row(r):
    return dict({k:r[k] for k in ('lig','event_id','ev','dep','tarih','ev_gol','dep_gol','kaynaklar','publish','home_team_id','away_team_id')},kind='matches')

def review_bank(rows,now):
    return validate(dict(checked_at=now.isoformat(),production=False,publication_blocked=True,live_verified=False,promoted=0,records=rows,sha256=payload_hash(rows)))

def independent(r,now,get):
    url=f"{BASE}/{r['lig']}/summary?event={r['event_id']}"
    raw=get(url)
    query=dict(league=r['lig'],event_id=r['event_id'],home=r['ev'],away=r['dep'],score=[r['ev_gol'],r['dep_gol']],status='PROVIDER_REVIEW_REQUIRED',evidence=[{'kickoff':r['tarih']}],home_team_id=r['home_team_id'],away_team_id=r['away_team_id'])
    result=verify(query,lambda _:raw,now)
    if result['status']!='MATCH_CONFIRMED_REVIEW_ONLY' or not result['matches_archived_time']:raise ValueError(result.get('error','Summary kickoff mismatch'))
    return raw

def pair(r):
    l=r['lig'];return l,tuple(sorted(norm(canonical(l,r[k])) for k in ('ev','dep')))

def near(r,s):
    return pair(r)==pair(s) and (provider_day(r['tarih'])==provider_day(s['tarih']) or utc(r['tarih']).date()==utc(s['tarih']).date())

def reconcile(history,now,get=fetch):
    rows,_=entries('arg.1',date(2026,12,6),now,get)
    matches=[r for r in rows if r['event_id']=='401937487']
    if len(matches)!=1:raise ValueError('Target event not unique')
    r=matches[0]
    if (r['home_team_id'],r['away_team_id'])!=('17','5') or key(r)!=key(RETAIN) or (r['ev_gol'],r['dep_gol'])!=(2,0):raise ValueError('Target identity not confirmed')
    if len([x for x in rows if pair(x)==pair(r)])!=1:raise ValueError('Multiple same-day matches')
    if utc(OLD['tarih']).replace(tzinfo=ESPN_ZONE).astimezone(timezone.utc)!=utc(RETAIN['tarih']):raise ValueError('Timezone evidence mismatch')
    raw=independent(r,now,get)
    if history.count(OLD)!=1 or history.count(RETAIN)!=1 or len([x for x in history if near(x,r)])!=2:raise ValueError('Archive does not match exact repair scope')
    return [x for x in history if x!=OLD],dict(event_id=r['event_id'],league=r['lig'],excluded=OLD,retained=RETAIN,excluded_sha256=payload_hash(OLD),retained_sha256=payload_hash(RETAIN),scoreboard_sha256=r['scoreboard_sha256'],summary_sha256=digest(raw),reason='Exact duplicate with Eastern wall time stored as UTC; independent source time agrees with retained row',isolated_only=True)

def transfer(history,bank,collected,now,get=fetch):
    if utc(collected['checked_at'])>now or utc(collected['cutoff'])!=max(utc(r['tarih']) for r in history):raise ValueError('Collection scope mismatch')
    if set(x['league'] for x in collected['routes'])!=set(CANDIDATES) or len(collected['routes'])!=len(CANDIDATES):raise ValueError('Incomplete league inventory')
    effective,repair=reconcile(history,now,get)
    bra,_=entries('bra.1',date(2026,12,2),now,get)
    br=[x for x in bra if x['event_id']=='401841338']
    if len(br)!=1 or br[0]['home_team_id']!='3458' or br[0]['away_team_id']!='2026':raise ValueError('Brazil identity mismatch')
    brraw=independent(br[0],now,get)
    alias=dict(event_id=br[0]['event_id'],league='bra.1',home_team_id='3458',scoreboard_name=br[0]['ev'],summary_name=next(t['team']['displayName'] for t in json.loads(brraw)['header']['competitions'][0]['competitors'] if t['homeAway']=='home'),scoreboard_sha256=br[0]['scoreboard_sha256'],summary_sha256=digest(brraw))
    blocked=blocked_keys(bank)
    valid=[]; decisions=[]; seen=set(); cache={}
    flat=[(l['league'],d,r) for l in collected['routes'] for d in l['days'] for r in d['rows']]
    def check(item):
        league,d,r=item
        try:
            if d['status']!='OK' or r['lig']!=league or provider_day(r['tarih']).isoformat()!=d['day'] or utc(r['tarih'])>=now or not re.fullmatch('[0-9a-f]{64}',r['scoreboard_sha256']):raise ValueError('Invalid collected source record')
            rr=review_row(r);review_bank([rr],now)
            raw=independent(r,now,get)
            return r,rr,raw,None
        except Exception as e:return r,None,None,str(e)[:250]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r,rr,raw,error in pool.map(check,flat):
            rec=dict(league=r['lig'],event_id=r['event_id'],home=r['ev'],away=r['dep'],kickoff=r['tarih'],score=[r['ev_gol'],r['dep_gol']],scoreboard_sha256=r['scoreboard_sha256'])
            if raw is not None:rec['summary_sha256']=digest(raw)
            if error:rec.update(status='HELD',reason=error)
            elif identity(r) in seen:rec.update(status='HELD',reason='Repeated source event')
            elif is_blocked(r['event_id'],r,blocked):rec.update(status='HELD',reason='DVM quarantine')
            else:
                collision=[s for s in effective if near(r,s)]
                if len(collision)==1 and key(r)==key(collision[0]) and (r['ev_gol'],r['dep_gol'])==(collision[0]['ev_gol'],collision[0]['dep_gol']):rec['status']='ALREADY_PRESENT'
                elif collision or any(near(r,s) for s in valid):rec.update(status='HELD',reason='Existing team/date collision')
                else:
                    rec['status']='VERIFIED_ADDITION';valid.append(rr);cache[f"{BASE}/{r['lig']}/summary?event={r['event_id']}"]=raw
            decisions.append(rec);seen.add(identity(r))
    review=review_bank(valid,now)
    candidate=build(review,effective,bank,now,lambda url:cache[url])
    if candidate['rejected']:raise ValueError('Independent build rejected verified rows')
    combined,n,deferred=overlay(effective,candidate,now)
    if deferred or n!=len(valid):raise ValueError('Unexpected transfer count')
    metadata=dict(checked_at=now.isoformat(),production=False,publication_blocked=True,live_verified=False,base_sha256=payload_hash(history),isolated_base_sha256=payload_hash(effective),history_sha256=payload_hash(combined),review_sha256=review['sha256'])
    report=dict(metadata,league_count=len(collected['routes']),days_total=sum(len(l['days']) for l in collected['routes']),days_successful=sum(d['status']=='OK' for l in collected['routes'] for d in l['days']),base_count=len(history),effective_count=len(combined),verified_additions=n,duplicate_excluded=1,alias=alias,reconciliation=repair,decisions=decisions,source_days=[dict(league=l['league'],days=[{k:v for k,v in d.items() if k!='rows'} for d in l['days']]) for l in collected['routes']])
    return report,review,dict(metadata,records=combined)

def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    guard()
    with workspace_lock(OUT):
        h=read('v20_data/history.json');bank=read('dunya_veri_merkezi/veri_bankasi.json');now=datetime.now(timezone.utc)
        result=transfer(h,bank,collect(h,now),now)
        guard()
        for name,value in zip(('verified_transfer189_report.json','verified_review189.json','verified_history189_effective.json'),result):write(OUT/name,value)
    print('Verified additions:',result[0]['verified_additions'],'isolated history:',result[0]['effective_count'])
if __name__=='__main__':main()
