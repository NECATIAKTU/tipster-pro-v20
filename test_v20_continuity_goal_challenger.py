import unittest
from datetime import date,timedelta
from v20_continuity_goal_challenger import continuity_distribution,evaluate
class ContinuityTests(unittest.TestCase):
    def test_monotonic(self):
        p=continuity_distribution([(None,2,1)]*40,[(None,3,1)]*8,[(None,1,3)]*8)
        self.assertEqual(list(p),sorted(p,reverse=True)); self.assertTrue(all(0<=v<=1 for v in p))
    def test_scoring_signal(self):
        l=[(None,2,1)]*40
        low=continuity_distribution(l,[(None,0,0)]*15,[(None,0,0)]*15)
        high=continuity_distribution(l,[(None,4,4)]*15,[(None,4,4)]*15)
        self.assertTrue(all(a<b for a,b in zip(low,high)))
    def test_large_score(self):
        p=continuity_distribution([(None,12,1)]*40,[],[])
        self.assertGreater(p[-1],.8)
    def test_no_future(self):
        rows=[dict(date=(date(2025,1,1)+timedelta(days=i)).isoformat(),league='test',home='h' if i%2 else 'a',away='a' if i%2 else 'h',home_goals=i%4,away_goals=i%3) for i in range(100)]
        a=evaluate(rows,'2025-03-15'); b=evaluate([dict(r,home_goals=9) if r['date']>='2025-03-15' else r for r in rows],'2025-03-15')
        self.assertEqual(a['phases']['development'],b['phases']['development'])

    def test_zero_goal_prior_does_not_invent_high_goals(self):
        self.assertEqual(continuity_distribution([(None,0,0)]*30,[],[]),(0.,)*6)
    def test_coverage_reconciles(self):
        rows=[dict(date=(date(2025,1,1)+timedelta(days=i)).isoformat(),league='test',home='h' if i%2 else 'a',away='a' if i%2 else 'h',home_goals=1,away_goals=1) for i in range(100)]
        r=evaluate(rows,'2025-03-15')
        self.assertEqual(sum(sum(c.values()) for c in r['coverage'].values()),len(rows))
        for phase,c in r['coverage'].items():
            self.assertEqual(c['eligible'],r['phases'][phase]['BASE']['2.5']['n'])
        self.assertGreater(r['coverage']['development']['league_history'],0)
