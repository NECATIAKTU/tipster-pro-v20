import unittest
from v20_pusula_v5 import recent_rates
from v20_pusula_v4 import distribution
class TestRecent(unittest.TestCase):
    def test_missing(self): self.assertIsNone(recent_rates({'ev':'A','dep':'B'},[]))
    def test_rates(self):
        rows=[dict(ev='A',dep='B',ev_gol=3,dep_gol=1) for _ in range(30)]
        for prior in (2,5,10):
            r=recent_rates({'ev':'A','dep':'B'},rows,prior)
            p=distribution(*r,'poisson')['probabilities']
            self.assertTrue(all(0<=x<=1 for x in p)); self.assertEqual(p,sorted(p,reverse=True))
    def test_recent_change(self):
        rows=[dict(ev='A',dep='B',ev_gol=1,dep_gol=1) for _ in range(30)]
        changed=rows[:-5]+[dict(ev='A',dep='B',ev_gol=5,dep_gol=1) for _ in range(5)]
        self.assertGreater(recent_rates({'ev':'A','dep':'B'},changed)[0],recent_rates({'ev':'A','dep':'B'},rows)[0])
if __name__=='__main__': unittest.main()
