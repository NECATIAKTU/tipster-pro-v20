import unittest
from datetime import date
from test_v20_xg_walkforward import WalkForwardTests
from v20_xg_validation import validate

class ValidationTests(unittest.TestCase):
    def setUp(self):
        t=WalkForwardTests(); t.setUp(); self.rows=t.rows; self.f=dict(t.f,league_id='L')
    def test_split(self):
        r=validate(self.rows,[self.f],self.f['date'],minimum=1)
        for p in r['global_results'].values():
            self.assertEqual(p['development']['total'],0)
            self.assertEqual(p['holdout']['total'],1)
            self.assertTrue(p['holdout']['sample_sufficient'])
        self.assertEqual(r['global_results'],r['leagues']['L'])
        self.assertFalse(r['promotion_allowed'])
    def test_small(self):
        r=validate(self.rows,[self.f],self.f['date']); self.assertFalse(r['global_results']['180']['holdout']['sample_sufficient'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): validate(self.rows,[self.f,self.f],self.f['date'])
    def test_missing_league(self):
        with self.assertRaises(ValueError): validate(self.rows,[dict(self.f,league_id=None)],self.f['date'])
    def test_gap(self):
        r=validate(self.rows,[self.f],self.f['date']); m=r['global_results']['180']['holdout']['metrics']['poisson']['2.5']; self.assertAlmostEqual(m['calibration_gap'],m['mean_probability']-1)
