import unittest
from mersin_lab.motorlar import mersin
from mersin_lab.motor_ulke_filtresi import izin_var, DAGILIM

class MersinMixGuard(unittest.TestCase):
    def test_invalid_component_isolation(self):
        a=[.9,.8,.7,.6,.5,.4]; b=[.8,.7,.6,.5,.4,.3]
        for bad in ([float('nan')]*6,[float('inf')]*6,[True]*6,[2]*6,[-1]*6,[.5],a[::-1],42,['.5']*6,None):
            with self.subTest(bad=bad):
                self.assertEqual(mersin([a,b,bad]),mersin([a,b]))
                self.assertIsNone(mersin([a,bad]))
    def test_original_mean(self):
        self.assertEqual(mersin([[0]*6,[1]*6]),[.5]*6)
        self.assertEqual(mersin([[.25]*6,[.5]*6,[.75]*6]),[.5]*6)
    def test_boundaries(self):
        q=mersin([[1,1,.5,.1,0,0],[1,.9,.5,.2,.1,0]])
        self.assertEqual(q,sorted(q,reverse=True))
        self.assertTrue(all(0<=x<=1 for x in q))
    def test_mix_scope(self):
        countries={c for cs in DAGILIM.values() if isinstance(cs,list) for c in cs}
        for c in countries:
            self.assertTrue(izin_var('MERSIN',c+'.1'),c)
        self.assertFalse(izin_var('MERSIN','zzz.1'))
        self.assertFalse(izin_var('MERSIN',''))

if __name__=='__main__': unittest.main()
