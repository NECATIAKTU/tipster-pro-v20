import unittest
from datetime import date
from unittest.mock import patch
from test_v20_xg_opponent import OpponentTests
from v20_xg_pipeline import research_pipeline

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.rows=OpponentTests().rows()
        self.f=dict(match_id='target',home_id='A',away_id='B',date=date(2026,1,20))
    def test_core(self):
        r=research_pipeline(self.rows,[self.f]); self.assertFalse(r['promotion_allowed'])
        self.assertEqual(set(r['results'][0]['probabilities']),{'2.5','3.5','4.5','5.5','6.5'})
    def test_optional_failure(self):
        with patch('v20_xg_pipeline.stability_profile',side_effect=ValueError):
            r=research_pipeline(self.rows,[self.f])['results'][0]
        self.assertIsNotNone(r['probabilities']); self.assertIn('home_stability',r['errors'])
    def test_missing(self):
        self.assertIsNone(research_pipeline([], [self.f])['results'][0]['probabilities'])
    def test_isolation(self):
        r=research_pipeline(self.rows,[{},self.f])['results']; self.assertTrue(r[0]['errors']); self.assertIsNotNone(r[1]['probabilities'])

    def test_non_mapping_fixture_isolation(self):
        r=research_pipeline(self.rows,[None, 42, [], self.f])['results']
        for invalid in r[:3]:
            self.assertEqual(invalid['errors'], {'fixture': 'TypeError'})
            self.assertIsNone(invalid['probabilities'])
        self.assertIsNotNone(r[3]['probabilities'])
