import unittest
from datetime import date
from v20_high_goal_discovery import audit

def case(p,g):return (date(2026,10,1),'test','test',p,g)
class DiscoveryTests(unittest.TestCase):
    def test_boundaries(self):
        r=audit([case([.9,.8,.65,.6,.5,.4],7)])
        self.assertEqual(r['3.5']['buckets'][-1]['hits'],1)
        self.assertEqual(r['4.5']['below_threshold_hits'],1)
    def test_total(self):
        r=audit([case([.8,.7,.6,.5,.4,.3],4),case([.8,.7,.6,.5,.4,.3],2)])
        self.assertEqual(r['3.5']['realized'],1)
        self.assertEqual(sum(x['n'] for x in r['3.5']['buckets']),2)
        self.assertEqual(r['4.5']['realized'],0)
    def test_invalid(self):
        with self.assertRaises(ValueError):audit([case([.8,.7,.9,.5,.4,.3],4)])
    def test_empty(self):self.assertIsNone(audit([])['6.5']['buckets'][0]['hit_rate'])
