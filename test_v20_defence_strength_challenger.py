import unittest
from v20_defence_strength_challenger import evaluate_defence
class DefenceStrengthTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(evaluate_defence([])['common'],0)
    def test_invalid_window(self):
        with self.assertRaises(ValueError): evaluate_defence([],True)
    def test_same_day(self):
        rows=[dict(league='test',date='2026-01-01',home=f'h{i}',away=f'a{i}',home_goals=2,away_goals=1) for i in range(40)]
        self.assertEqual(evaluate_defence(rows)['common'],0)
    def test_invalid_goals(self):
        with self.assertRaises(ValueError): evaluate_defence([dict(league='test',date='2026-01-01',home='h',away='a',home_goals=True,away_goals=1)])
    def test_models_and_constant_history(self):
        from datetime import date,timedelta
        rows=[dict(league='test',date=(date(2026,1,1)+timedelta(days=i)).isoformat(),home='h',away='a',home_goals=2,away_goals=1) for i in range(40)]
        r=evaluate_defence(rows)
        self.assertEqual(r['common'],10)
        for line in r['models']['BASE']:
            self.assertAlmostEqual(r['models']['BASE'][line]['brier'],r['models']['RECENCY_DEFENCE'][line]['brier'])
    def test_duplicate(self):
        r=dict(league='test',date='2026-01-01',home='h',away='a',home_goals=2,away_goals=1)
        with self.assertRaises(ValueError): evaluate_defence([r,r])
