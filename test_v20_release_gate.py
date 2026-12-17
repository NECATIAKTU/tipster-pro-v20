import unittest
from datetime import datetime, timezone
from v20_release_gate import assess
class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.m={'run_id':'abc'}
        self.d={'dvm_stage3.json':{'as_of':self.now.isoformat(),'eligible_fixture_ids':['a'],'snapshot_stale':True,'live_verified':False}}
        self.o={'run_id':'abc','as_of':self.now.isoformat(),'production':False,'live_verified':False,'publication_blocked':True,'rows':[{'id':'a','predictions':{'X':{'publish':False}}}],'counts':{'X':1},'special_groups':{'TOP_ELIT':[],'FIRSAT':[],'GOL_KESIF':[],'YILDIZ':{str(i+0.5):[] for i in range(2,7)}}}
    def test_offline_blocked(self):
        r=assess(self.m,self.d,self.o,self.now); self.assertTrue(r['publication_blocked']); self.assertIn('STALE_FIXTURE_SOURCE',r['reasons'])
    def test_wrong_run(self):
        self.o['run_id']='wrong'
        with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)
    def test_missing_fixture(self):
        self.o['rows']=[]
        with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)
    def test_invalid_count(self):
        self.o['counts']={'X':2}
        with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)
    def test_publish_flag(self):
        self.o['rows'][0]['predictions']['X']['publish']=True
        with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)
    def test_forged_provider_not_authority(self):
        self.assertTrue(assess(self.m,self.d,self.o,self.now,{'live_verified':True})['publication_blocked'])

    def test_nested_star_guard(self):
        self.o['special_groups']['YILDIZ']['2.5']=[{'id':'a','publish':True}]
        with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)

    def discovery(self, **changes):
        row=dict(id='a',publish=False,production=False,locked=False,cizgi=3.5,model_yuzdesi=70,kalibrasyon_tahmini=65,tarih='2026-12-15T00:00:00Z')
        row.update(changes)
        self.o['special_groups']['GOL_KESIF']=[row]
        return row
    def test_discovery_valid_still_blocked(self):
        self.discovery()
        self.assertTrue(assess(self.m,self.d,self.o,self.now)['publication_blocked'])
    def test_discovery_invalid_values(self):
        for changes in ({'cizgi':2.5},{'cizgi':7.5},{'model_yuzdesi':float('nan')},{'kalibrasyon_tahmini':64},{'model_yuzdesi':101},{'tarih':'2026-12-22T00:00:00Z'},{'tarih':self.now.isoformat()}):
            with self.subTest(changes=changes):
                self.discovery(**changes)
                with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)
    def test_discovery_duplicates(self):
        row=self.discovery()
        self.o['special_groups']['GOL_KESIF'].append(dict(row))
        with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)

    def test_duplicate_eligible(self):
        self.d['dvm_stage3.json']['eligible_fixture_ids']=['a','a']
        with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)

    def test_unmatched_fixture_does_not_block_offline_audit(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        self.d['dvm_stage3.json']['eligible_fixture_ids']=['a','b']
        self.d.update({'history.json':[], 'team_stage5.json':{}, 'league_stage4.json':{}})
        fixture={'lig':'eng.1','ev':'A','dep':'B'}
        self.o['rows'][0]['fixture']=fixture
        with patch('v20_motor_inputs.MotorInputs',return_value=SimpleNamespace(fixtures={'a':fixture})):
            r=assess(self.m,self.d,self.o,self.now)
            self.assertEqual(r['unmatched_fixture_count'],1)
            self.assertTrue(r['publication_blocked'])
            self.o['rows'][0]['fixture']={}
            with self.assertRaises(ValueError): assess(self.m,self.d,self.o,self.now)
