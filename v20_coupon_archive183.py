"""Immutable V20 daily/period coupon storage. Local locks only; no publication."""
import argparse, copy, json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from v20_kabul import utc, write
from v20_lock_store import load_ledger, validate_ledger, unique_object
from v20_run_lock import workspace_lock
from v20_security import guard

FILE='daily_coupons183.json'
TYPES={'banko':2,'power':1,'foryou':2}
# Independent engine IDs. Aggregate legacy labels are accepted only when actually present.
ENGINES=('PUSULA X','ATLAS X','TEMPO X','MATRIX X','ASLAN','ZEUS X','ATHENA X','APOLLO X','ODIN X','HADES X','MERSIN','CHAOS X')
EXTRA=('MERSİN LAB','OLYMPUS LAB')
MARKETS=tuple(f'{i}.5 UST' for i in range(2,7))

def initial():
    return dict(schema_version=1,production=False,publication_blocked=True,archives={k:{} for k in TYPES})

def read_object(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1:
        raise ValueError('Missing or unsafe file: '+path.name)
    data=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique_object)
    if not isinstance(data,dict):raise ValueError('Object expected: '+path.name)
    return data

def period(d):
    w=d.weekday()
    if w<=2:return d-timedelta(days=w),d+timedelta(days=2-w)
    if w<=4:return d-timedelta(days=w-3),d+timedelta(days=4-w)
    return d,d

def bounds(kind,d):
    return period(d) if kind=='foryou' else (d,d)

def day(s):
    if not isinstance(s,str):raise ValueError('Invalid date')
    d=date.fromisoformat(s)
    if d.isoformat()!=s:raise ValueError('Noncanonical date')
    return d

def eligible(row,first,last,now):
    return row['choice'] in MARKETS and utc(row['locked_at'])<=now<utc(row['kickoff']) and first<=utc(row['kickoff']).date()<=last

def confidence(row):
    return (-row['probabilities'][row['choice'].split()[0]],-float(row['choice'].split()[0]),utc(row['kickoff']),row['id'],row['engine'])

def select(ledger,kind,first,last,now,engines):
    times={}
    for r in ledger.values():times.setdefault(r['id'],set()).add(utc(r['kickoff']))
    options={e:sorted([r for r in ledger.values() if r['engine']==e and len(times[r['id']])==1 and eligible(r,first,last,now)],key=confidence) for e in engines}
    if kind!='power':
        return [r for e in engines for r in options[e][:TYPES[kind]]]
    # Maximum one pick per motor and one occurrence per match in Power X.
    owners={}; selected={}
    def assign(e,seen):
        for r in options[e]:
            m=r['id']
            if m not in seen and m not in owners:
                owners[m]=e;selected[e]=r;return True
        for r in options[e]:
            m=r['id']
            if m in seen:continue
            seen.add(m)
            if assign(owners[m],seen):
                owners[m]=e;selected[e]=r;return True
        return False
    for e in engines:assign(e,set())
    return [selected[e] for e in engines if e in selected]

def validate_group(kind,key,g,now=None):
    start=day(key);first,last=bounds(kind,start)
    if first!=start or not isinstance(g,dict) or not isinstance(g.get('rows'),list):
        raise ValueError('Invalid group period or shape')
    if not g['rows']:raise ValueError('Empty saved coupon')
    canonical=g.get('coupon_id')==kind.upper()+':'+key
    if not canonical:raise ValueError('Invalid coupon ID')
    created=utc(g['created_at'])
    if not first<=created.date()<=last or now is not None and created>now:
        raise ValueError('Invalid coupon creation time')
    if g.get('period_end')!=last.isoformat() or g.get('target_per_motor')!=TYPES[kind]:
        raise ValueError('Invalid coupon scope')
    expected=g.get('expected_engines')
    if not isinstance(expected,list) or not expected or any(e not in ENGINES+EXTRA for e in expected) or len(expected)!=len(set(expected)):
        raise ValueError('Invalid expected motor list')
    counts={e:0 for e in expected}; matches=set(); ledger={}
    for r in g['rows']:
        if not isinstance(r,dict) or r.get('engine') not in counts:raise ValueError('Unexpected motor')
        k=r['engine']+'|'+r['id']
        if k in ledger:raise ValueError('Duplicate motor pick')
        ledger[k]=r; counts[r['engine']]+=1
        if counts[r['engine']]>TYPES[kind] or not eligible(r,first,last,created):
            raise ValueError('Invalid frozen choice')
        if kind=='power' and r['id'] in matches:raise ValueError('Duplicate Power X match')
        matches.add(r['id'])
    validate_ledger(ledger)
    if g.get('missing_engines')!=[e for e in expected if counts[e]<TYPES[kind]]:raise ValueError('Missing motor coverage mismatch')
    if g.get('production') is not False or g.get('publication_blocked') is not True:raise ValueError('Unsafe publication flag')
    return g

def validate_state(state,now=None):
    if not isinstance(state,dict) or state.get('schema_version')!=1 or state.get('production') is not False or state.get('publication_blocked') is not True:
        raise ValueError('Invalid coupon state')
    archives=state.get('archives')
    if not isinstance(archives,dict) or set(archives)!=set(TYPES):raise ValueError('Invalid archive categories')
    for kind,groups in archives.items():
        if not isinstance(groups,dict):raise ValueError('Invalid archive groups')
        for k,g in groups.items():validate_group(kind,k,g,now)
    return state

def advance(state,ledger,now):
    if now.tzinfo is None or now.utcoffset() is None:raise ValueError('UTC-aware time required')
    now=now.astimezone(timezone.utc);validate_state(state,now);validate_ledger(ledger)
    out=copy.deepcopy(state)
    # If a current ledger still has a frozen key, it must be exactly the same record.
    for groups in state['archives'].values():
        for group in groups.values():
            for r in group['rows']:
                current=ledger.get(r['engine']+'|'+r['id'])
                if current is not None and current!=r:raise ValueError('Frozen lock conflict')
    engines=list(ENGINES)+[e for e in EXTRA if any(r['engine']==e for r in ledger.values())]
    report={}
    for kind in TYPES:
        first,last=bounds(kind,now.date());key=first.isoformat();groups=out['archives'][kind]
        if key in groups:
            report[kind]={'status':'already_saved','key':key,'rows':len(groups[key]['rows'])};continue
        rows=select(ledger,kind,first,last,now,engines)
        # Never freeze a fabricated/empty coupon. Wait for a later run.
        if not rows:
            report[kind]={'status':'no_eligible_locks','key':key,'rows':0};continue
        g=dict(coupon_id=kind.upper()+':'+key,created_at=now.isoformat(),period_end=last.isoformat(),
               expected_engines=engines.copy(),target_per_motor=TYPES[kind],
               missing_engines=[e for e in engines if sum(r['engine']==e for r in rows)<TYPES[kind]],
               production=False,publication_blocked=True,rows=copy.deepcopy(rows))
        validate_group(kind,key,g,now);groups[key]=g
        report[kind]={'status':'saved','key':key,'rows':len(rows),'missing_engines':g['missing_engines']}
    validate_state(out,now)
    return out,report

def update(directory,now,commit=False):
    directory=Path(directory)
    with workspace_lock(directory):
        path=directory/FILE
        # The package contains an explicit empty canonical archive. Never silently recreate a missing one.
        before=validate_state(read_object(path),now)
        ledger=load_ledger(directory/'locks.json')
        # Do not overwrite old archives; refuse shadowing pre-existing, noncanonical dates.
        for kind in TYPES:
            old=read_object(directory/(dict(banko='banko171',power='power172',foryou='foryou173')[kind]+'.json'))
            for key,group in old.items():
                if key in before['archives'][kind] and group.get('rows')!=before['archives'][kind][key]['rows']:
                    raise ValueError('Legacy and canonical archive conflict')
        after,report=advance(before,ledger,now)
        # Preserve any legacy archive keys, including groups from previous deployments, without writing to them.
        for kind in TYPES:
            old=read_object(directory/(dict(banko='banko171',power='power172',foryou='foryou173')[kind]+'.json'))
            for key,group in old.items():
                if key not in before['archives'][kind] and key in after['archives'][kind]:
                    del after['archives'][kind][key]
                    report[kind]={'status':'legacy_group_preserved','key':key,'rows':len(group.get('rows',[]))}
        changed=after!=before
        if commit and changed:
            write(path,after)
            if validate_state(read_object(path),now)!=after:raise RuntimeError('Archive readback failed')
        return dict(production=False,publication_blocked=True,committed=bool(commit and changed),would_change=changed,groups=report)

def main():
    p=argparse.ArgumentParser();p.add_argument('--commit',action='store_true',help='Write canonical coupon archive, never the source ledger');a=p.parse_args()
    guard()
    print(json.dumps(update(Path(__file__).resolve().parent/'v20_data',datetime.now(timezone.utc),a.commit),ensure_ascii=False))
if __name__=='__main__':main()
