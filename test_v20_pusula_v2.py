import unittest
from test_v20_mersin_candidates import CandidateTests
from v20_pusula_v2 import predict
class PusulaTests(unittest.TestCase):
    def setUp(self):
        f=CandidateTests(); f.setUp(); self.f=f.f; self.rows=f.rows
    def test_monotonic(self):
        p=predict(self.f,self.rows,90,.1); self.assertTrue(all(0<=x<=1 for x in p)); self.assertTrue(all(a>=b for a,b in zip(p,p[1:])))
    def test_future(self):
        self.assertEqual(predict(self.f,self.rows,90,.1),predict(self.f,self.rows+[dict(self.rows[0],tarih=self.f['tarih'],ev_gol=30)],90,.1))
    def test_team(self):
        self.assertNotEqual(predict(self.f,self.rows,90,.1),predict(dict(self.f,ev='C',dep='D'),self.rows,90,.1))
    def test_insufficient(self): self.assertIsNone(predict(self.f,self.rows[:10],90,.1))
    def test_weight(self):
        with self.assertRaises(ValueError): predict(self.f,self.rows,90,1.)
