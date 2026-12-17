"""Regression checks for preserved Mersin formulas on valid inputs."""
import math
import unittest
from mersin_lab import motorlar as m

class OriginalMathParity(unittest.TestCase):
    def test_poisson_reference(self):
        for mu in (0, .1, 1, 2.5, 5, 12):
            for k, p in enumerate(m.poisson(mu), 1):
                self.assertAlmostEqual(p, 1-sum(math.exp(-mu)*mu**j/math.factorial(j) for j in range(k+1)))
    def test_matrix_reference(self):
        a=[.9,.8,.7,.6,.5,.4]; b=[.8,.7,.6,.5,.4,.3]
        expected=[1/(1+1/math.sqrt(x*y/((1-x)*(1-y)))) for x,y in zip(a,b)]
        for x,y in zip(m.matrix([a,b]),expected): self.assertAlmostEqual(x,y)
    def test_matrix_invalid_component(self):
        a=[.9,.8,.7,.6,.5,.4]; b=[.8,.7,.6,.5,.4,.3]
        for bad in ([float('nan')]*6, a[::-1], [True]*6, [0]*5):
            self.assertEqual(m.matrix([a,b,bad]),m.matrix([a,b]))
            self.assertIsNone(m.matrix([a,bad]))
    def test_pusula_reference(self):
        rows=[{'ev_gol':i%5,'dep_gol':i%3} for i in range(60)]
        self.assertEqual(m.pusula(rows),[sum(r['ev_gol']+r['dep_gol']>line for r in rows)/60 for line in m.LINES])
