"""Selection/list and settlement contracts. No network or legacy writes.
Uses already-locked records only; snapshot storage is caller-controlled.
"""
from collections import defaultdict
from copy import deepcopy
from datetime import timedelta, timezone
from v20_kabul import utc, LINES
from v20_goal_choice import choose

SPECS={'TOP5':(5,24),'TOP10':(10,24),'TOP20':(20,168),'TOP20_MIX':(20,168),'PAKET4':(4,48),'PAKET8':(8,72),'PAKET12':(12,168),'PAKET15':(15,168)}

def rank(row):
    line=row['choice'].split()[0]
    return (-float(line),-row['probabilities'][line],utc(row['kickoff']),row['id'],row['engine'])

def eligible(rows,now,hours):
    out=[]
    for r in rows:
        try:
            if not all(isinstance(r[k],str) and r[k].strip() for k in ('id','engine')): continue
            if r['choice'] not in [k+' UST' for k in LINES[1:]]: continue
            if not utc(r['locked_at'])<=now<utc(r['kickoff'])<=now+timedelta(hours=hours): continue
            if utc(r['locked_at'])>=utc(r['kickoff']): continue
            if choose(r['probabilities']) != r['choice']: continue
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            continue
        out.append(r)
    return sorted(out,key=rank)

def unique(rows,used=None):
    seen=set(used or ()); out=[]
    for r in rows:
        if r['id'] in seen: continue
        seen.add(r['id']); out.append(r)
    return out

def mix_rank(row):
    # Same weighting as the existing Olympus MIX, but only locked choices.
    line=row['choice'].split()[0]
    return (-row['probabilities'][line]*(float(line)/2.5)**0.35,
            *rank(row))

def snapshot(archive,locks,now,expected_engines=None):
    """Freeze first snapshot for each UTC date, never replace on repeat."""
    if now.tzinfo is None or now.utcoffset() is None: raise ValueError("UTC offset required")
    now=now.astimezone(timezone.utc)
    key=now.date().isoformat()
    if key in archive: return deepcopy(archive[key])
    # Stage new archive entries; a failed snapshot must not freeze partial lists.
    pending={}
    rows=list(locks.values()); lists={}
    monday=(now.date()-timedelta(days=now.weekday())).isoformat(); week_key='WEEK:'+monday
    for n,(size,hours) in SPECS.items():
        weekly_key=week_key if n=='TOP20' else 'MIX:'+week_key if n=='TOP20_MIX' else None
        if weekly_key and weekly_key in archive:
            lists[n]=deepcopy(archive[weekly_key]); continue
        candidates=eligible(rows,now,hours)
        if n in ('TOP5','TOP10'): candidates=[r for r in candidates if utc(r['kickoff']).date()==now.date()]
        if weekly_key: candidates=[r for r in candidates if utc(r['kickoff']).date()<(now.date()-timedelta(days=now.weekday())+timedelta(days=7))]
        if n=='TOP20_MIX': candidates=sorted(candidates,key=mix_rank)
        candidates=unique(candidates)
        chosen=candidates[:size]
        lists[n]=dict(target=size,complete=len(chosen)==size,items=chosen,candidate_count=len(candidates))
        if n in ('PAKET4','PAKET8','PAKET12','PAKET15'):
            # Daily coupon: immutable package selection window, not a rolling replacement.
            lists[n].update(created_at=now.isoformat(),window_end=(now+timedelta(hours=hours)).isoformat(),
                            missing_count=size-len(chosen),coupon_id=n+':'+key)
        if weekly_key:
            pending[weekly_key]=deepcopy(lists[n])
    # KALE20: current UTC Saturday–Sunday, independent immutable archive.
    saturday=now.date()+timedelta(days=5-now.weekday())
    sunday=saturday+timedelta(days=1)
    kale_key='KALE:WEEKEND:'+saturday.isoformat()
    if kale_key not in archive:
        candidates=unique([r for r in eligible(rows,now,168)
                           if saturday<=utc(r['kickoff']).date()<=sunday])
        pending[kale_key]=deepcopy(dict(target=20,complete=len(candidates)>=20,
            items=candidates[:20],candidate_count=len(candidates),
            weekend_start=saturday.isoformat(),weekend_end=sunday.isoformat()))
    lists['KALE20']=deepcopy(pending[kale_key] if kale_key in pending else archive[kale_key])
    eligible_rows=eligible(rows,now,168)
    pool=unique(eligible_rows); stars={}
    # Each star line is independent: deduplicate within the line, not across lines.
    for k in LINES[1:]: stars[k]=unique([r for r in eligible_rows if r['choice']==k+' UST'])[:20]
    star_ids={r['id'] for group in stars.values() for r in group}
    lists['YILDIZ']=stars; lists['FIRSAT']=unique(eligible(rows,now,168),star_ids)[:20]
    lists['GOL_KESIF']=[r for r in pool if float(r['choice'].split()[0])>=3.5][:20]
    # Maximum one pick per motor; prevent duplicate match in the coupon. Missing motors explicitly shown.
    daily=[r for r in eligible(rows,now,24) if utc(r['kickoff']).date()==now.date()]
    engines=sorted(set(expected_engines) if expected_engines is not None else {r['engine'] for r in daily})
    options={e:unique([r for r in daily if r['engine']==e]) for e in engines}
    owners={}; selected={}
    def assign(engine,seen):
        # Prefer a free match before displacing an existing selection.
        for row in options[engine]:
            mid=row['id']
            if mid not in seen and mid not in owners:
                owners[mid]=engine; selected[engine]=row; return True
        for row in options[engine]:
            mid=row['id']
            if mid in seen: continue
            seen.add(mid)
            if assign(owners[mid],seen):
                owners[mid]=engine; selected[engine]=row; return True
        return False
    for engine in engines: assign(engine,set())
    power=[selected[e] for e in engines if e in selected]
    missing=[e for e in engines if e not in selected]
    lists['POWER_X']=dict(items=power,missing_engines=missing,complete=bool(engines) and not missing)
    # Deep copy so callers cannot mutate snapshot via input records.
    pending[key]=deepcopy(dict(created_at=now.isoformat(),lists=lists))
    result=deepcopy(pending[key])
    archive.update(pending)
    return result

def settle(locks,verified_results,now):
    """Pure scoring. Caller must supply verified results; no guessed final scores."""
    if now.tzinfo is None or now.utcoffset() is None: raise ValueError("UTC offset required")
    now=now.astimezone(timezone.utc)
    rows=[]
    for r in locks.values():
        # Isolate malformed records without changing the original lock archive.
        try:
            if not all(isinstance(r[k],str) and r[k].strip() for k in ('engine','id')): continue
            utc(r['kickoff'])
            utc(r['locked_at'])
            if 'choice' not in r: continue
        except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
            continue
        valid_choice=r['choice'] in [k+' UST' for k in LINES[1:]]
        state='BEKLIYOR' if valid_choice else 'RISKLI'; actual=None
        v=verified_results.get(r['id'])
        if isinstance(v,dict) and v.get('status')=='FINISHED':
            # Malformed external results remain pending; other matches still settle.
            try:
                valid_time=utc(r['locked_at'])<utc(r['kickoff'])<=utc(v['verified_at'])<=now
            except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
                valid_time=False
            score=v.get('score')
            if valid_time and isinstance(score,(list,tuple)) and len(score)==2 and all(type(x) is int and x>=0 for x in score):
                h,a=score
                actual=[h,a]
                if valid_choice: state='DOGRU' if h+a>float(r['choice'].split()[0]) else 'YANLIS'
        rows.append(dict(engine=r['engine'],id=r['id'],kickoff=r['kickoff'],choice=r['choice'],state=state,actual=actual))
    return rows

def performance(rows,now):
    if now.tzinfo is None or now.utcoffset() is None: raise ValueError('UTC offset required')
    now=now.astimezone(timezone.utc)
    result={}
    # Conflicting duplicates cannot contribute to a success rate.
    grouped={}; conflicts=set()
    for r in rows:
        try:
            engine=r['engine']; state=r['state']; kickoff=utc(r['kickoff'])
            if not isinstance(engine,str) or not engine.strip(): continue
            if state not in ('DOGRU','YANLIS','BEKLIYOR','RISKLI'): continue
            mid=r.get('id')
            if not isinstance(mid,str) or not mid.strip(): continue
            key=(engine,mid); value=(kickoff,state,r.get('choice'),r.get('actual'))
            # Never count a claimed win/loss that contradicts its locked line or score.
            if state in ('DOGRU','YANLIS'):
                choice=r.get('choice'); actual=r.get('actual')
                if (choice not in [k+' UST' for k in LINES[1:]] or
                    not isinstance(actual,(list,tuple)) or len(actual)!=2 or
                    not all(type(x) is int and x>=0 for x in actual)):
                    conflicts.add(key); continue
                expected='DOGRU' if sum(actual)>float(choice.split()[0]) else 'YANLIS'
                if state!=expected:
                    conflicts.add(key); continue
                value=(kickoff,state,choice,tuple(actual))
            if key in grouped and grouped[key]!=value: conflicts.add(key)
            else: grouped[key]=value
        except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
            continue
    for name,days in [('GUN',1),('HAFTA',7),('AY',30)]:
        counts=defaultdict(lambda:dict(DOGRU=0,YANLIS=0,BEKLIYOR=0,RISKLI=0))
        for key,(kickoff,state,choice,actual) in grouped.items():
            if not (now-timedelta(days=days-1)).date()<=kickoff.date()<=now.date(): continue
            if key in conflicts: continue
            if kickoff>now and state in ('DOGRU','YANLIS'): continue
            counts[key[0]][state]+=1
        result[name]=dict(counts)
    return result
