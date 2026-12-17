import unittest
from v20_pusula_preserve import inspect
class Preserve(unittest.TestCase):
    def setUp(self):
        self.f=dict(lig='L',ev='A',dep='B',tarih='2026-12-01T00:00:00Z')
        self.rows=[dict(lig='L',ev='C',dep='D',tarih=f'2026-11-{i%28+1:02}T00:00:00Z',ev_gol=2,dep_gol=2) for i in range(30)]
    def test_original_survives_missing_team(self):
        r=inspect(self.f,self.rows); self.assertEqual(r['original_line'],3.5); self.assertEqual(set(r['probabilities']),{'original'}); self.assertFalse(r['publish'])
    def test_future_excluded(self):
        self.assertEqual(inspect(self.f,[dict(x,tarih='2027-01-01T00:00:00Z') for x in self.rows])['status'],'missing')
    def test_no_15_escape(self):
        r=inspect(self.f,[dict(x,ev_gol=1,dep_gol=1) for x in self.rows]); self.assertIsNone(r['original_line'])
    def test_other_league_excluded(self):
        self.assertEqual(inspect(self.f,[dict(x,lig='X') for x in self.rows])['status'],'missing')
