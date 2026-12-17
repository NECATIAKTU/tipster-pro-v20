import unittest
import math
from v20_goal_attack_research import probabilities
from olympus_lab.math_core import independent_poisson, goal_probabilities

class PoissonPrecisionTests(unittest.TestCase):
    def test_rare_tail(self):
        self.assertGreater(probabilities(.001)[-1], 0)
        self.assertAlmostEqual(probabilities(.001)[-1]/(math.exp(-.001)*.001**7/math.factorial(7)), 1, places=3)
    def test_reference(self):
        for h,a in [(0,0),(.1,.2),(1.2,1.7),(4,5),(10,10)]:
            expected=goal_probabilities(independent_poisson(h,a))
            for p,q in zip(probabilities(h+a),expected.values()):
                self.assertAlmostEqual(p,q,places=10)
    def test_bounds_and_order(self):
        for x in [0,.0001,.01,.1,1,3,8,20,100,200]:
            p=probabilities(x)
            self.assertTrue(all(0<=v<=1 for v in p))
            self.assertEqual(p,sorted(p,reverse=True))
    def test_invalid(self):
        for x in [True,-1,float('nan'),float('inf'),201,'3']:
            with self.assertRaises(ValueError): probabilities(x)
