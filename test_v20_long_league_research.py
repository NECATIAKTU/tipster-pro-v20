import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate
class LongLeagueTest(unittest.TestCase):
    def test_two_season_prior(self):
        d=date(2026,12,1); t=(d,'eng.1','a','b',2,1)
        rows=[(d-timedelta(days=400+i),'eng.1','c','e',2,1) for i in range(35)]
        rows += [(d-timedelta(days=i+1),'eng.1','a','b',1,1) for i in range(4)]
        self.assertFalse(evaluate(rows+[t],{t},relaxed=True,league_days=365,team_days=365)[0])
        self.assertEqual(evaluate(rows+[t],{t},relaxed=True,league_days=730,team_days=365)[0],{t})
    def test_no_borrow_from_other_league(self):
        d=date(2026,12,1); t=(d,'eng.1','a','b',2,1)
        rows=[(d-timedelta(days=400+i),'eng.2','a','b',2,1) for i in range(35)]
        self.assertFalse(evaluate(rows+[t],{t},relaxed=True,league_days=730,team_days=365)[0])
