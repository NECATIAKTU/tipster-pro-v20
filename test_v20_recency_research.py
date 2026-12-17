import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate
class RecencyTests(unittest.TestCase):
    def test_recent_form_and_coverage(self):
        d=date(2026,10,1)
        rows=[(d-timedelta(days=i+1),'eng.1','a','b',4 if i<5 else 0,2) for i in range(35)]
        target=(d,'eng.1','a','b',2,2)
        a,ar=evaluate(rows+[target],{target}); b,br=evaluate(rows+[target],{target},recency_half_life=60)
        self.assertEqual(a,b); self.assertEqual(b,{target}); self.assertNotEqual(ar,br)
    def test_no_future(self):
        d=date(2026,10,1); rows=[(d-timedelta(days=i+1),'eng.1','a','b',2,1) for i in range(35)]; target=(d,'eng.1','a','b',2,2)
        self.assertEqual(evaluate(rows+[target],{target},recency_half_life=60),evaluate(rows+[target,(d,'eng.1','a','c',20,0)],{target},recency_half_life=60))
    def test_invalid(self):
        for x in (0,True,366):
            with self.assertRaises(ValueError): evaluate([],set(),recency_half_life=x)
