import unittest
from test_v20_fixture_staging import payload, get, NOW
from test_v20_history_staging import final
from v20_fixture_staging import LEAGUES, ALLOWED_LEAGUES, stage, report
from v20_history_staging import stage as history_stage
from v20_recovery_scope import RECOVERY_LEAGUES

class RecoveryScopeTest(unittest.TestCase):
    def test_default_unchanged(self):
        self.assertEqual(len(LEAGUES),10)
        from v20_owner_review187 import CANDIDATES
        self.assertEqual(len(ALLOWED_LEAGUES),21+len(CANDIDATES))
        self.assertTrue(set(CANDIDATES)<=set(ALLOWED_LEAGUES))
    def test_all_candidates_fixture_and_history(self):
        for code in RECOVERY_LEAGUES:
            with self.subTest(code=code):
                f=payload(); f['leagues'][0]['slug']=code
                h=final(); h['leagues'][0]['slug']=code
                self.assertFalse(stage(code,NOW,get(f))['fixtures'][0]['publish'])
                self.assertFalse(history_stage(code,NOW,get=get(h))['matches'][0]['publish'])
    def test_wrong_provider_league_rejected(self):
        for code in RECOVERY_LEAGUES:
            with self.subTest(code=code):
                self.assertEqual(report([code],NOW,get(payload()))['leagues'][0]['status'],'FAILED')
    def test_unknown_league_rejected(self):
        with self.assertRaises(ValueError): stage('unknown.1',NOW,get(payload()))
    def test_failure_isolation(self):
        r=report(['kor.1','eng.1'],NOW,get(payload()))
        self.assertEqual([x['status'] for x in r['leagues']],['FAILED','REVIEW_REQUIRED'])
        self.assertTrue(r['publication_blocked'])
