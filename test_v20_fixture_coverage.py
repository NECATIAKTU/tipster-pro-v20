import unittest
from v20_fixture_coverage import scope
from v20_fixture_staging import stage, report, LEAGUES
from test_v20_fixture_staging import NOW, payload, get
class CoverageTest(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(scope()),48)
        self.assertTrue(set(LEAGUES)<=set(scope()))
    def test_expanded(self):
        d=payload(); d['leagues'][0]['slug']='esp.1'
        with self.assertRaises(ValueError): stage('esp.1',NOW,get(d))
        r=report(['esp.1'],NOW,get(d),expanded=True)
        self.assertEqual(len(r['leagues'][0]['fixtures']),1)
        self.assertFalse(r['leagues'][0]['fixtures'][0]['publish'])
        self.assertTrue(r['publication_blocked'])
    def test_unknown(self):
        with self.assertRaises(ValueError): stage('unknown',NOW,get(payload()),expanded=True)

    def test_recovery_scope_opt_in(self):
        from v20_recovery_scope import RECOVERY_LEAGUES
        from v20_owner_review187 import CANDIDATES
        self.assertEqual(set(scope(recovery=True)),set(scope())|set(RECOVERY_LEAGUES)|set(CANDIDATES))
        self.assertTrue(set(RECOVERY_LEAGUES)<=set(scope(recovery=True)))
        self.assertNotIn('kor.1',scope())
    def test_recovery_expanded(self):
        d=payload(); d['leagues'][0]['slug']='kor.1'
        r=report(['kor.1'],NOW,get(d),expanded=True)
        self.assertEqual(len(r['leagues'][0]['fixtures']),1)
        self.assertTrue(r['publication_blocked'])
