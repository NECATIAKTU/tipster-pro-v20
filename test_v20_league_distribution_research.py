import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import league_tail,evaluate
from v20_goal_attack_research import probabilities

class LeagueDistributionTests(unittest.TestCase):
    def test_distribution_coherent(self):
        p=league_tail(3,[(date.today(),0,0),(date.today(),5,4)],[1,1]); self.assertEqual(len(p),6); self.assertTrue(all(0<=x<=1 for x in p)); self.assertEqual(p,sorted(p,reverse=True))
    def test_empty_fallback(self):
        self.assertEqual(league_tail(3,[],[]),probabilities(3))
    def test_isolation_and_temporal(self):
        d=date(2026,10,1); rows=[(d-timedelta(days=i+1),'eng.1','a','b',3,1) for i in range(35)]; t=(d,'eng.1','a','b',2,2); opts=dict(league_distribution=True); a=evaluate(rows+[t],{t},**opts); self.assertEqual(a,evaluate(rows+[t,(d,'eng.1','b','a',20,0),(d+timedelta(days=1),'eng.1','a','b',20,0)]+[(x[0],'ger.1','a','b',20,0) for x in rows],{t},**opts)); self.assertEqual(a[0],{t})
    def test_same_coverage(self):
        d=date(2026,10,1); rows=[(d-timedelta(days=i+1),'eng.1','a','b',3,1) for i in range(35)]; t=(d,'eng.1','a','b',2,2); self.assertEqual(evaluate(rows+[t],{t})[0],evaluate(rows+[t],{t},league_distribution=True)[0])
