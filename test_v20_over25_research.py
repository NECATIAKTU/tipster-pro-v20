import unittest
from datetime import timedelta
from v20_over25_research import fit,predict,metrics,CUTOFF
class TestOver25(unittest.TestCase):
    def setUp(self):
        self.ps=[.8,.66,.4,.2,.1,.04];self.case=(CUTOFF-timedelta(days=1),'l','m',self.ps,3)
    def test_future_excluded(self):
        self.assertEqual(fit([self.case]),fit([self.case,(CUTOFF,'l','x',self.ps,0)]))
    def test_nested_and_other_lines_unchanged(self):
        for v in ([0.]*10,[1.]*10):
            out=predict(self.ps,v);self.assertEqual(out[:1]+out[2:],self.ps[:1]+self.ps[2:]);self.assertTrue(out[0]>=out[1]>=out[2])
    def test_invalid_mapping(self):
        with self.assertRaises(ValueError):predict(self.ps,[float('nan')]*10)
    def test_counts(self):
        self.assertEqual(metrics([self.case])['correct'],1)
    def test_no_training(self):
        with self.assertRaises(ValueError):fit([(CUTOFF,'l','m',self.ps,3)])
if __name__=='__main__':unittest.main()
