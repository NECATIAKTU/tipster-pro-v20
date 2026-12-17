import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate

class DisjointTests(unittest.TestCase):
    def test_sparse_prior_changes_not_coverage(self):
        d=date(2026,10,1)
        rows=[(d-timedelta(days=i+10),'eng.1','c','d',2,1) for i in range(35)]
        rows += [(d-timedelta(days=i+1),'eng.1','a','b',5,4) for i in range(4)]
        target=(d,'eng.1','a','b',2,2)
        opts=dict(relaxed=True,venue_normalized=True)
        a,ar=evaluate(rows+[target],{target},**opts)
        b,br=evaluate(rows+[target],{target},disjoint_prior=True,**opts)
        self.assertEqual(a,b); self.assertEqual(b,{target}); self.assertNotEqual(ar,br)
    def test_future_and_same_day(self):
        d=date(2026,10,1)
        rows=[(d-timedelta(days=i+1),'eng.1','a','b',2,1) for i in range(35)]
        target=(d,'eng.1','b','a',2,2)
        opts=dict(relaxed=True,venue_normalized=True,disjoint_prior=True)
        self.assertEqual(evaluate(rows+[target],{target},**opts),evaluate(rows+[target,(d,'eng.1','b','c',20,0),(d+timedelta(days=1),'eng.1','b','a',20,0)],{target},**opts))
