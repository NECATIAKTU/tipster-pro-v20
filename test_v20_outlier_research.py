import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate
class OutlierTests(unittest.TestCase):
    def fixture(self):
        d=date(2026,10,1)
        rows=[(d-timedelta(days=i+1),'eng.1','a','b',12 if i==0 else 1,1) for i in range(35)]
        return rows,(d,'eng.1','a','b',4,0)
    def test_cap_changes_estimate_not_coverage(self):
        rows,t=self.fixture(); a,ar=evaluate(rows+[t],{t}); b,br=evaluate(rows+[t],{t},robust_excess=2.5)
        self.assertEqual(a,b); self.assertEqual(a,{t}); self.assertNotEqual(ar,br)
        self.assertEqual(rows[0][-2:],(12,1))
    def test_same_day_isolation(self):
        rows,t=self.fixture(); opts=dict(robust_excess=2.5,opponent_adjusted=True,league_distribution=True)
        self.assertEqual(evaluate(rows+[t],{t},**opts),evaluate(rows+[t,(t[0],t[1],'a','c',20,0)],{t},**opts))
    def test_invalid(self):
        for x in (0,True,6,float('nan')):
            with self.assertRaises(ValueError): evaluate([],set(),robust_excess=x)
