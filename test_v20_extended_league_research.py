import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import evaluate
class ExtendedLeague(unittest.TestCase):
    def test_old_league_recent_teams(self):
        d=date(2026,1,1)
        old=[(d-timedelta(days=200+i),'eng.1','a','b',2,1) for i in range(35)]
        recent=[(d-timedelta(days=i),'eng.1','a','b',2,1) for i in range(1,5)]
        target=(d,'eng.1','a','b',2,1)
        self.assertFalse(evaluate(old+recent+[target],{target},relaxed=True)[0])
        self.assertEqual(evaluate(old+recent+[target],{target},relaxed=True,league_days=365)[0],{target})
        self.assertFalse(evaluate(old+[target],{target},relaxed=True,league_days=365)[0])
    def test_invalid_window(self):
        with self.assertRaises(ValueError): evaluate([],set(),league_days=0)
