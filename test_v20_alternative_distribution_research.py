import unittest
from v20_sparse_goal_recovery import evaluate
from v20_alternative_distribution_research import choose
from v20_tail_goal_challenger import negative_binomial,dispersion
from v20_goal_attack_research import probabilities
class AlternativeTests(unittest.TestCase):
    def test_invalid_mix(self):
        for x in (-1,2,float('nan'),True):
            with self.assertRaises(ValueError): evaluate([],set(),distribution_mix=x)
    def test_zero_dispersion(self):
        self.assertEqual(negative_binomial(3,dispersion([3]*30)),probabilities(3))
    def test_mixture_order(self):
        for mu in (.01,1,3,6,20):
            p=[.5*(a+b) for a,b in zip(probabilities(mu),negative_binomial(mu,.3))]
            self.assertTrue(all(0<=x<=1 for x in p));self.assertEqual(p,sorted(p,reverse=True))
    def test_empty_development(self):
        with self.assertRaises(ValueError): choose({0:{'metrics':{}}})
