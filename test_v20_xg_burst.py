import unittest
from datetime import date
from v20_xg_burst import burst_profile
from test_v20_xg_opponent import OpponentTests

class BurstTests(unittest.TestCase):
    def setUp(self): self.rows=OpponentTests().rows(); self.cutoff=date(2026,1,20)
    def test_frequency(self):
        r=burst_profile(self.rows,'A',self.cutoff)
        self.assertEqual(r['historical_xg_frequencies'],{'2.5':1,'3.5':0,'4.5':0,'5.5':0,'6.5':0})
        self.assertFalse(r['promotion_allowed'])
    def test_future(self):
        d=date(2026,1,9)
        self.assertEqual(burst_profile(self.rows,'A',d),burst_profile([r for r in self.rows if r['date']<d],'A',d))
    def test_missing(self): self.assertIsNone(burst_profile(self.rows[:2],'A',self.cutoff)['mean_total_xg'])
    def test_venue(self): self.assertEqual(burst_profile(self.rows,'A',self.cutoff,venue='away')['matches'],0)
    def test_unpaired(self): self.assertEqual(burst_profile(self.rows[::2],'A',self.cutoff)['matches'],0)
    def test_invalid(self):
        with self.assertRaises(ValueError): burst_profile(self.rows,'A',self.cutoff,window=0)
    def test_monotone(self):
        self.rows[-2]['xg']=7; self.rows[-1]['xga']=7
        vals=list(burst_profile(self.rows,'A',self.cutoff)['historical_xg_frequencies'].values())
        self.assertEqual(vals,sorted(vals,reverse=True)); self.assertGreater(vals[-1],0)
