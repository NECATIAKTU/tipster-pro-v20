import unittest
from test_v20_lock_preview import PreviewTests
from v20_current_execution import run_lock_rehearsal
from v20_current_readiness import assess_current
from v20_kabul import utc

class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.receipt=PreviewTests().receipt()
        self.now=utc(self.receipt['output']['as_of'])
        self.report=run_lock_rehearsal(self.receipt,self.now)
    def test_never_authorizes(self):
        r=self.report['release_readiness']
        self.assertTrue(r['publication_blocked'])
        self.assertIn('LIVE_PRODUCTION_NOT_IMPLEMENTED',r['reasons'])
        self.assertIn('FIXTURE_RECHECK_MISSING',r['reasons'])
    def test_wrong_receipt(self):
        self.report['receipt_sha256']='bad'
        with self.assertRaises(ValueError): assess_current(self.receipt,self.report,self.now)
    def test_incomplete_rehearsal(self):
        self.report['retry_added']=1
        self.assertIn('DURABLE_REHEARSAL_INCOMPLETE',assess_current(self.receipt,self.report,self.now)['reasons'])
    def test_forged_candidate_count(self):
        self.report['candidate_count'] += 1
        with self.assertRaises(ValueError): assess_current(self.receipt,self.report,self.now)
    def test_expired_candidates(self):
        now=utc(self.receipt['output']['rows'][0]['fixture']['tarih'])
        result=assess_current(self.receipt,self.report,now)
        self.assertEqual(result['current_candidate_count'],0)
        self.assertIn('LOCK_CANDIDATES_EXPIRED',result['reasons'])
        self.assertIn('NO_LOCK_CANDIDATES',result['reasons'])
    def test_future_rehearsal(self):
        from datetime import timedelta
        self.report['as_of']=(self.now+timedelta(seconds=1)).isoformat()
        with self.assertRaises(ValueError): assess_current(self.receipt,self.report,self.now)

    def test_missing_independent_evidence(self):
        self.assertIn('INDEPENDENT_CALCULATION_MISSING', self.report['release_readiness']['reasons'])
    def test_bound_independent_evidence(self):
        from v20_ingest_commit import payload_hash
        evidence=dict(receipt_sha256=self.receipt['sha256'], calculation_sha256=payload_hash({k:v for k,v in self.receipt['output'].items() if k!='current_input'}), production=False, publication_blocked=True)
        report=run_lock_rehearsal(self.receipt,self.now,evidence)
        self.assertNotIn('INDEPENDENT_CALCULATION_MISSING',report['release_readiness']['reasons'])
        self.assertTrue(report['release_readiness']['publication_blocked'])
        report['independent_calculation']['calculation_sha256']='bad'
        with self.assertRaisesRegex(ValueError,'evidence mismatch'):
            assess_current(self.receipt,report,self.now)
