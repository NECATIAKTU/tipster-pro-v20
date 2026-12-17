import unittest
from v20_date_reference import inspect
from v20_kabul import utc
class DateReferenceTests(unittest.TestCase):
    def setUp(self):
        self.now=utc('2026-12-14T12:00Z'); self.r=dict(lig_kodu='eng.1',ev_sahibi='A',deplasman='B',tarih='2026-12-12',ev_gol=2,dep_gol=1,durum='FINISHED')
        self.h=dict(lig='eng.1',ev='A',dep='B',tarih='2026-12-12T15:00Z',ev_gol=2,dep_gol=1)
    def test_reference_only(self):
        x=inspect([self.r],[],self.now); self.assertEqual(x['counts'],{'REFERENCE_ONLY':1}); self.assertEqual(x['promoted'],0)
    def test_agree_not_promoted(self):
        x=inspect([self.r],[self.h],self.now); self.assertEqual(x['counts'],{'TIMED_SCORE_AGREES':1}); self.assertEqual(x['promoted'],0)
    def test_conflict(self):
        self.assertEqual(inspect([self.r],[dict(self.h,ev_gol=3)],self.now)['counts'],{'TIMED_SCORE_CONFLICT':1})
    def test_duplicate_conflict(self):
        self.assertEqual(inspect([self.r,dict(self.r,ev_gol=3)],[],self.now)['counts'],{'REFERENCE_CONFLICT':2})
    def test_future(self):
        self.assertEqual(inspect([dict(self.r,tarih='2026-12-14')],[],self.now)['invalid_count'],1)
    def test_bad_score(self):
        self.assertEqual(inspect([dict(self.r,ev_gol=True)],[],self.now)['invalid_count'],1)
