import unittest
from datetime import date
from v20_goal_market_research import analyze, LINES
class TestMarkets(unittest.TestCase):
    def setUp(self):
        self.day=date(2025,1,2); self.row=dict(match_id='a',date=date(2025,1,1),home_minutes=[5,45,80],away_minutes=[50,90])
    def test_lines(self):
        for v in analyze(2,1,[],self.day)['models'].values():
            self.assertEqual(tuple(v),LINES); self.assertEqual(list(v.values()),sorted(v.values(),reverse=True))
    def test_halves(self):
        r=analyze(2,1,[self.row],self.day); self.assertEqual((r['first_half'],r['second_half']),(2,3)); self.assertEqual((r['early_goal_rate'],r['late_goal_rate']),(1,1))
    def test_mutual(self): self.assertEqual(analyze(2,1,[self.row],self.day)['mutual_two_rate'],1)
    def test_one_sided(self): self.assertEqual(analyze(2,1,[dict(self.row,away_minutes=[])],self.day)['one_sided_three_rate'],1)
    def test_no_history(self): self.assertIsNone(analyze(2,1,[],self.day)['first_half'])
    def test_cutoff_duplicate(self):
        r=analyze(2,1,[self.row,self.row,dict(self.row,date=self.day)],self.day); self.assertEqual((r['sample_n'],r['rejected']),(1,2))
    def test_zero(self): self.assertEqual(analyze(0,0,[],self.day)['poisson_mutual_two'],0)
    def test_invalid(self):
        with self.assertRaises(ValueError): analyze(float('nan'),1,[],self.day)
    def test_bad_minutes(self): self.assertEqual(analyze(2,1,[dict(self.row,home_minutes=[91])],self.day)['rejected'],1)
    def test_research(self): self.assertFalse(analyze(2,1,[],self.day)['promotion_allowed'])
