import copy,json,tempfile,unittest,hashlib
from datetime import datetime,timedelta,timezone
from pathlib import Path
from v20_kabul import lock
from v20_results184 import advance,verify_final,confirm_binding,update,REG,RESULTS,validate_bindings,register_fixture
from v20_security import verify_workflows,ROOT
T=datetime(2026,12,14,8,tzinfo=timezone.utc)
K=T+timedelta(hours=5); N=K+timedelta(hours=3)
def led():
    l={};lock(l,'PUSULA X','opaque-a',K.isoformat(),{'1.5':90,'2.5':78,'3.5':55,'4.5':30,'5.5':12,'6.5':4},T);return l
def binding():
    return dict(match_id='opaque-a',provider='ESPN',league='eng.1',event_id='401234567',home='Arsenal',away='Chelsea',kickoff=K.isoformat(),bound_at=(T-timedelta(minutes=1)).isoformat(),binding_sha256='a'*64)
def reg(b=None):return {'schema_version':1,'bindings':{'opaque-a':b or binding()}}
def payload(final=True):
    return {'header':{'id':'401234567','leagues':[{'slug':'eng.1'}],'competitions':[{'id':'401234567','date':K.isoformat(),'status':{'period':2 if final else 0,'type':{'completed':final,'name':'STATUS_FINAL' if final else 'STATUS_SCHEDULED'}},'competitors':[{'homeAway':'away','team':{'displayName':'Chelsea'},'score':'1'},{'homeAway':'home','team':{'displayName':'Arsenal'},'score':'2'}]}]}}
def fetcher(p):return lambda url:json.dumps(p).encode()
class VerifiedResult184(unittest.TestCase):
    def test_valid_final_by_roles_not_order(self):
        r=verify_final(binding(),N,fetcher(payload()));self.assertEqual(r['score'],[2,1]);self.assertEqual(r['match_id'],'opaque-a');self.assertTrue(r['regulation_time'])
    def test_pre_match_binding_requires_scheduled(self):
        b=confirm_binding('opaque-a','eng.1','401234567','Arsenal','Chelsea',K.isoformat(),T,fetcher(payload(False)));self.assertEqual(len(b['binding_sha256']),64)
        with self.assertRaises(ValueError):confirm_binding('opaque-a','eng.1','401234567','Arsenal','Chelsea',K.isoformat(),T,fetcher(payload()))
    def test_no_network_when_unbound_early_or_offline(self):
        def forbidden(url):self.fail('unexpected fetch')
        a,r=advance(led(),{'schema_version':1,'bindings':{}},{},N,forbidden);self.assertEqual(a,{});self.assertEqual(r['counts']['unbound'],1)
        a,r=advance(led(),reg(),{},K+timedelta(minutes=30),forbidden);self.assertEqual(r['counts']['future_or_early'],1)
        a,r=advance(led(),reg(),{},N,None);self.assertEqual(r['counts']['online_disabled'],1)
    def test_wrong_identity_time_status_score_never_settles(self):
        for change in (
            lambda h,c:c.update(date=(K+timedelta(minutes=1)).isoformat()),
            lambda h,c:h.update(id='999'),
            lambda h,c:h.update(leagues=[{'slug':'eng.2'}]),
            lambda h,c:c['competitors'][0]['team'].update(displayName='Chelsea U21'),
            lambda h,c:c['competitors'][0].update(homeAway='home'),
            lambda h,c:c['status']['type'].update(completed=False),
            lambda h,c:c['status']['type'].update(name='STATUS_FINAL_AET'),
            lambda h,c:c['status'].update(period=4),
            lambda h,c:c['status']['type'].update(detail='Final after penalties'),
            lambda h,c:c['competitors'][0].update(score='2.5'),
            lambda h,c:c['competitors'][0].update(score=True),
        ):
            p=payload();h=p['header'];change(h,h['competitions'][0])
            a,r=advance(led(),reg(),{},N,fetcher(p));self.assertEqual(a,{});self.assertEqual(r['counts']['unverified'],1)
    def test_late_binding_rejected(self):
        b=binding();b['bound_at']=(T+timedelta(minutes=1)).isoformat()
        a,r=advance(led(),reg(b),{},N,fetcher(payload()));self.assertEqual(a,{});self.assertEqual(r['counts']['identity_conflict'],1)
    def test_conflicting_id_times_and_duplicate_provider_id(self):
        l=led();lock(l,'ATLAS X','opaque-a',(K+timedelta(minutes=1)).isoformat(),l['PUSULA X|opaque-a']['probabilities'],T)
        a,r=advance(l,reg(),{},N,fetcher(payload()));self.assertEqual(a,{});self.assertEqual(r['counts']['identity_conflict'],1)
        d=reg();d['bindings']['b']={**binding(),'match_id':'b'}
        with self.assertRaises(ValueError):validate_bindings(d)
    def test_existing_results_not_overwritten(self):
        old={'opaque-a':{'status':'FINISHED','score':[0,0]}};a,r=advance(led(),reg(),old,N,fetcher(payload()))
        self.assertEqual(a,old);self.assertEqual(r['counts']['already_present'],1)
    def test_atomic_write_and_dry_run(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'locks.json').write_text(json.dumps(led()));(p/REG).write_text(json.dumps(reg()));(p/RESULTS).write_text('{}')
            before={f.name:f.read_bytes() for f in p.glob('*.json')}
            r=update(p,N,True,False,fetcher(payload()));self.assertTrue(r['would_change']);self.assertFalse(r['committed'])
            self.assertEqual(before,{f.name:f.read_bytes() for f in p.glob('*.json')})
            r=update(p,N,True,True,fetcher(payload()));self.assertTrue(r['committed'])
            self.assertEqual(json.loads((p/RESULTS).read_text())['opaque-a']['score'],[2,1])
            settled=(p/RESULTS).read_bytes();self.assertFalse(update(p,N,True,True,fetcher(payload()))['committed'])
            self.assertEqual(settled,(p/RESULTS).read_bytes());self.assertEqual(before[REG],(p/REG).read_bytes());self.assertEqual(before['locks.json'],(p/'locks.json').read_bytes())
    def test_register_before_lock_preserves_identity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'locks.json').write_text('{}');(p/REG).write_text(json.dumps({'schema_version':1,'bindings':{}}))
            args=(p,'opaque-a','eng.1','401234567','Arsenal','Chelsea',K.isoformat(),T)
            b,saved=register_fixture(*args,fetcher(payload(False)),True);self.assertTrue(saved)
            self.assertEqual(json.loads((p/REG).read_text())['bindings']['opaque-a'],b)
            self.assertFalse(register_fixture(*args,fetcher(payload(False)),True)[1])
            (p/'locks.json').write_text(json.dumps(led()));(p/REG).write_text(json.dumps({'schema_version':1,'bindings':{}}))
            with self.assertRaises(ValueError):register_fixture(*args,fetcher(payload(False)),True)
    def test_workflow_pinned(self):
        import shutil
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);shutil.copytree(ROOT/'.github/workflows',p/'.github/workflows');verify_workflows(p)
            wf=p/'.github/workflows/v20-verified-results.yml';wf.write_text(wf.read_text()+'\n# changed')
            with self.assertRaises(RuntimeError):verify_workflows(p)
