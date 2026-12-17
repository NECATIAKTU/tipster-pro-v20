"""Stage 186: isolated deterministic provider simulation; real V20 calculation and panel contracts.

Never fetches real endpoints, publishes, or writes any production record.
"""
import argparse
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse, parse_qs

from v20_current_execution import prepare, make_receipt
from v20_snapshot_execution import calculate_data
from v20_receipt_recompute import verify_calculation
from v20_fixture_bindings185 import candidate_rows, rehearse_bound, diagnostic
from v20_ingest_commit import payload_hash
from v20_kabul import OUT, write, utc
from v20_lock_store import commit_local_locks, load_ledger
from v20_coupon_archive183 import initial, update as coupon_update, FILE
from v20_results184 import update as result_update, REG, RESULTS
from v20_security import guard

NOW = datetime(2026, 12, 14, 8, tzinfo=timezone.utc)
AFTER = NOW + timedelta(hours=13)
ROOT = Path(__file__).resolve().parent
LEAGUES = ('eng.1','rou.1','ger.1','tur.1','kor.1','can.1','slv.1')
# Keep three fixtures in England; add one for each other currently reviewable owner.
TEST_LEAGUES = ('eng.1',)*3 + LEAGUES[1:]
N = len(TEST_LEAGUES)

def require(ok, msg):
    if not ok:
        raise AssertionError(msg)

def fixture(event, home, away, kickoff, score=None):
    teams = [{'homeAway': role, 'team': {'id': str(i+100), 'displayName': f'Prova Takim {i+1}'}} for i, role in ((home,'home'),(away,'away'))]
    if score is not None:
        for t, s in zip(teams, score): t['score'] = str(s)
    return dict(id=str(event),date=kickoff.isoformat(),competitors=teams,
        status={'period':2 if score is not None else 0,'type':{'name':'STATUS_FINAL' if score is not None else 'STATUS_SCHEDULED','completed':score is not None}})

class Provider:
    def __init__(self,test_leagues=TEST_LEAGUES):
        self.test_leagues=tuple(test_leagues)
        self.leagues=tuple(dict.fromkeys(test_leagues))
        self.history = {}
        self.fixtures = {}
        self.calls = {'history':0,'scoreboard':0,'scheduled':0,'final':0}
        self.phase = 'scheduled'
        self.rejected_id = None
        self.records = []
        self.events = {}
        for day in range(1, 37):
            for pair,league in enumerate(self.test_leagues):
                home,away = 2*pair,2*pair+1
                if day % 2: home,away = away,home
                stamp = NOW-timedelta(days=day)
                event = str(800000+day*100+pair)
                score = (4+(day%2),3)
                self.events[event] = league
                self.history[event] = fixture(event,home,away,stamp,score)
                self.records.append(dict(lig=league,event_id=event,ev=f'Prova Takim {home+1}',dep=f'Prova Takim {away+1}',tarih=stamp.isoformat(),ev_gol=score[0],dep_gol=score[1],kind='matches',publish=False,kaynaklar=['ESPN']))
        for i,league in enumerate(self.test_leagues):
            event=str(900000+i)
            self.events[event]=league
            self.fixtures[event]=fixture(event,2*i,2*i+1,NOW+timedelta(hours=8+i%3))
    def review(self):
        return dict(checked_at=NOW.isoformat(),production=False,publication_blocked=True,live_verified=False,promoted=0,records=self.records,sha256=payload_hash(self.records))
    def get(self,url):
        u=urlparse(url); q=parse_qs(u.query)
        league=u.path.split('/')[-2]
        require(league in self.leagues,'Unexpected provider league')
        if u.path.endswith('/scoreboard'):
            self.calls['scoreboard']+=1
            return json.dumps({'leagues':[{'slug':league}],'events':[{'id':k,'date':c['date'],'competitions':[c]} for k,c in self.fixtures.items() if self.events[k]==league]}).encode()
        require(u.path.endswith('/summary'),'Unexpected provider route')
        event=q['event'][0]
        require(self.events[event]==league,'Incorrect provider event league')
        if event in self.history:
            self.calls['history']+=1
            c=self.history[event]
        else:
            self.calls[self.phase]+=1
            c=json.loads(json.dumps(self.fixtures[event]))
            if self.phase=='final' and int(event)%3!=2:
                c['status']={'period':2,'type':{'name':'STATUS_FINAL','completed':True}}
                for t,s in zip(c['competitors'],(5,4) if int(event)%3==0 else (0,0)): t['score']=str(s)
            if event==self.rejected_id:
                c['competitors'][0]['team']['id']='999999'
        return json.dumps({'header':{'id':event,'leagues':[{'slug':league}],'competitions':[c]}}).encode()

def run(test_leagues=TEST_LEAGUES):
    guard()
    p=Provider(test_leagues)
    N=len(test_leagues)
    require(N%3==0,"Scenario must have equal result classes")
    bank={'gecmis':{},'fikstur':{},'karantina':{}}
    data,meta=prepare([],p.review(),bank,{},NOW,p.get,p.leagues,recheck_clock=lambda:NOW)
    require(meta['history_added']==len(p.records),'Historical verification incomplete')
    require(meta['matched_count']==N and meta['fixture_recheck']['counts']['unchanged']==N,'Fixture recheck incomplete')
    output=calculate_data({'run_id':'isolated-e2e186'},data,180)
    receipt=make_receipt(data,meta,output)
    evidence=verify_calculation(receipt)
    rows,skips=candidate_rows(receipt,evidence,NOW)
    require(len(rows)==N,'Real calculation did not produce eligible picks for all test fixtures: '+str(skips))
    rehearsal=rehearse_bound(receipt,evidence,NOW,p.get,clock=lambda:NOW)
    require(rehearsal['confirmed_fixture_count']==N and rehearsal['temporary_locked_count']>0 and rehearsal['retry_added']==0,'Bound rehearsal failed')
    registry={'schema_version':1,'bindings':{b['match_id']:b for b in rehearsal['binding_evidence']}}
    candidates=[pick for mid,_,_,picks in rows if mid in registry['bindings'] for pick in picks]
    with TemporaryDirectory(prefix='v20-e2e186-') as td:
        directory=Path(td)
        for key,val in {'locks.json':{},REG:registry,RESULTS:{},FILE:initial(),'banko171.json':{},'power172.json':{},'foryou173.json':{},'receipt.json':receipt}.items(): write(directory/key,val)
        count=commit_local_locks(directory,candidates,NOW)
        ledger=load_ledger(directory/'locks.json')
        require(count==rehearsal['temporary_locked_count'] and payload_hash(ledger)==rehearsal['temporary_ledger_sha256'],'Replayed ledger mismatch')
        coupon_update(directory,NOW,True)
        coupons=(directory/FILE).read_bytes()
        coupon_update(directory,NOW,True)
        require((directory/FILE).read_bytes()==coupons,'Coupon retry changed frozen groups')
        p.phase='final'
        results=result_update(directory,AFTER,True,True,p.get)
        require(results['counts']['verified']==N*2//3 and results['counts']['unverified']==N//3,'Result verification counts mismatch')
        final=(directory/RESULTS).read_bytes()
        retry=result_update(directory,AFTER,True,True,p.get)
        require(retry['counts']['already_present']==N*2//3 and (directory/RESULTS).read_bytes()==final,'Result retry mutated existing scores')
        # A final response with the correct event/name/time but the wrong team ID must not settle.
        p.rejected_id='900000'
        from v20_results184 import verify_final
        try: verify_final(registry['bindings']['espn:eng.1:900000'],AFTER,p.get)
        except ValueError as exc: require('team ID mismatch' in str(exc),'Unexpected identity rejection')
        else: raise AssertionError('Conflicting team ID was accepted')
        panel=json.loads(subprocess.check_output(['node',str(ROOT/'v20_e2e186_panel.cjs'),td,AFTER.isoformat()],text=True,cwd=ROOT))
        require((directory/FILE).read_bytes()==coupons,'Coupon changed after settlement')
    guard()
    from motor_ulke_filtresi import DAGILIM, sahip
    from v20_fixture_staging import ALLOWED_LEAGUES
    uncovered=[m for m in DAGILIM if not any(sahip(l)==m for l in ALLOWED_LEAGUES)]
    expected={sahip(l) for l in p.leagues}|{'MERSIN','CHAOS X'}
    require(set(rehearsal['motor_counts'])==expected,'Expected owner coverage mismatch')
    real=diagnostic()
    real['existing_locks']=len(load_ledger(OUT/'locks.json'))
    real['existing_result_records']=len(json.loads((OUT/RESULTS).read_text()))
    return dict(stage=186,review_allowlist_missing_owners=uncovered,untested_owners=[m for m in DAGILIM if m not in expected],mode='isolated_synthetic_provider',synthetic_provider=True,production=False,publication_blocked=True,live_verified=False,history_verified=len(p.records),fixture_rechecked=N,calculation_recomputed=True,calculated_motor_counts=output['counts'],locked_motor_counts=rehearsal['motor_counts'],temporary_locked_count=count,verified_final_fixtures=N*2//3,pending_fixtures=N//3,identity_conflict_rejected=True,coupon_retry_unchanged=True,result_retry_unchanged=True,panel=panel,provider_simulation_calls=p.calls,real_package=real)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--report',action='store_true');args=ap.parse_args()
    result=run()
    if args.report: write(OUT/'e2e186_report.json',result)
    print(json.dumps(result,ensure_ascii=False))
