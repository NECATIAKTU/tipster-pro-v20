"""Read-only ESPN final score verification; atomic append to V20 result ledger only.

No inferred event IDs, no reconstruction of picks, no production authorization.
"""
import argparse, hashlib, json, re, copy
from datetime import datetime, timezone, timedelta
from pathlib import Path
from v20_kabul import utc, norm, write
from v20_coupon_archive183 import read_object
from v20_lock_store import load_ledger, validate_ledger
from v20_provider_probe import fetch, LIMIT
from v20_run_lock import workspace_lock
from v20_security import guard
from v20_team_identity import canonical
from v20_summary_identity188 import summary_league_matches
from v20_regulation_status188 import regulation_final
from v20_summary_team189 import summary_team_matches

REG='result_fixture_bindings184.json'
RESULTS='verified_results170.json'
MAX_BATCH=40
LINES=tuple(f'{i}.5 UST' for i in range(2,7))
LEAGUE=r'[a-z0-9]+(?:\.[a-z0-9]+)+'
EVENT=r'[0-9]{1,20}'

def valid_binding(mid,b):
    if not isinstance(mid,str) or not mid.strip() or '|' in mid or not isinstance(b,dict) or b.get('match_id')!=mid or b.get('provider')!='ESPN':
        raise ValueError('invalid binding identity')
    if not re.fullmatch(LEAGUE,b.get('league','')) or not re.fullmatch(EVENT,b.get('event_id','')):
        raise ValueError('invalid provider identity')
    if any(not isinstance(b.get(x),str) or not b[x].strip() for x in ('home','away')):
        raise ValueError('invalid team identity')
    if norm(canonical(b['league'],b['home']))==norm(canonical(b['league'],b['away'])):
        raise ValueError('same team')
    if 'home_team_id' in b or 'away_team_id' in b:
        if any(not isinstance(b.get(k),str) or not re.fullmatch(EVENT,b[k]) for k in ('home_team_id','away_team_id')) or b['home_team_id']==b['away_team_id']:
            raise ValueError('invalid provider team IDs')
    if not utc(b['bound_at'])<utc(b['kickoff']):raise ValueError('late fixture binding')
    return b

def validate_bindings(data):
    if not isinstance(data,dict) or data.get('schema_version')!=1 or not isinstance(data.get('bindings'),dict):
        raise ValueError('invalid fixture bindings')
    seen=set()
    for mid,b in data['bindings'].items():
        valid_binding(mid,b)
        # No single provider event assigned to several V20 match IDs.
        key=(b['league'],b['event_id'])
        if key in seen:raise ValueError('duplicate provider event binding')
        seen.add(key)
    return data['bindings']

def matches_lock(b,r):
    return b['match_id']==r['id'] and utc(b['kickoff'])==utc(r['kickoff']) and utc(b['bound_at'])<=utc(r['locked_at'])<utc(r['kickoff'])

def parse_event(raw,b):
    if not isinstance(raw,bytes) or len(raw)>LIMIT:raise ValueError('invalid response size')
    header=json.loads(raw)['header']; event=b['event_id'];league=b['league']
    if str(header['id'])!=event or not summary_league_matches(header,league):
        raise ValueError('event/league mismatch')
    comps=header['competitions']
    if len(comps)!=1 or str(comps[0]['id'])!=event:raise ValueError('competition mismatch')
    comp=comps[0]
    if utc(comp['date'])!=utc(b['kickoff']):raise ValueError('kickoff mismatch')
    roles=comp['competitors']
    if len(roles)!=2 or {x['homeAway'] for x in roles}!={'home','away'}:raise ValueError('invalid competitor roles')
    by={x['homeAway']:x for x in roles}
    for role in ('home','away'):
        team=by[role]['team'];expected_id=b.get(role+'_team_id')
        if expected_id is not None and str(team.get('id',''))!=expected_id:
            raise ValueError('provider team ID mismatch')
        if not summary_team_matches(league,b[role],team['displayName'],expected_id,team.get('id')):
            raise ValueError('team mismatch')
    return comp,by

def fetch_event(b,get=fetch):
    raw=get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{b['league']}/summary?event={b['event_id']}")
    comp,by=parse_event(raw,b)
    return raw,comp,by

def confirm_binding(mid,league,event_id,home,away,kickoff,now,get=fetch):
    """Provider-confirm a pre-match identity for use by a future authorized lock producer."""
    if now.tzinfo is None or now.utcoffset() is None:raise ValueError('aware binding time required')
    b=dict(match_id=mid,provider='ESPN',league=league,event_id=event_id,home=home,away=away,
           kickoff=utc(kickoff).isoformat(),bound_at=now.astimezone(timezone.utc).isoformat())
    valid_binding(mid,b);raw,comp,_=fetch_event(b,get)
    t=comp['status']['type']
    if t.get('name')!='STATUS_SCHEDULED' or t.get('completed') is not False:
        raise ValueError('fixture is not confirmed pre-match')
    return dict(b,binding_sha256=hashlib.sha256(raw).hexdigest())

def register_fixture(directory,mid,league,event_id,home,away,kickoff,now,get=fetch,commit=False):
    """Persist a provider-confirmed fixture before any real lock, never invent identity."""
    directory=Path(directory)
    with workspace_lock(directory):
        path=directory/REG
        state=read_object(path);bindings=validate_bindings(state);ledger=load_ledger(directory/'locks.json')
        if mid in bindings:
            b=bindings[mid]
            if (b['league'],b['event_id'],b['home'],b['away'],utc(b['kickoff']))!=(league,event_id,home,away,utc(kickoff)):
                raise ValueError('existing fixture binding conflict')
            return copy.deepcopy(b),False
        if any(r['id']==mid for r in ledger.values()):raise ValueError('cannot bind an already locked fixture retroactively')
        b=confirm_binding(mid,league,event_id,home,away,kickoff,now,get)
        out=copy.deepcopy(state);out['bindings'][mid]=b;validate_bindings(out)
        if commit:
            write(path,out)
            if read_object(path)!=out:raise RuntimeError('binding readback mismatch')
        return copy.deepcopy(b),bool(commit)

def verify_final(b,now,get=fetch):
    valid_binding(b['match_id'],b)
    if utc(b['kickoff'])>=now:raise ValueError('future kickoff')
    raw,comp,teams=fetch_event(b,get)
    if not regulation_final(comp['status']):raise ValueError('not confirmed regulation final')
    scores=[]
    for role in ('home','away'):
        x=teams[role]['score']
        if type(x) not in (int,str) or not re.fullmatch(r'\d{1,2}',str(x)) or int(x)>30:raise ValueError('invalid final score')
        scores.append(int(x))
    return dict(verification_version=184,status='FINISHED',match_id=b['match_id'],provider='ESPN',
                event_id=b['event_id'],league=b['league'],home=b['home'],away=b['away'],
                kickoff=utc(b['kickoff']).isoformat(),verified_at=now.astimezone(timezone.utc).isoformat(),
                score=scores,**{k:b[k] for k in ('home_team_id','away_team_id') if k in b},proof_sha256=hashlib.sha256(raw).hexdigest(),binding_sha256=b['binding_sha256'],regulation_time=True)

def advance(ledger,registry,results,now,get=None,limit=MAX_BATCH):
    if now.tzinfo is None or now.utcoffset() is None:raise ValueError('aware time required')
    now=now.astimezone(timezone.utc);validate_ledger(ledger); bindings=validate_bindings(registry)
    if not isinstance(results,dict) or type(limit) is not int or not 1<=limit<=MAX_BATCH:raise ValueError('invalid results or limit')
    out=copy.deepcopy(results); grouped={}
    for r in ledger.values():
        if r['choice'] in LINES:grouped.setdefault(r['id'],[]).append(r)
    counts={k:0 for k in ('future_or_early','unbound','identity_conflict','already_present','eligible','deferred','verified','unverified','online_disabled')}
    queue=[]
    for mid,rows in grouped.items():
        if len({utc(r['kickoff']) for r in rows})!=1:counts['identity_conflict']+=1;continue
        if now<utc(rows[0]['kickoff'])+timedelta(minutes=90):counts['future_or_early']+=1;continue
        if mid in out:counts['already_present']+=1;continue
        b=bindings.get(mid)
        if b is None or not re.fullmatch('[a-f0-9]{64}',str(b.get('binding_sha256',''))):
            counts['unbound']+=1;continue
        if not all(matches_lock(b,r) for r in rows):counts['identity_conflict']+=1;continue
        queue.append((mid,b))
    queue.sort(key=lambda q:(utc(q[1]['kickoff']),q[0]));counts['eligible']=len(queue)
    errors=[]
    if not get:counts['online_disabled']=len(queue)
    else:
        # Rotate each half-hour when backlog exceeds budget, rather than permanently blocking newer matches.
        if len(queue)>limit:
            off=(int(now.timestamp())//1800*limit)%len(queue);queue= (queue[off:]+queue[:off])[:limit]
        counts['deferred']=counts['eligible']-len(queue)
        for mid,b in queue:
            try:out[mid]=verify_final(b,now,get);counts['verified']+=1
            except Exception as exc:counts['unverified']+=1;errors.append({'id':mid,'reason':type(exc).__name__+': '+str(exc)[:160]})
    return out,dict(production=False,publication_blocked=True,locked_matches=len(grouped),counts=counts,unverified=errors)

def update(directory,now,online=False,commit=False,get=fetch):
    if commit and not online:raise ValueError('online verification required for write')
    directory=Path(directory)
    with workspace_lock(directory):
        ledger=load_ledger(directory/'locks.json')
        registry=read_object(directory/REG)
        path=directory/RESULTS;old=read_object(path)
        new,report=advance(ledger,registry,old,now,get if online else None)
        changed=new!=old
        if commit and changed:
            write(path,new)
            if read_object(path)!=new:raise RuntimeError('result readback mismatch')
        return dict(report,committed=bool(commit and changed),would_change=changed)

def main():
    p=argparse.ArgumentParser();p.add_argument('--online',action='store_true');p.add_argument('--commit',action='store_true');a=p.parse_args()
    guard()
    print(json.dumps(update(Path(__file__).resolve().parent/'v20_data',datetime.now(timezone.utc),a.online,a.commit),ensure_ascii=False))
if __name__=='__main__':main()
