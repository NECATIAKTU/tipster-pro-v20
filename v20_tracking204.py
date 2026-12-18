"""Persist independently bound pre-match research records; never authorizes live publication."""
import argparse
import json
import os
import re
import tempfile
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

from v20_branch_state import git
from v20_coupon_archive183 import (
    initial as empty_coupons, validate_state as validate_coupons, advance as save_coupons,
)
from v20_daily_research203 import build_daily
from v20_durable_state import load_state
from v20_fixture_bindings185 import candidate_rows, evidence_for
from v20_ingest_commit import payload_hash
from v20_kabul import lock, utc, write
from v20_lock_store import validate_ledger, unique_object
from v20_provider_probe import fetch
from v20_results184 import validate_bindings, matches_lock, advance as verify_results
from v20_security import EXPECTED_REPO, ROOT, guard

REF='refs/heads/v20-tracking-state'
FILE='tracking204.json'
PROJECTIONS={'locks':'locks.json','bindings':'result_fixture_bindings184.json',
             'results':'verified_results170.json','coupons':'daily_coupons183.json'}

def initial():
    return dict(schema=204, production=False, publication_blocked=True,
                locks={}, bindings={'schema_version':1,'bindings':{}},
                results={}, coupons=empty_coupons())

def hex64(value):
    return isinstance(value,str) and bool(re.fullmatch(r'[0-9a-f]{64}',value))

def validate(state):
    if (not isinstance(state,dict) or set(state)!=set(initial()) or state['schema']!=204
            or state['production'] is not False or state['publication_blocked'] is not True):
        raise ValueError('Invalid tracking state')
    locks=validate_ledger(state['locks'])
    bindings=validate_bindings(state['bindings'])
    ids={r['id'] for r in locks.values()}
    if (ids!=set(bindings) or any(not matches_lock(bindings[r['id']],r) for r in locks.values())
            or any(not hex64(b.get('binding_sha256')) for b in bindings.values())):
        raise ValueError('Unbound research record')
    if not isinstance(state['results'],dict) or not set(state['results'])<=ids:
        raise ValueError('Unbound result')
    for mid,v in state['results'].items():
        b=bindings[mid]
        fields=('match_id','provider','event_id','league','home','away',
                'home_team_id','away_team_id','binding_sha256')
        score=v.get('score')
        if (any(v.get(k)!=b.get(k) for k in fields)
                or v.get('verification_version')!=184 or v.get('status')!='FINISHED'
                or v.get('regulation_time') is not True
                or utc(v['kickoff'])!=utc(b['kickoff'])
                or utc(v['verified_at'])<utc(b['kickoff'])
                or not hex64(v.get('proof_sha256'))
                or not isinstance(score,list) or len(score)!=2
                or any(type(x) is not int or not 0<=x<=30 for x in score)):
            raise ValueError('Invalid verified result')
    validate_coupons(state['coupons'])
    for groups in state['coupons']['archives'].values():
        for group in groups.values():
            for r in group['rows']:
                if locks.get(r['engine']+'|'+r['id'])!=r:
                    raise ValueError('Coupon record mismatch')
    return state

def continuity(old,new):
    validate(old); validate(new)
    pairs=[(old[k],new[k]) for k in ('locks','results')]
    pairs.append((old['bindings']['bindings'],new['bindings']['bindings']))
    pairs.extend((groups,new['coupons']['archives'][kind])
                 for kind,groups in old['coupons']['archives'].items())
    for a,b in pairs:
        if any(k not in b or b[k]!=v for k,v in a.items()):
            raise ValueError('Prior record changed or disappeared')

def advance(previous, receipt, report, now, get=None):
    validate(previous)
    if not timedelta(0)<=now-utc(receipt['output']['as_of'])<=timedelta(hours=2):
        raise ValueError('Expired calculation')
    build_daily(receipt,report,now)
    out=deepcopy(previous)
    bindings=out['bindings']['bindings']
    verified={b['match_id']:b for b in report['binding_evidence']}
    candidates,_=candidate_rows(receipt,evidence_for(receipt),utc(report['checked_at']))
    for mid,src,f,picks in candidates:
        if mid not in verified or utc(f['tarih'])<=now:
            continue
        b=verified[mid]
        if mid in bindings:
            old=bindings[mid]
            fields=('league','event_id','home_team_id','away_team_id','home','away')
            if any(old[k]!=b[k] for k in fields) or utc(old['kickoff'])!=utc(b['kickoff']):
                continue
        else:
            bindings[mid]=deepcopy(b)
        for p in picks:
            lock(out['locks'],p['engine'],mid,p['kickoff'],p['probabilities'],now)
    out['results'],_=verify_results(out['locks'],out['bindings'],out['results'],now,get)
    out['coupons'],_=save_coupons(out['coupons'],out['locks'],now)
    continuity(previous,out)
    return out

def pack(state):
    return {'state':validate(state),'sha256':payload_hash(state)}

def unpack(raw):
    data=json.loads(raw,object_pairs_hook=unique_object)
    if set(data)!={'state','sha256'} or data['sha256']!=payload_hash(data['state']):
        raise ValueError('Tracking state digest mismatch')
    return validate(data['state'])

def remote_head(remote):
    value=git('ls-remote','--heads',remote,REF)
    if not value:return None
    oid,ref=value.split()
    if ref!=REF or not re.fullmatch(r'[0-9a-f]{40}',oid):
        raise ValueError('Invalid tracking branch')
    return oid

def restore(remote):
    oid=remote_head(remote)
    if oid is None:return None,initial()
    git('fetch','--no-tags',remote,REF)
    if git('rev-parse','FETCH_HEAD')!=oid or git('ls-tree','--name-only',oid)!=FILE:
        raise ValueError('Tracking branch changed or unexpected tree')
    if not git('ls-tree',oid,FILE).startswith('100644 blob '):
        raise ValueError('Unsafe tracking file mode')
    return oid,unpack(git('show',f'{oid}:{FILE}'))

def publish(remote,oid,old,state):
    continuity(old,state)
    if remote_head(remote)!=oid:
        raise ValueError('Concurrent tracking update')
    if oid and old==state:return oid
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/FILE
        write(path,pack(state))
        if unpack(path.read_text())!=state:raise ValueError('Tracking readback mismatch')
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/'index'))
        blob=git('hash-object','-w',str(path))
        git('update-index','--add','--cacheinfo',f'100644,{blob},{FILE}',env=env)
        tree=git('write-tree',env=env)
        args=['commit-tree',tree,'-m','V20 verified research tracking']
        if oid:args.extend(['-p',oid])
        commit=git(*args)
        git('push',f'--force-with-lease={REF}:{oid or ""}',remote,f'{commit}:{REF}')
        return commit

def export(state,dest):
    validate(state)
    if dest.exists() or dest.is_symlink():raise ValueError('Tracking export already exists')
    dest.mkdir(parents=True)
    for key,name in PROJECTIONS.items():
        write(dest/name,state[key])

def read_json(path):
    if not path.is_file() or path.is_symlink():raise ValueError('Unsafe tracking input')
    return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique_object)

def check_bootstrap(previous):
    for key,name in PROJECTIONS.items():
        if read_json(ROOT/'v20_data'/name)!=previous[key]:
            raise ValueError('Existing source records require explicit migration')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--state',type=Path,required=True)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--export',type=Path,required=True)
    a=p.parse_args()
    guard()
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_REPOSITORY','').lower()!=EXPECTED_REPO:
        raise ValueError('Dedicated V20 workflow required')
    if git('remote','get-url','origin').lower() not in (f'https://github.com/{EXPECTED_REPO}',f'https://github.com/{EXPECTED_REPO}.git'):
        raise ValueError('Unexpected origin')
    oid,previous=restore('origin')
    if oid is None:
        check_bootstrap(previous)
        # Detect an existing saved tracking export instead of silently restarting.
        import subprocess
        pages=json.loads(subprocess.check_output(
            ['gh','api','--paginate','--slurp',f'repos/{EXPECTED_REPO}/actions/artifacts?name=v20-tracking-projections&per_page=100'],
            text=True))
        if any(x.get('artifacts') for x in pages):
            raise ValueError('Prior tracking artifact exists but tracking branch is missing')
    receipt=load_state(a.state)['receipt']
    report=read_json(a.report)
    now=datetime.now(timezone.utc)
    state=advance(previous,receipt,report,now,fetch)
    commit=publish('origin',oid,previous,state)
    export(state,a.export)
    print(json.dumps({'commit':commit,'research_records':len(state['locks']),
                      'verified_results':len(state['results']),'production':False}))

if __name__=='__main__':
    main()
