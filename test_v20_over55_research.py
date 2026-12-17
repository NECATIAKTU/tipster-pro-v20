import unittest
from datetime import timedelta
from v20_over55_research import fit,predict,metrics,CUTOFF
class TestOver55(unittest.TestCase):
    def setUp(self):
        self.ps=[.95,.88,.8,.75,.66,.2];self.case=(CUTOFF-timedelta(days=1),'l','m',self.ps,6)
    def test_future_excluded(self):
        self.assertEqual(fit([self.case]),fit([self.case,(CUTOFF,'l','x',self.ps,0)]))
    def test_nested_and_other_lines_unchanged(self):
        for v in ([0.]*10,[1.]*10):
            out=predict(self.ps,v);self.assertEqual(out[:4]+out[5:],self.ps[:4]+self.ps[5:]);self.assertTrue(out[3]>=out[4]>=out[5])
    def test_invalid_mapping(self):
        with self.assertRaises(ValueError):predict(self.ps,[float('nan')]*10)
    def test_counts(self):
        self.assertEqual(metrics([self.case])['correct'],1)
        self.assertEqual(metrics([(CUTOFF,'l','m',self.ps,5)])['wrong'],1)
    def test_correct_line_index(self):
        case=(CUTOFF,'l','m',[.9,.8,.76,.7,.3,.1],6)
        self.assertEqual(metrics([case])['qualified'],0)
        self.assertAlmostEqual(metrics([case])['brier'],.49)
        self.assertNotEqual(metrics([case],[0.]*10)['brier'],.49)
    def test_no_training(self):
        with self.assertRaises(ValueError):fit([(CUTOFF,'l','m',self.ps,6)])
if __name__=='__main__':unittest.main()
