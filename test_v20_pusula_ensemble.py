import unittest
from v20_pusula_ensemble import blend,decision
class EnsembleTest(unittest.TestCase):
    def test_blend(self):
        a={'probabilities':[.9,.8,.7,.4,.2,.1]}; b={'probabilities':[.8,.6,.4,.2,.1,0]}
        p=blend([a,b,b],(.5,.25,.25)); self.assertAlmostEqual(p[1],.7); self.assertTrue(all(x>=y for x,y in zip(p,p[1:])))
    def test_no_escape(self): self.assertIsNone(decision([.99,.64,.4,.3,.2,.1]))
    def test_highest(self): self.assertEqual(decision([.9,.8,.7,.65,.2,.1]),4.5)
    def test_invalid(self):
        with self.assertRaises(ValueError): blend([],(-1,1,1))
