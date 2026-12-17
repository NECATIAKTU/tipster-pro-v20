import unittest
from datetime import date
from v20_xg_matchup import matchup
from test_v20_xg_opponent import OpponentTests

class MatchupTests(unittest.TestCase):
    def setUp(self): self.rows=OpponentTests().rows(); self.d=date(2026,1,20)
    def test_pressure(self):
        r=matchup(self.rows,'A','B',self.d); p=r['diagnostics']
        self.assertEqual((p['home_pressure'],p['away_pressure'],p['total_pressure'],p['mutual_pressure'],p['pressure_gap']),(2,1,3,1,1))
        self.assertFalse(r['promotion_allowed'])
    def test_missing(self): self.assertIsNone(matchup(self.rows[:2],'A','B',self.d)['diagnostics'])
    def test_venue(self): self.assertIsNone(matchup(self.rows,'B','A',self.d)['diagnostics'])
    def test_future(self):
        d=date(2026,1,9)
        self.assertEqual(matchup(self.rows,'A','B',d),matchup([r for r in self.rows if r['date']<d],'A','B',d))
    def test_unpaired(self): self.assertIsNone(matchup(self.rows[::2],'A','B',self.d)['diagnostics'])
    def test_age(self): self.assertIsNone(matchup(self.rows,'A','B',self.d,max_age_days=2)['diagnostics'])
    def test_invalid(self):
        with self.assertRaises(ValueError): matchup(self.rows,'A','A',self.d)
