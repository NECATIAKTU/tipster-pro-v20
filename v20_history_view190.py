"""Exact, additive motor-input view; raw receipt history stays append-only."""
import re
from v20_ingest_commit import payload_hash

def make_view(history,now,get):
    from v20_transfer189 import reconcile
    effective,proof=reconcile(history,now,get)
    marker=dict(schema=1,production=False,publication_blocked=True,proof=proof,base_sha256=payload_hash(history),effective_sha256=payload_hash(effective))
    return marker

def effective_history(history,marker):
    from v20_transfer189 import OLD, RETAIN, near
    if not isinstance(marker,dict) or set(marker)!={'schema','production','publication_blocked','proof','base_sha256','effective_sha256'} or marker['schema']!=1 or marker['production'] is not False or marker['publication_blocked'] is not True:
        raise ValueError('Invalid history view')
    p=marker['proof']
    if p.get('event_id')!='401937487' or p.get('league')!='arg.1' or p.get('isolated_only') is not True or p.get('excluded')!=OLD or p.get('retained')!=RETAIN or p.get('excluded_sha256')!=payload_hash(OLD) or p.get('retained_sha256')!=payload_hash(RETAIN):
        raise ValueError('Unexpected history repair')
    if any(not isinstance(p.get(k),str) or not re.fullmatch('[0-9a-f]{64}',p[k]) for k in ('scoreboard_sha256','summary_sha256')):
        raise ValueError('Missing source evidence')
    if marker['base_sha256']!=payload_hash(history) or history.count(OLD)!=1 or history.count(RETAIN)!=1 or len([r for r in history if near(r,RETAIN)])!=2:
        raise ValueError('History repair scope changed')
    result=[r for r in history if r!=OLD]
    if marker['effective_sha256']!=payload_hash(result):raise ValueError('Invalid effective digest')
    return result
