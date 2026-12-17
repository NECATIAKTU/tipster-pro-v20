import unittest
from test_v20_mersin_candidates import CandidateTests
from v20_pusula_v3 import predict, features
from v20_pusula_v2 import predict as v2
class PusulaV3Tests(unittest.TestCase):
    def setUp(self):
        f=CandidateTests(); f.setUp(); self.f,self.rows=f.f,f.rows
    def test_baseline(self): self.assertEqual(predict(self.f,self.rows,90)['probabilities'],v2(self.f,self.rows,90,.1))
    def test_future(self): self.assertEqual(predict(self.f,self.rows,90,.1),predict(self.f,self.rows+[dict(self.rows[0],tarih=self.f['tarih'],ev_gol=30)],90,.1))
    def test_bounds(self):
        p=predict(self.f,self.rows,90,.2); self.assertTrue(all(0<=x<=1 for x in p['probabilities'])); self.assertTrue(all(a>=b for a,b in zip(p['probabilities'],p['probabilities'][1:]))); self.assertFalse(p['production'])
    def test_insufficient(self): self.assertIsNone(predict(self.f,self.rows[:10],90))
    def test_extreme_cap(self):
        rows=[dict(r,ev_gol=5) for r in self.rows]; extreme=[dict(r,ev_gol=30) for r in rows]; self.assertEqual(features(self.f,rows,90)[3],features(self.f,extreme,90)[3])
    def test_score_consistent_distribution(self): self.assertTrue(predict(self.f,self.rows,90,.1)['score_distribution_matches_blend'])
