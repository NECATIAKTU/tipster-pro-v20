import unittest
from mersin_lab.motorlar import matrix

class MatrixGuard(unittest.TestCase):
    def test_bad_component_isolated(self):
        a=[.9,.8,.7,.6,.5,.4]; b=[.8,.7,.6,.5,.4,.3]
        expected=matrix([a,b])
        for bad in ([float('nan')]*6,[float('inf')]*6,[True]*6,[2]*6,[-1]*6,[.5],list(reversed(a)),42,['.5']*6):
            with self.subTest(bad=bad):
                self.assertEqual(matrix([a,b,bad]),expected)
                self.assertIsNone(matrix([a,bad]))
    def test_two_valid_required(self):
        self.assertIsNone(matrix([None,[.5]*6]))
        self.assertIsNone(matrix([None,None]))
    def test_existing_math_preserved(self):
        for p in matrix([[.2]*6,[.8]*6]):
            self.assertAlmostEqual(p,.5)
    def test_boundaries(self):
        q=matrix([[1,1,.5,.1,0,0],[1,.9,.5,.2,.1,0]])
        self.assertTrue(all(0<=x<=1 for x in q))
        self.assertEqual(q,sorted(q,reverse=True))

if __name__=='__main__': unittest.main()
