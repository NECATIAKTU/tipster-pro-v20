import unittest
from test_v20_xg_walkforward import WalkForwardTests
from v20_xg_paired_validation import paired_validate
class PairedTests(unittest.TestCase):
    def setUp(self):
        t=WalkForwardTests(); t.setUp(); self.rows=t.rows; self.f=dict(t.f,league_id='L')
    def test_matched(self):
        r=paired_validate(self.rows,[self.f],self.f['date'],1)['global_results']['holdout']; self.assertEqual(r['matched'],1)
        for w in r['windows'].values():
            m=w['metrics']['poisson']['2.5']; self.assertEqual(m['n'],1); self.assertEqual(m['positives'],1); self.assertFalse(m['sample_sufficient']); self.assertEqual(sum(b['n'] for b in m['bins']),1)
    def test_empty(self):
        r=paired_validate([], [self.f],self.f['date'])['global_results']['holdout']; self.assertEqual(r['excluded'],1); self.assertIsNone(r['windows']['90']['metrics']['poisson']['2.5']['brier'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): paired_validate(self.rows,[self.f,self.f],self.f['date'])
