import unittest
from datetime import date,timedelta
from v20_form_goal_challenger import evaluate,form_ratio,MODELS
class FormTests(unittest.TestCase):
    def test_empty(self): self.assertAlmostEqual(form_ratio([],1,3),1)
    def test_recent(self):
        x=[(None,1,0,1,1)]*10+[(None,4,0,1,1)]*5
        self.assertGreater(form_ratio(x,1,3),form_ratio(x[::-1],1,3))
    def test_no_future(self):
        rows=[dict(date=(date(2025,1,1)+timedelta(days=i)).isoformat(),league='test',home='h' if i%2 else 'a',away='a' if i%2 else 'h',home_goals=i%4,away_goals=i%3) for i in range(100)]
        a=evaluate(rows,'2025-03-15'); b=evaluate([dict(r,home_goals=9) if r['date']>='2025-03-15' else r for r in rows],'2025-03-15')
        self.assertEqual(a['phases']['development'],b['phases']['development']); self.assertEqual(a['chosen_on_development'],b['chosen_on_development'])
        self.assertEqual({v['2.5']['n'] for v in a['phases']['holdout'].values()},{27})
    def test_duplicate(self):
        r=dict(date='2025-01-01',league='test',home='h',away='a',home_goals=1,away_goals=2)
        with self.assertRaises(ValueError): evaluate([r,r],'2025-02-01')
