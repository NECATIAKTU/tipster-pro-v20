import unittest
from math import nextafter
from v20_goal_choice import LINES, choose
from v20_pusula_selection import select
from v20_kabul import pick

class GoalChoiceTests(unittest.TestCase):
    def vec(self, values): return dict(zip(LINES, values))
    def test_exact_boundary(self):
        self.assertEqual(choose(self.vec([1,.9,.8,.7,.65,.1]),unit=True),'5.5 UST')
        self.assertEqual(choose(self.vec([1,nextafter(.65,0),.4,.3,.2,.1]),unit=True),'RISKLI')
    def test_invalid_vectors(self):
        for v in [{},dict(self.vec([99,80,70,60,50,40]), extra=1),self.vec([True,0,0,0,0,0]),self.vec([float('nan'),0,0,0,0,0]),self.vec([10**500,0,0,0,0,0])]:
            with self.subTest(v=v), self.assertRaises(ValueError): pick(v)
    def test_pusula_bool(self):
        with self.assertRaises(ValueError): select({'probabilities':[True,.9,.8,.7,.6,.5]})
    def test_parity(self):
        for v in [[99,64,40,30,20,10],[99,80,70,65,50,20],[99,95,90,85,80,65]]:
            self.assertEqual(pick(self.vec(v)),select({'probabilities':[x/100 for x in v]})['choice'])
    def test_no_mutation(self):
        v=self.vec([99,80,70,65,50,20]); original=v.copy(); choose(v); self.assertEqual(v,original)
