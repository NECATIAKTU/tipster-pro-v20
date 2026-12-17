import unittest
import json
from pathlib import Path
from v20_fixture_gap_audit199 import audit

class GapAudit(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).parent / 'v20_data/rehearsal194'
        self.f = json.loads((base/'fixtures_1.json').read_text())
        self.r = json.loads((base/'receipt.json').read_text())
    def test_counts(self):
        result = audit(self.f, self.r)
        self.assertEqual(result['counts'], {'has_output':145,'no_output':19,'unmatched':3})
        self.assertEqual(len(result['gaps']),22)
        self.assertEqual(len(result['held']),2)
        self.assertTrue(result['publication_blocked'])
        self.assertTrue(all(not x['publish'] for x in result['gaps']))
    def test_duplicate_receipt(self):
        self.r['output']['rows'].append(self.r['output']['rows'][0])
        with self.assertRaises(ValueError): audit(self.f,self.r)
    def test_duplicate_source(self):
        self.f['leagues'][0]['fixtures'].append(self.f['leagues'][0]['fixtures'][0])
        with self.assertRaises(ValueError): audit(self.f,self.r)
