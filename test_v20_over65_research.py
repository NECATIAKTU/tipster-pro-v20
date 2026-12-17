import unittest
from datetime import timedelta
from v20_over65_research import fit,predict,metrics,CUTOFF
class TestOver65(unittest.TestCase):
    def setUp(self):
        self.ps=[.95,.88,.8,.75,.70,.66]
        self.case=(CUTOFF-timedelta(days=1),'l','m',self.ps,7)
    def test_future_excluded(self):
        self.assertEqual(fit([self.case]),fit([self.case,(CUTOFF,'l','x',self.ps,0)]))
    def test_other_lines_unchanged(self):
        for v in ([0.]*10,[1.]*10):
            out=predict(self.ps,v);self.assertEqual(out[:5],self.ps[:5]);self.assertTrue(0<=out[5]<=out[4])
    def test_invalid_mapping(self):
        with self.assertRaises(ValueError):predict(self.ps,[float('nan')]*10)
    def test_counts(self):
        self.assertEqual(metrics([self.case])['correct'],1)
        self.assertEqual(metrics([(CUTOFF,'l','m',self.ps,6)])['wrong'],1)
    def test_correct_line_index(self):
        case=(CUTOFF,'l','m',[.9,.8,.76,.7,.66,.1],7)
        self.assertEqual(metrics([case])['qualified'],0)
        self.assertAlmostEqual(metrics([case])['brier'],.81)
        self.assertNotAlmostEqual(metrics([case],[0.]*10)['brier'],.81)
    def test_no_training(self):
        with self.assertRaises(ValueError):fit([(CUTOFF,'l','m',self.ps,7)])
if __name__=='__main__':unittest.main()
