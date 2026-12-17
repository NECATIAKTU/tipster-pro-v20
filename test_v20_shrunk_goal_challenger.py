import unittest
from datetime import date,timedelta
from v20_shrunk_goal_challenger import evaluate
class JointGoalTests(unittest.TestCase):
    def rows(self):
        return [dict(date=(date(2025,1,1)+timedelta(days=i)).isoformat(),league='test',home='h',away='a',home_goals=i%4,away_goals=i%3) for i in range(100)]
    def test_holdout_cannot_change_selection(self):
        rows=self.rows(); a=evaluate(rows,'2025-03-15'); b=evaluate([dict(r,home_goals=9) if r['date']>='2025-03-15' else r for r in rows],'2025-03-15')
        self.assertEqual(a['phases']['development'],b['phases']['development']); self.assertEqual(a['chosen_on_development'],b['chosen_on_development'])
    def test_common(self):
        r=evaluate(self.rows(),'2025-03-15'); self.assertEqual({v['2.5']['n'] for v in r['phases']['holdout'].values()},{27})
    def test_empty(self): self.assertIsNone(evaluate([],'2025-03-15')['chosen_on_development'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): evaluate(self.rows()*2,'2025-03-15')
