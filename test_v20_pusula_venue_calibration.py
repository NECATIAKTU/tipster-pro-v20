import unittest
from datetime import datetime,timedelta,timezone
from v20_pusula_venue_calibration import venue_rates,probs,metrics
class VenueTest(unittest.TestCase):
    def setUp(self):
        t=datetime(2026,6,1,tzinfo=timezone.utc)
        self.f=dict(tarih=t.isoformat(),lig='x',ev='A',dep='B')
        self.rows=[dict(tarih=(t-timedelta(days=i+1)).isoformat(),lig='x',ev='A' if i%2 else 'B',dep='B' if i%2 else 'A',ev_gol=2,dep_gol=1) for i in range(40)]
    def test_venue_baseline(self):
        h,a,_=venue_rates(self.f,self.rows); self.assertAlmostEqual(h,2); self.assertAlmostEqual(a,1)
    def test_future_and_other_league(self):
        baseline=venue_rates(self.f,self.rows)
        self.assertEqual(baseline,venue_rates(self.f,self.rows+[dict(self.rows[0],tarih=self.f['tarih'],ev_gol=30),dict(self.rows[0],lig='y',ev_gol=30)]))
    def test_insufficient(self):
        self.assertIsNone(venue_rates(self.f,self.rows[:29]))
    def test_probability_order(self):
        p=probs(venue_rates(self.f,self.rows)); self.assertEqual(len(p),6); self.assertTrue(all(0<=x<=1 for x in p)); self.assertEqual(p,sorted(p,reverse=True))
    def test_no_escape(self):
        p=[.95,.64,.4,.2,.1,.05]; self.assertEqual(metrics([(None,'x',4,{'a':p})],'a')['selected'],0)
if __name__=='__main__':unittest.main()
