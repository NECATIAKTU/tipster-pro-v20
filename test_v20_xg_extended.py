import unittest
from datetime import date
from test_v20_xg_opponent import OpponentTests
from v20_xg_extended import extended,recover

class ExtendedTests(unittest.TestCase):
    def setUp(self):
        self.rows=OpponentTests().rows(); self.f=dict(match_id='target',home_id='A',away_id='B',date=date(2026,1,20),league='L')
    def test_recover(self):
        r,ids,c=recover(self.rows[1:], [self.rows]); self.assertEqual(len(r),24); self.assertEqual(ids,['0']); self.assertFalse(c)
    def test_conflict(self):
        r=[dict(x) for x in self.rows[:2]]; r[0]['xg']=3;r[1]['xga']=3
        self.assertEqual(recover(self.rows,[r])[2],['0'])
    def test_fallback(self):
        f=dict(self.f,home_id='B',away_id='A'); o=extended(self.rows,[f])['results'][0]; self.assertEqual(o['probability_source'],'venue_fallback_uncalibrated'); self.assertNotIn('1.5',o['probabilities'])
    def test_profiles(self):
        o=extended(self.rows,[self.f],league_by_match={str(i):'L' for i in range(12)})['results'][0]['extended']; self.assertEqual(o['league_n'],12); self.assertEqual(o['league_mean'],3); self.assertEqual(o['home']['continuity'],1); self.assertEqual(o['home_pressure'],2); self.assertEqual(len(o['weight_sensitivity']),3)
    def test_future(self):
        f=dict(self.f,date=date(2026,1,9)); self.assertEqual(extended(self.rows,[f]),extended([r for r in self.rows if r['date']<f['date']],[f]))
    def test_missing(self):
        self.assertIsNone(extended([], [self.f])['results'][0]['probabilities'])
    def test_isolation(self):
        o=extended(self.rows,[{},self.f]); self.assertFalse(o['promotion_allowed']); self.assertIsNotNone(o['results'][1]['probabilities'])
