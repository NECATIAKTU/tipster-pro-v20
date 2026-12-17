import unittest,json
from test_v20_verified_history import VerifiedHistoryTests
from test_v20_fixture_staging import payload
from v20_current_execution import prepare, make_receipt, validate_receipt
from v20_ingest_commit import payload_hash
from v20_motor_inputs import MotorInputs

class CurrentExecutionTests(unittest.TestCase):
    def setUp(self):
        self.f=VerifiedHistoryTests();self.f.setUp()
    def get(self,url):
        if 'scoreboard' not in url:return self.f.get(url)
        p=payload();e=p['events'][0];e['id']='456';e['competitions'][0]['id']='456'
        for t,n in zip(e['competitions'][0]['competitors'],('A','B')):t['team']['displayName']=n
        return json.dumps(p).encode()
    def run_prepare(self,get=None):
        return prepare([],self.f.review(),self.f.bank,{},self.f.now,get or self.get,('eng.1',))
    def test_current_fixture_and_history(self):
        d,m=self.run_prepare();self.assertEqual(m['history_added'],1);self.assertEqual(m['matched_count'],1)
        gate=MotorInputs(*(d[n] for n in ('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))
        self.assertEqual(len(gate.get('456',180)['history']),1);self.assertFalse(m['production'])
    def test_expanded_scope_forwarded(self):
        from unittest.mock import patch
        with patch("v20_current_execution.report", wraps=__import__("v20_fixture_staging").report) as probe:
            prepare([],self.f.review(),self.f.bank,{},self.f.now,self.get,("eng.1",),expanded=True)
            self.assertTrue(probe.call_args.kwargs["expanded"])
    def test_recheck_stable(self):
        d,m=prepare([],self.f.review(),self.f.bank,{},self.f.now,self.get,('eng.1',),recheck_clock=lambda:self.f.now)
        self.assertEqual(m['fixture_recheck']['counts']['unchanged'],1)
    def test_recheck_changed(self):
        calls=0
        def get(url):
            nonlocal calls
            raw=self.get(url)
            if 'scoreboard' in url:
                calls+=1
                if calls>1:
                    obj=json.loads(raw);obj['events'][0]['competitions'][0]['competitors'][0]['team']['displayName']='Changed'
                    return json.dumps(obj).encode()
            return raw
        with self.assertRaisesRegex(ValueError,'Fixture changed'):
            prepare([],self.f.review(),self.f.bank,{},self.f.now,get,('eng.1',),recheck_clock=lambda:self.f.now)
    def test_blocked_fixture(self):
        self.f.bank['karantina']['456']={};d,m=self.run_prepare();self.assertEqual(m['fixture_count'],0)
    def test_source_failure(self):
        def fail(url):
            if 'scoreboard' in url:raise OSError('DNS')
            return self.get(url)
        with self.assertRaises(ValueError):self.run_prepare(fail)
    def receipt_inputs(self):
        d,m=self.run_prepare()
        gate=MotorInputs(*(d[n] for n in ('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))
        result=dict(as_of=gate.now.isoformat(),window=180,production=False,live_verified=False,publication_blocked=True,rows=[dict(id=i,fixture=f,predictions={}) for i,f in gate.fixtures.items()])
        return d,m,result
    def test_receipt_roundtrip(self):
        d,m,r=self.receipt_inputs(); receipt=make_receipt(d,m,r)
        self.assertEqual(validate_receipt(json.loads(json.dumps(receipt))),receipt)
        self.assertEqual(receipt['inputs']['history.json'],d['history.json'])
    def test_receipt_tamper(self):
        d,m,r=self.receipt_inputs(); receipt=make_receipt(d,m,r)
        receipt['inputs']['history.json'][0]['ev_gol']=9
        with self.assertRaises(ValueError):validate_receipt(receipt)
    def test_receipt_rejects_mismatched_output_even_with_new_digest(self):
        d,m,r=self.receipt_inputs(); receipt=make_receipt(d,m,r)
        receipt['output']['rows']=[]
        receipt['sha256']=payload_hash({k:v for k,v in receipt.items() if k!='sha256'})
        with self.assertRaises(ValueError):validate_receipt(receipt)
    def test_receipt_rejects_publish(self):
        d,m,r=self.receipt_inputs(); r['production']=True
        with self.assertRaises(ValueError):make_receipt(d,m,r)
if __name__=='__main__':unittest.main()
