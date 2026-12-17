import unittest
from test_v20_lock_preview import PreviewTests
from v20_lock_preview import collect_candidates, preview
from v20_lock_rehearsal import rehearse
from v20_kabul import utc

class CandidateContractTests(unittest.TestCase):
    def test_single_candidate_contract(self):
        receipt = PreviewTests().receipt()
        now = utc(receipt['output']['as_of'])
        ledger, report = collect_candidates(receipt, now)
        self.assertEqual(report, preview(receipt, now))
        self.assertEqual(len(ledger), report['candidate_count'])
        self.assertEqual(rehearse(receipt, now)['persisted_in_temporary_workspace'], len(ledger))
    def test_expired_contract(self):
        receipt = PreviewTests().receipt()
        now = utc(receipt['output']['rows'][0]['fixture']['tarih'])
        ledger, report = collect_candidates(receipt, now)
        self.assertEqual(ledger, {})
        self.assertEqual(rehearse(receipt, now)['persisted_in_temporary_workspace'], 0)
