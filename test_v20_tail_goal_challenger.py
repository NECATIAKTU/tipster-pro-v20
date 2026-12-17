import unittest
from datetime import date,timedelta
from v20_tail_goal_challenger import evaluate,negative_binomial,dispersion,probabilities
class TailTests(unittest.TestCase):
    def test_poisson_limit(self): self.assertEqual(negative_binomial(3,0),probabilities(3))
    def test_monotonic(self):
        for mu in (0,.1,2,5,10):
            for a in (0,.01,.15,.5):
                p=negative_binomial(mu,a); self.assertEqual(p,sorted(p,reverse=True)); self.assertTrue(all(0<=x<=1 for x in p))
    def test_tail(self): self.assertGreater(negative_binomial(3,.15)[-1],probabilities(3)[-1])
    def test_dispersion(self):
        self.assertEqual(dispersion([3]*30),0); self.assertGreater(dispersion([0,8]*30),0)
    def test_invalid(self):
        with self.assertRaises(ValueError): negative_binomial(2,-1)
    def test_holdout(self):
        rows=[dict(date=(date(2025,1,1)+timedelta(days=i)).isoformat(),league='test',home='h',away='a',home_goals=i%4,away_goals=i%3) for i in range(100)]
        a=evaluate(rows,'2025-03-15'); b=evaluate([dict(r,home_goals=9) if r['date']>='2025-03-15' else r for r in rows],'2025-03-15')
        self.assertEqual(a['phases']['development'],b['phases']['development']); self.assertEqual(a['chosen_on_development'],b['chosen_on_development'])
        self.assertEqual({x['3.5']['n'] for x in a['phases']['holdout'].values()},{27})
