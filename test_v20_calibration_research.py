import unittest
from datetime import date
from v20_calibration_research import fit,transform,metrics,CUTOFF
class CalibrationTests(unittest.TestCase):
    def setUp(self):self.c=(date(2026,1,1),'x','strict',(.9,.7,.5,.3,.1,.01),3)
    def test_future_excluded(self):self.assertEqual(fit([self.c]),fit([self.c,(CUTOFF,'x','strict',self.c[3],10)]))
    def test_monotone(self):
        v=fit([self.c]);self.assertEqual(v,sorted(v));p=transform(self.c[3],v);self.assertEqual(p,sorted(p,reverse=True))
    def test_empty(self):
        with self.assertRaises(ValueError):fit([])
    def test_invalid(self):
        with self.assertRaises(ValueError):transform([.1,.9,0,0,0,0],fit([self.c]))
    def test_metrics(self):self.assertEqual(metrics([self.c])['2.5']['correct'],1)
