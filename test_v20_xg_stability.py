import unittest
from datetime import date
from v20_xg_stability import stability_profile
from test_v20_xg_opponent import OpponentTests

class StabilityTests(unittest.TestCase):
    def setUp(self): self.rows=OpponentTests().rows(); self.cutoff=date(2026,1,20)
    def test_constant(self):
        r=stability_profile(self.rows,'A',self.cutoff)
        self.assertEqual(r['attack']['dispersion'],0)
        self.assertEqual(r['attack']['share_at_least_1_5'],1)
        self.assertFalse(r['promotion_allowed'])
    def test_outlier(self):
        self.rows[-2]['xg']=8; self.rows[-1]['xga']=8
        r=stability_profile(self.rows,'A',self.cutoff)['attack']
        self.assertGreater(r['dispersion'],0); self.assertEqual(r['median'],2)
        self.assertGreater(r['recent_change'],0)
    def test_missing(self): self.assertIsNone(stability_profile(self.rows[:2],'A',self.cutoff)['attack'])
    def test_unpaired(self): self.assertEqual(stability_profile(self.rows[::2],'A',self.cutoff)['matches'],0)
    def test_future(self):
        d=date(2026,1,9)
        self.assertEqual(stability_profile(self.rows,'A',d),stability_profile([r for r in self.rows if r['date']<d],'A',d))
    def test_venue(self): self.assertEqual(stability_profile(self.rows,'A',self.cutoff,venue='away')['matches'],0)
    def test_zero(self):
        for r in self.rows: r['xg']=r['xga']=0
        self.assertIsNone(stability_profile(self.rows,'A',self.cutoff)['attack']['coefficient_of_variation'])
    def test_invalid(self):
        with self.assertRaises(ValueError): stability_profile(self.rows,'A',self.cutoff,window=0)
