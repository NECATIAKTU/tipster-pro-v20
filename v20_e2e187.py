"""Review-route and all-owner rehearsal, with synthetic and actual package counts kept separate."""
import argparse, json
from collections import Counter
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse
from v20_e2e186 import Provider, TEST_LEAGUES, NOW, require, run
from v20_owner_review187 import GROUPS, OWNERS, CANDIDATES, review_scope
from v20_fixture_staging import ALLOWED_LEAGUES, report as fixtures
from v20_history_staging import report as histories
from v20_ingest_commit import commit, NAME
from v20_ingest_restore import restore
from v20_verified_history import build
from v20_kabul import OUT, write
from v20_security import guard
from motor_ulke_filtresi import DAGILIM, sahip

# Three fixtures with different result classes per newly covered motor.
EXTRA = ('ita.1','bel.1','swe.1','fra.1','ned.1','sco.1','bra.1','arg.1','uru.1')

def transfer_rehearsal():
    p=Provider(CANDIDATES)
    def get(url):
        if not urlparse(url).path.endswith('/scoreboard'):return p.get(url)
        league=urlparse(url).path.split('/')[-2]
        d=json.loads(p.get(url))
        # One finished historical match (yesterday) and one future fixture per league.
        recent=[(k,c) for k,c in p.history.items() if p.events[k]==league and c['date']==(NOW-timedelta(days=1)).isoformat()]
        require(len(recent)==1,'Unexpected history sample')
        d['events'] += [{'id':k,'date':c['date'],'competitions':[c]} for k,c in recent]
        return json.dumps(d).encode()
    bank={'gecmis':{},'fikstur':{},'karantina':{}}
    f=fixtures(CANDIDATES,NOW,get)
    h=histories(CANDIDATES,NOW,[],get=get)
    require(all(x['status']=='REVIEW_REQUIRED' and len(x['fixtures'])==1 for x in f['leagues']),'Fixture acceptance failed')
    require(all(x['status']=='REVIEW_REQUIRED' and len(x['matches'])==1 for x in h['leagues']),'History acceptance failed')
    with TemporaryDirectory(prefix='v20-owner-review187-') as tmp:
        root=Path(tmp); dest=root/'restore';dest.mkdir()
        r=commit(root,f,h,[],bank,NOW)
        require(len(r['records'])==2*len(CANDIDATES) and not r['rejected'],'Review transfer mismatch')
        require(restore(root/NAME,dest)==len(r['records']),'Restoration mismatch')
        confirmed=build(json.loads((dest/NAME).read_text()),[],bank,NOW,get)
        require(len(confirmed['verified_additions'])==len(CANDIDATES) and not confirmed['rejected'],'Independent provider history verification mismatch')
        # Source league mismatches must not overwrite the already written review bank.
        before=(root/NAME).read_bytes()
        bad=fixtures([CANDIDATES[0]],NOW,lambda _:json.dumps({'leagues':[{'slug':'eng.1'}],'events':[]}).encode())
        try:commit(root,bad,h,[],bank,NOW)
        except ValueError:pass
        else:raise AssertionError('Incorrect league accepted')
        require((root/NAME).read_bytes()==before,'Failed source changed review bank')
    return dict(routes=len(CANDIDATES),fixture_records=len(CANDIDATES),history_records=len(CANDIDATES),review_records=2*len(CANDIDATES),independently_confirmed_history=len(CANDIDATES),scope_mismatch_blocked=True)

def package_audit():
    from v20_fixture_coverage import scope
    history=json.loads((OUT/'history.json').read_text())
    counts=Counter(r['lig'] for r in history)
    old_scope=set(ALLOWED_LEAGUES)-set(CANDIDATES)
    registry=set(scope())  # existing non-recovery fixture catalogue
    rows=[]
    for g,codes in GROUPS.items():
        require(tuple(codes)==review_scope(g),'Owner routes drifted')
        for code in codes:
            require(code in registry or counts[code]>0,'Route lacks existing catalogue/history evidence')
            rows.append(dict(owner=OWNERS[g],league=code,packaged_history_count=counts[code],known_fixture_catalogue=code in registry,review_scope_before=code in old_scope,review_scope_after=code in ALLOWED_LEAGUES,live_confirmed=False))
    return dict(history_total=len(history),target_history_count=sum(r['packaged_history_count'] for r in rows),old_review_leagues=len(old_scope),new_review_leagues=len(ALLOWED_LEAGUES),routes=rows,live_confirmed=False)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--report',action='store_true');args=parser.parse_args()
    guard()
    transfer=transfer_rehearsal()
    rehearsal=run(TEST_LEAGUES+EXTRA)
    require(set(DAGILIM)<=set(rehearsal['locked_motor_counts']),'Not every main motor was exercised')
    require(not rehearsal['review_allowlist_missing_owners'] and not rehearsal['untested_owners'],'Incomplete review/rehearsal coverage')
    for motor in OWNERS.values():
        require(rehearsal['panel']['motor_performance'][motor]=={'correct':1,'wrong':1,'pending':1},'New owner result states incomplete')
    data=dict(stage=187,production=False,publication_blocked=True,live_verified=False,synthetic_provider=True,real_package=package_audit(),transfer_rehearsal=transfer,end_to_end=rehearsal)
    guard()
    if args.report:write(OUT/'owner_review187_report.json',data)
    print(json.dumps(data,ensure_ascii=False))
if __name__=='__main__':main()
