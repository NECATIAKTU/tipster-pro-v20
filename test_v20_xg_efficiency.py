import unittest
from datetime import date,timedelta
from v20_xg_efficiency import efficiency
from test_v20_xg_opponent import OpponentTests

class EfficiencyTests(unittest.TestCase):
    def setUp(self):
        self.rows=OpponentTests().rows()
        self.scores=[dict(match_id=str(i),date=date(2026,1,1)+timedelta(days=i),home_id='A',away_id='B',home_goals=2,away_goals=1,verified_final=True) for i in range(12)]
    def run_model(self,cutoff=date(2026,1,20)):
        return efficiency(self.rows,self.scores,'A',cutoff,10,5)
    def test_neutral(self):
        self.assertEqual(self.run_model()['finishing'],0)
        self.assertFalse(self.run_model()['promotion_allowed'])
    def test_outlier(self):
        self.scores[-1]['home_goals']=20
        r=self.run_model(); self.assertLess(r['finishing'],r['raw_finishing'])
    def test_future(self):
        d=date(2026,1,9); a=self.run_model(d); self.scores[-1]['home_goals']=20
        self.assertEqual(a,self.run_model(d))
    def test_missing(self):
        self.scores=self.scores[:2]; self.assertIsNone(self.run_model()['finishing'])
    def test_identity(self):
        self.scores[-1]['home_id']='C'
        with self.assertRaises(ValueError): self.run_model()
    def test_duplicate(self):
        self.scores.append(self.scores[-1])
        with self.assertRaises(ValueError): self.run_model()
