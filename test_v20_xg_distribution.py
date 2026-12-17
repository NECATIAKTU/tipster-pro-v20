import unittest
from math import exp
from datetime import date
from v20_xg_distribution import tails, distribution_research

class DistributionTests(unittest.TestCase):
    def test_poisson(self):
        self.assertAlmostEqual(tails(2)['1.5'],1-3*exp(-2))
    def test_nb(self):
        self.assertAlmostEqual(tails(2,2)['1.5'],0.5)
    def test_zero(self):
        for r in (None,2,5,10):
            self.assertEqual(set(tails(0,r).values()),{0})
    def test_monotonic(self):
        for r in (None,2,5,10):
            v=list(tails(3,r).values()); self.assertEqual(v,sorted(v,reverse=True))
    def test_invalid(self):
        for x in (-1,float('nan'),True,31):
            with self.assertRaises(ValueError): tails(x)
        with self.assertRaises(ValueError): tails(2,0)
    def test_missing(self):
        self.assertIsNone(distribution_research([], 'a','b',date(2026,1,1))['models'])
