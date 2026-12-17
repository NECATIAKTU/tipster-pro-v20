import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate
class ExtendedTeamTest(unittest.TestCase):
    def test_old_team_only_when_needed(self):
        d=date(2026,12,1)
        rows=[(d-timedelta(days=200+i),'eng.1','a','b',2,1) for i in range(4)]
        rows += [(d-timedelta(days=i+1),'eng.1','c','d',1,1) for i in range(35)]
        target=(d,'eng.1','a','b',2,1)
        self.assertFalse(evaluate(rows+[target],{target},relaxed=True)[0])
        self.assertEqual(evaluate(rows+[target],{target},relaxed=True,team_days=365)[0],{target})
    def test_future_and_other_league_excluded(self):
        d=date(2026,12,1); target=(d,'eng.1','a','b',2,1)
        rows=[(d-timedelta(days=i+1),'eng.1','c','d',1,1) for i in range(35)]
        rows += [(d-timedelta(days=200+i),'eng.2','a','b',2,1) for i in range(4)]
        rows += [(d+timedelta(days=i),'eng.1','a','b',2,1) for i in range(5)]
        self.assertFalse(evaluate(rows+[target],{target},relaxed=True,team_days=365)[0])
    def test_invalid_window(self):
        with self.assertRaises(ValueError): evaluate([],set(),team_days=366)
