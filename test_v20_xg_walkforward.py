import unittest
from datetime import date
from test_v20_xg_opponent import OpponentTests
from v20_xg_walkforward import evaluate

class WalkForwardTests(unittest.TestCase):
    def setUp(self):
        self.rows=OpponentTests().rows()
        self.f=dict(match_id='target',home_id='A',away_id='B',date=date(2026,1,20),home_goals=2,away_goals=1,final_verified=True)
    def test_metrics(self):
        r=evaluate(self.rows,[self.f]); self.assertEqual(r['evaluated'],1)
        for m in r['metrics'].values():
            self.assertEqual(m['2.5']['observed_rate'],1); self.assertEqual(m['3.5']['observed_rate'],0)
            self.assertAlmostEqual(m['2.5']['brier'],(1-m['2.5']['mean_probability'])**2)
        self.assertFalse(r['promotion_allowed'])
    def test_empty(self):
        r=evaluate([], [self.f]); self.assertEqual(r['skipped'],1); self.assertIsNone(r['metrics']['poisson']['2.5']['brier'])
    def test_future(self):
        d=self.f['date']; extra=[dict(r,match_id='future'+r['match_id'],date=d) for r in self.rows]
        self.assertEqual(evaluate(self.rows,[self.f]),evaluate(self.rows+extra,[self.f]))
    def test_duplicate(self):
        with self.assertRaises(ValueError): evaluate(self.rows,[self.f,self.f])
    def test_unverified(self):
        with self.assertRaises(ValueError): evaluate(self.rows,[dict(self.f,final_verified=False)])
    def test_bad_score(self):
        with self.assertRaises(ValueError): evaluate(self.rows,[dict(self.f,home_goals=True)])
    def test_mismatch(self):
        with self.assertRaises(ValueError): evaluate(self.rows,[dict(self.f,match_id=self.rows[0]['match_id'])])
