import copy,json,unittest
from datetime import timedelta
from test_v20_current_execution import CurrentExecutionTests
from v20_current_execution import make_receipt,validate_receipt
from v20_fixture_bindings185 import rehearse_bound,evidence_for,candidate_rows,stable_id,diagnostic
from v20_kabul import LINES,utc
from v20_results184 import verify_final

def receipt():
    c=CurrentExecutionTests();c.setUp();d,m,r=c.receipt_inputs()
    m['fixture_recheck']={'production':False,'publication_blocked':True,'counts':dict(unchanged=1,changed=0,missing=0,expired=0,new=0)}
    p=dict(probabilities=dict(zip(LINES,[90,80,70,40,20,10])),publish=False)
    r['rows'][0]['predictions']={'PUSULA X':p,'ATLAS X':p,'MERSIN':p,'V19':p,'CHAOS X':dict(p,scope='league_only')}
    return make_receipt(d,m,r)

def response(r,final=False):
    src=next(iter(r['output']['current_input']['fixture_identities'].values()))
    return {'header':{'id':src['event_id'],'leagues':[{'slug':src['league']}],'competitions':[{'id':src['event_id'],'date':src['kickoff'],'status':{'period':2 if final else 0,'type':{'name':'STATUS_FINAL' if final else 'STATUS_SCHEDULED','completed':final}},'competitors':[{'homeAway':'away','team':{'id':src['away_team_id'],'displayName':src['away']},'score':'1'},{'homeAway':'home','team':{'id':src['home_team_id'],'displayName':src['home']},'score':'2'}]}]}}

def do(r,raw=None,clock=None):
    n=utc(r['output']['as_of'])+timedelta(minutes=1)
    return rehearse_bound(r,evidence_for(r),n,lambda _:json.dumps(raw or response(r)).encode(),clock=clock or (lambda:n))

class FixtureBindings185(unittest.TestCase):
    def test_namespace_and_bound_lock_rehearsal(self):
        r=receipt();x=do(r)
        self.assertEqual(x['confirmed_fixture_count'],1);self.assertEqual(x['temporary_locked_count'],2)
        self.assertEqual(x['motor_counts'],{'PUSULA X':1,'MERSIN':1});self.assertEqual(x['retry_added'],0);self.assertFalse(x['locked']);self.assertTrue(x['publication_blocked'])
        b=x['binding_evidence'][0];self.assertEqual(b['match_id'],'espn:eng.1:456')
        self.assertEqual(b['receipt_sha256'],r['sha256']);self.assertEqual(x['skips']['outside_motor_country'],2)
        self.assertEqual(x['skips']['insufficient_team_history'],1)
        # The result verifier independently consumes the exact same namespaced fixture binding.
        n=utc(b['kickoff'])+timedelta(hours=3);v=verify_final(b,n,lambda _:json.dumps(response(r,True)).encode())
        self.assertEqual(v['match_id'],b['match_id']);self.assertEqual(v['score'],[2,1]);self.assertEqual(v['home_team_id'],b['home_team_id'])
    def test_provider_team_id_mismatch_even_same_name(self):
        r=receipt();p=response(r);p['header']['competitions'][0]['competitors'][0]['team']['id']='999'
        x=do(r,p);self.assertEqual(x['temporary_locked_count'],0);self.assertIn('team ID mismatch',x['rejected'][0]['reason'])
    def test_different_team_role_time_event_and_status_fail(self):
        for mutate in (
            lambda h,c:h.update(id='999'),
            lambda h,c:h.update(leagues=[{'slug':'eng.2'}]),
            lambda h,c:c.update(date='2026-12-15T20:01:00Z'),
            lambda h,c:c['competitors'][0]['team'].update(displayName='B U21'),
            lambda h,c:c['competitors'][0].update(homeAway='home'),
            lambda h,c:c['status']['type'].update(name='STATUS_IN_PROGRESS'),
        ):
            r=receipt();p=response(r);h=p['header'];mutate(h,h['competitions'][0]);x=do(r,p);self.assertEqual(x['confirmed_fixture_count'],0)
    def test_legacy_receipt_without_provider_metadata_fails_closed(self):
        r=receipt();d=r['inputs'];o=copy.deepcopy(r['output']);m=o.pop('current_input');m.pop('fixture_identities');r=make_receipt(d,m,o)
        with self.assertRaisesRegex(ValueError,'identity evidence missing'):do(r)
    def test_source_identity_different_names_never_guessed(self):
        r=receipt();d=r['inputs'];o=copy.deepcopy(r['output']);m=o.pop('current_input');m['fixture_identities']['456']['home']='A U21';r=make_receipt(d,m,o)
        x=do(r);self.assertEqual(x['provider_attempts'],0);self.assertEqual(x['skips']['team_identity_conflict'],1)
    def test_missing_recheck_and_recompute_mismatch_fail(self):
        r=receipt();n=utc(r['output']['as_of'])
        with self.assertRaises(ValueError):candidate_rows(r,{},n)
        o=copy.deepcopy(r['output']);m=o.pop('current_input');m['fixture_recheck']=None;r=make_receipt(r['inputs'],m,o)
        with self.assertRaises(ValueError):candidate_rows(r,evidence_for(r),n)
    def test_expired_receipt_rejected(self):
        r=receipt();n=utc(r['output']['as_of'])+timedelta(hours=3)
        with self.assertRaises(ValueError):candidate_rows(r,evidence_for(r),n)
    def test_match_begins_during_provider_verification(self):
        r=receipt();n=utc(r['output']['as_of'])+timedelta(minutes=1);k=utc(r['output']['rows'][0]['fixture']['tarih'])
        readings=iter([n,n,k]);x=do(r,clock=lambda:next(readings))
        self.assertEqual(x['temporary_locked_count'],0);self.assertEqual(x['skips']['expired_during_rehearsal'],1)
    def test_tampered_source_event_id_rejected_by_receipt(self):
        r=receipt();o=copy.deepcopy(r['output']);m=o.pop('current_input');m['fixture_identities']['456']['event_id']='999'
        with self.assertRaises(ValueError):make_receipt(r['inputs'],m,o)
    def test_stable_id_never_uses_composite_research_id(self):
        with self.assertRaises(ValueError):stable_id('eng.1','eng|A|B')
        self.assertNotEqual(stable_id('eng.1','123'),stable_id('eng.2','123'))
    def test_actual_packaged_diagnostic_no_fake_bindings(self):
        r=diagnostic();self.assertEqual(r['fixture_count'],836);self.assertEqual(r['composite_research_ids'],836)
        self.assertEqual(r['confirmed_fixture_count'],0);self.assertFalse(r['locked'])
