import unittest
from test_v20_lock_preview import PreviewTests
from v20_lock_rehearsal import rehearse
from v20_kabul import utc

class RehearsalTests(unittest.TestCase):
    def test_durable(self):
        r=PreviewTests().receipt()
        result=rehearse(r,utc(r['output']['as_of']))
        self.assertEqual(result['persisted_in_temporary_workspace'],1)
        self.assertEqual(result['retry_added'],0)
        self.assertFalse(result['locked'])
        self.assertTrue(result['publication_blocked'])
    def test_expired(self):
        r=PreviewTests().receipt()
        self.assertEqual(rehearse(r,utc(r['output']['rows'][0]['fixture']['tarih']))['persisted_in_temporary_workspace'],0)
    def test_tampered(self):
        r=PreviewTests().receipt(); r['output']['production']=True
        with self.assertRaises(ValueError): rehearse(r,utc(r['output']['as_of']))

    def test_wrong_persisted_content(self):
        from unittest.mock import patch
        r=PreviewTests().receipt()
        with patch('v20_lock_rehearsal.load_ledger',return_value={}):
            with self.assertRaisesRegex(ValueError,'persisted lock content mismatch'):
                rehearse(r,utc(r['output']['as_of']))
