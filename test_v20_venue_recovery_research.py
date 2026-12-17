import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate

class VenueNormalizationTest(unittest.TestCase):
    def test_sparse_venue_prior_changes_not_coverage(self):
        d=date(2026,10,1)
        rows=[(d-timedelta(days=i+10),'eng.1','c','d',4,1) for i in range(35)]
        rows += [(d-timedelta(days=i+1),'eng.1','b','a',4,1) for i in range(4)]
        target=(d,'eng.1','a','b',2,2)
        a,ar=evaluate(rows+[target],{target},relaxed=True)
        b,br=evaluate(rows+[target],{target},relaxed=True,venue_normalized=True)
        self.assertEqual(a,b); self.assertEqual(b,{target})
        self.assertNotEqual(ar['metrics'],br['metrics'])
    def test_same_day_and_future_do_not_change_prior(self):
        d=date(2026,10,1)
        rows=[(d-timedelta(days=i+1),'eng.1','b','a',4,1) for i in range(35)]
        target=(d,'eng.1','a','b',2,2)
        opts=dict(relaxed=True,venue_normalized=True)
        a=evaluate(rows+[target],{target},**opts)
        b=evaluate(rows+[target,(d,'eng.1','a','c',20,0),(d+timedelta(days=1),'eng.1','b','a',20,0)],{target},**opts)
        self.assertEqual(a,b)
