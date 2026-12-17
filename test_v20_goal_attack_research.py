import unittest
from v20_goal_attack_research import probabilities, evaluate
class AttackResearchTest(unittest.TestCase):
    def test_monotone(self):
        p=probabilities(4)
        self.assertEqual(len(p),6)
        self.assertTrue(all(0<=b<=a<=1 for a,b in zip(p,p[1:])))
    def test_same_day_no_leak(self):
        rows=[dict(league='test',date='2026-01-01',home='h'+str(i),away='a'+str(i),home_goals=2,away_goals=1) for i in range(40)]
        self.assertEqual(evaluate(rows)['skipped'],40)
    def test_duplicate(self):
        r=dict(league='test',date='2026-01-01',home='h',away='a',home_goals=2,away_goals=1)
        with self.assertRaises(ValueError):evaluate([r,r])
