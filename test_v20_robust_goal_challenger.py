import unittest
from datetime import date,timedelta
from v20_robust_goal_challenger import evaluate,robust_ratio,form_ratio
class RobustTests(unittest.TestCase):
    def test_empty(self): self.assertEqual(robust_ratio([],1,3),1)
    def test_outlier(self):
        normal=[(None,2,0,1,1)]*14
        self.assertLess(robust_ratio(normal+[(None,12,0,1,1)],1,3),form_ratio(normal+[(None,12,0,1,1)],1,3))
        self.assertEqual(robust_ratio(normal+[(None,12,0,1,1)],1,3),robust_ratio(normal+[(None,20,0,1,1)],1,3))
    def test_ordinary(self):
        rows=[(None,2,0,1,1)]*15
        self.assertEqual(robust_ratio(rows,1,3),form_ratio(rows,1,3))
    def test_no_future(self):
        rows=[dict(date=(date(2025,1,1)+timedelta(days=i)).isoformat(),league='test',home='h' if i%2 else 'a',away='a' if i%2 else 'h',home_goals=i%4,away_goals=i%3) for i in range(100)]
        a=evaluate(rows,'2025-03-15'); b=evaluate([dict(r,home_goals=9) if r['date']>='2025-03-15' else r for r in rows],'2025-03-15')
        self.assertEqual(a['phases']['development'],b['phases']['development']); self.assertEqual(a['chosen_on_development'],b['chosen_on_development'])
        self.assertEqual({v['2.5']['n'] for v in a['phases']['holdout'].values()},{27})
