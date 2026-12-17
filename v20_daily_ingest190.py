"""Fresh, bounded verified-result ingestion for the 21 reviewed leagues.

Prepare in memory. Any source failure or ambiguous result blocks the transaction.
Never write source history, original motors, or production picks.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from v20_owner_review187 import CANDIDATES,review_scope
from v20_transfer189 import entries, near, review_row, review_bank, independent
from v20_provider_calendar188 import provider_days
from v20_provider_probe import fetch
from v20_ingest_commit import identity, payload_hash, valid_transition
from v20_ingest_restore import validate
from v20_review_merge189 import merge
from v20_durable_state import check_review_continuity
from v20_kabul import utc, key, normalize
from v20_dvm_gate import blocked_keys,is_blocked
from v20_history_view190 import make_view,effective_history
from motor_ulke_filtresi import DAGILIM,sahip

def owner_audit(routes=CANDIDATES):
    countries=[c for cs in DAGILIM.values() for c in cs]
    if len(countries)!=len(set(countries)) or len(DAGILIM)!=10 or review_scope('all')!=CANDIDATES:
        raise ValueError('Country ownership conflict')
    if len(set(routes))!=len(routes) or any(sahip(l) is None for l in routes):raise ValueError('Invalid daily owner routes')
    return dict(countries=len(countries),motors=len(DAGILIM),routes={l:sahip(l) for l in routes})

def update(previous,seed,history,bank,now,start,get=fetch,*,owner_feed191=False,hades_feed192=False,previous_routes=None):
    """All required days queried with overlap. No partial commits."""
    validate(previous);validate(seed)
    if start>now or now-start>timedelta(days=7):raise ValueError('Daily recovery gap exceeds seven days')
    checked=utc(seed['checked_at'])
    if checked>now or start<checked-timedelta(days=1):raise ValueError('Invalid seed/window')
    from v20_owner_routes191 import daily_routes
    from v20_hades_routes192 import daily_routes192,validate_seed
    routes=daily_routes192() if hades_feed192 else daily_routes() if owner_feed191 else CANDIDATES
    salvador_seed=validate_seed(seed) if hades_feed192 else []
    prior_routes=set(CANDIDATES if previous_routes is None else previous_routes)
    if prior_routes not in (set(CANDIDATES),set(daily_routes()),set(daily_routes192())) or not prior_routes<=set(routes):raise ValueError('Daily scope cannot shrink')
    audit=owner_audit(routes)
    proof=make_view(history,now,get)
    base=effective_history(history,proof)
    merged=merge(previous,seed,base,bank,now,get)
    # New routes have no prior daily watermark. Start from their own most
    # recent trusted archive record, not the other owners' last run time.
    route_starts={}
    for league in routes:
        route_start=start
        if league not in prior_routes:
            archived=[utc(r['tarih']) for r in base if r['lig']==league]
            if hades_feed192 and league=='slv.1':
                # Seed matches were independently reverified in merge above.
                # The original archive had zero rows, so use this proven anchor.
                archived.extend(utc(r['tarih']) for r in salvador_seed)
            if not archived:raise ValueError('No prior archive for new route: '+league)
            route_start=min(start,max(archived))
            if now-route_start>timedelta(days=7):raise ValueError('New route recovery gap exceeds seven days: '+league)
        route_starts[league]=route_start
    windows={l:provider_days(t-timedelta(days=1),now) for l,t in route_starts.items()}
    base_by_pair={}
    for r in base:
        from v20_transfer189 import pair
        base_by_pair.setdefault(pair(r),[]).append(r)
    old={identity(r):r for r in merged['records']}
    blocked=blocked_keys(bank)
    def collect(league):
        rows=[]
        for day in windows[league]:
            matches,_=entries(league,day,now,get)
            rows.extend(matches)
        return rows
    with ThreadPoolExecutor(max_workers=4) as pool:
        groups=list(pool.map(collect,routes))
    pending=[];known=0;seen=set()
    for r in (r for group in groups for r in group):
        rr=review_row(r);ident=identity(rr);n=normalize(rr,'ESPN')
        if ident in seen:raise ValueError('Repeated daily provider event')
        seen.add(ident)
        if is_blocked(r['event_id'],r,blocked):raise ValueError('Quarantined daily result')
        cur=old.get(ident)
        if cur and cur['kind']=='matches':
            if key(cur)!=key(rr) or (cur['ev_gol'],cur['dep_gol'])!=(rr['ev_gol'],rr['dep_gol']) or any(k in cur and cur[k]!=rr[k] for k in ('home_team_id','away_team_id')):
                raise ValueError('Previously reviewed result changed')
            known+=1;continue
        from v20_transfer189 import pair
        collisions=[x for x in base_by_pair.get(pair(n),[]) if near(n,x)]
        exact=len(collisions)==1 and key(collisions[0])==key(n) and (collisions[0]['ev_gol'],collisions[0]['dep_gol'])==(n['ev_gol'],n['dep_gol'])
        if collisions and not exact:raise ValueError('Ambiguous daily archive collision')
        if exact and not cur:known+=1;continue
        if cur and not valid_transition(cur,rr):raise ValueError('Existing fixture changed')
        pending.append(rr)
    additions=review_bank(pending,now)
    result=merge(merged,additions,base,bank,now,get)
    check_review_continuity(previous,result)
    info=dict(schema=1,production=False,publication_blocked=True,live_verified=False,checked_at=now.isoformat(),window_start=start.isoformat(),league_count=len(routes),day_queries=sum(map(len,windows.values())),source_rows=len(seen),already_known=known,new_daily_results=len(pending),review_before=len(previous['records']),review_after=len(result['records']),review_sha256=result['sha256'],seed_sha256=seed['sha256'],owner_audit=audit)
    if owner_feed191 or hades_feed192:info.update(scope_version=192 if hades_feed192 else 191,route_windows={l:{'start':route_starts[l].isoformat(),'days':[d.isoformat() for d in windows[l]]} for l in routes})
    return result,info
