import unittest
from test_v20_lock_preview import PreviewTests
from v20_current_execution import run_lock_rehearsal
from v20_kabul import utc

class IntegrationTests(unittest.TestCase):
    def test_bound_diagnostic(self):
        receipt=PreviewTests().receipt()
        result=run_lock_rehearsal(receipt,utc(receipt['output']['as_of']))
        self.assertEqual(result['receipt_sha256'],receipt['sha256'])
        self.assertEqual(result['persisted_in_temporary_workspace'],1)
        self.assertFalse(result['production'])
        self.assertTrue(result['publication_blocked'])
    def test_reject_tamper(self):
        receipt=PreviewTests().receipt()
        receipt['sha256']='bad'
        with self.assertRaises(ValueError): run_lock_rehearsal(receipt,utc(receipt['output']['as_of']))
