import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate
from v20_bayes_research import choose,LINES
class BayesTests(unittest.TestCase):
    def fixture(self):
        d=date(2026,10,1)
        rows=[(d-timedelta(days=i+1),'eng.1','a','b' if i<8 else 'c',5 if i<8 else 1,1) for i in range(35)]
        return rows,(d,'eng.1','a','b',4,0)
    def test_default(self):
        rows,t=self.fixture(); self.assertEqual(evaluate(rows+[t],{t}),evaluate(rows+[t],{t},bayes_strength=5))
    def test_strength(self):
        rows,t=self.fixture(); a,ar=evaluate(rows+[t],{t},bayes_strength=3); b,br=evaluate(rows+[t],{t},bayes_strength=10)
        self.assertEqual(a,b); self.assertEqual(a,{t}); self.assertNotEqual(ar,br)
    def test_invalid(self):
        for x in (0,True,31,float('nan')):
            with self.assertRaises(ValueError): evaluate([],set(),bayes_strength=x)
    def test_selection_ignores_holdout(self):
        def report(dev,hold): return {'metrics':{phase+'_strict':{l:dict(n=10,brier=b,qualified=0,correct=0) for l in LINES} for phase,b in [('development',dev),('reused_holdout',hold)]}}
        self.assertEqual(choose({3:report(.1,.9),5:report(.2,.01)}),3)
