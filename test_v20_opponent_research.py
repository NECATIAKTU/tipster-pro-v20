import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate

class OpponentTests(unittest.TestCase):
    def setUp(self):
        d=date(2026,10,1); self.d=d
        self.rows=[(d-timedelta(days=i+1),'eng.1','a','b',4,1) for i in range(35)] + [(d-timedelta(days=i+1),'eng.1','c','e',1,3) for i in range(35)]
        self.target=(d,'eng.1','a','b',2,2)
    def test_same_coverage_different_math(self):
        a,ar=evaluate(self.rows+[self.target],{self.target}); b,br=evaluate(self.rows+[self.target],{self.target},opponent_adjusted=True)
        self.assertEqual(a,b); self.assertEqual(b,{self.target}); self.assertNotEqual(ar,br)
    def test_same_day_and_future(self):
        opts={'opponent_adjusted':True}; r=self.rows+[self.target]; t={self.target}
        self.assertEqual(evaluate(r,t,**opts),evaluate(r+[(self.d,'eng.1','a','c',30,0),(self.d+timedelta(days=1),'eng.1','c','b',30,0)],t,**opts))
    def test_other_league(self):
        r=self.rows+[self.target]; t={self.target}; opts={'opponent_adjusted':True}
        self.assertEqual(evaluate(r,t,**opts),evaluate(r+[(x[0],'ger.1','a','b',30,0) for x in self.rows],t,**opts))
