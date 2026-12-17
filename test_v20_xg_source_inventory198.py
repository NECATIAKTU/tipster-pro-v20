import unittest
from v20_xg_source_inventory198 import inventory
from test_v20_openplay_coverage import CoverageTest


class InventoryTest(CoverageTest):
    def test_inventory_states(self):
        result = inventory([self.p, self.p, self.p/'missing'])
        self.assertEqual(len(result['sources']), 2)
        self.assertEqual(result['sources'][0]['coverage_states'], {'PARTIAL':1,'OBSERVED_COMPLETE':1,'NO_SHOTS':1,'NO_XG':1})
        self.assertEqual(result['sources'][1]['status'], 'UNUSABLE_EXPORT')
        self.assertFalse(result['promotion_allowed'])
        self.assertFalse(result['source_truth_verified'])

    def test_empty_inventory(self):
        self.assertEqual(inventory([])['sources'], [])

    def test_tampered_inventory(self):
        (self.p/'shots.csv').write_text('bad')
        self.assertEqual(inventory([self.p])['sources'][0]['status'], 'UNUSABLE_EXPORT')
