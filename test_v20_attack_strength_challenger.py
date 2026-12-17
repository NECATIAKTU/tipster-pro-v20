import unittest
from v20_attack_strength_challenger import evaluate_attack
class AttackStrengthTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(evaluate_attack([])['common'],0)
    def test_invalid_window(self):
        with self.assertRaises(ValueError): evaluate_attack([],True)
    def test_same_day(self):
        rows=[dict(league='test',date='2026-01-01',home=f'h{i}',away=f'a{i}',home_goals=2,away_goals=1) for i in range(40)]
        self.assertEqual(evaluate_attack(rows)['common'],0)
    def test_invalid_goals(self):
        with self.assertRaises(ValueError): evaluate_attack([dict(league='test',date='2026-01-01',home='h',away='a',home_goals=True,away_goals=1)])
