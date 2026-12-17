import math
import unittest
from v20_tail_goal_challenger import negative_binomial, probabilities

class NegativeBinomialPrecisionTests(unittest.TestCase):
    def test_geometric_exact(self):
        for mu in (.00001, .001, .1, 1, 3, 20, 200):
            q = mu/(1+mu)
            for k,p in enumerate(negative_binomial(mu,1),2):
                self.assertAlmostEqual(p/q**k,1,places=10)
    def test_shape_two_exact(self):
        for mu in (.00001,.001,.1,3,20,200):
            q=mu/(2+mu)
            for k,p in enumerate(negative_binomial(mu,.5),2):
                self.assertAlmostEqual(p/(q**k*(1+k*(1-q))),1,places=10)
    def test_near_poisson(self):
        for mu in (.001,.1,1,3,20):
            for p,q in zip(negative_binomial(mu,1e-8),probabilities(mu)):
                self.assertAlmostEqual(p,q,places=7)
    def test_bounds_and_order(self):
        for mu in (0,.00001,.001,.1,1,3,20,100,200):
            for a in (0,1e-8,.01,.15,.5,1,10):
                p=negative_binomial(mu,a)
                self.assertEqual(p,sorted(p,reverse=True))
                self.assertTrue(all(0<=x<=1 for x in p))
    def test_invalid(self):
        for mu,a in ((True,.1),(3,True),(-1,.1),(201,.1),(3,-1),(float('nan'),.1),(3,float('inf')),('3',.1)):
            with self.assertRaises(ValueError): negative_binomial(mu,a)
