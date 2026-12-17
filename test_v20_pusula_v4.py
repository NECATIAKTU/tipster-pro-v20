import unittest
from v20_pusula_v4 import total_pmf, distribution, MODELS, rates
class V4Tests(unittest.TestCase):
    def test_mass(self):
        for alpha in (0,1e-12,.1,.5):
            p=total_pmf(12,alpha); self.assertAlmostEqual(sum(p),1); self.assertAlmostEqual(sum(i*x for i,x in enumerate(p)),12,places=5)
    def test_monotone(self):
        for m in MODELS:
            p=distribution(2,1,.2,m); v=p['probabilities']; self.assertTrue(all(0<=x<=1 for x in v)); self.assertTrue(all(a>=b for a,b in zip(v,v[1:]))); self.assertFalse(p['production'])
    def test_invalid_model(self):
        with self.assertRaises(ValueError): distribution(2,1,.2,'unknown')
    def test_invalid_rate(self):
        with self.assertRaises(ValueError): total_pmf(-1,.2)
    def test_insufficient(self): self.assertIsNone(rates({},[]))
    def test_poisson_split(self):
        self.assertEqual(distribution(2.4,1.3,0,'poisson')['experimental_score'],[2,1])
