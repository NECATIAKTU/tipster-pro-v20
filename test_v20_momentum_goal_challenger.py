import unittest
from datetime import date,timedelta
from v20_momentum_goal_challenger import momentum_ratio,empirical_tail,evaluate
class MomentumTests(unittest.TestCase):
    def test_missing(self): self.assertEqual(momentum_ratio([],1,3),1)
    def test_rise(self):
        rows=[(None,0,0,1,1)]*10+[(None,4,0,1,1)]*5
        self.assertGreater(momentum_ratio(rows,1,3),1)
        self.assertLessEqual(momentum_ratio(rows,1,3),1.15)
    def test_tail(self):
        p=[.8,.6,.4,.2,.1,.05]; rows=[(None,3,2)]*20
        q=empirical_tail(p,rows,rows,rows)
        self.assertTrue(all(0<=v<=1 for v in q))
        self.assertEqual(list(q),sorted(q,reverse=True))
    def test_no_future(self):
        rows=[dict(date=(date(2025,1,1)+timedelta(days=i)).isoformat(),league='test',home='h' if i%2 else 'a',away='a' if i%2 else 'h',home_goals=i%4,away_goals=i%3) for i in range(100)]
        a=evaluate(rows,'2025-03-15'); b=evaluate([dict(r,home_goals=9) if r['date']>='2025-03-15' else r for r in rows],'2025-03-15')
        self.assertEqual(a['phases']['development'],b['phases']['development'])
