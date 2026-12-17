import unittest
from datetime import datetime, timezone
from v20_reference_depth import depth

NOW=datetime(2026,12,14,tzinfo=timezone.utc)
def ref(day,home='A',score=2,source='OpenFootball'):
    return dict(lig_kodu='test',tarih=day,ev_sahibi=home,deplasman='B',ev_gol=score,dep_gol=1,durum='FINISHED',kaynak=source)
def timed(day,home='A'):
    return dict(lig='test',tarih=day+'T12:00:00+00:00',ev=home,dep='B',ev_gol=2,dep_gol=1)
class TestDepth(unittest.TestCase):
    def test_windows_and_margin(self):
        r=depth([ref('2026-12-13'),ref('2026-12-12'),ref('2025-12-14'),ref('2024-12-14'),ref('2012-01-01')],[],[],NOW)
        self.assertEqual(list(r['windows'].values()),[1,1,2,3,3]); self.assertEqual(r['promoted'],0)
    def test_duplicate(self):
        r=depth([ref('2026-10-01'),ref('2026-10-01',source='Football-Data')],[],[],NOW)
        self.assertEqual(r['windows']['90'],1)
    def test_conflict(self):
        r=depth([ref('2026-10-01'),ref('2026-10-01',score=3)],[],[],NOW)
        self.assertEqual(r['windows']['90'],0)
    def test_timed_and_held(self):
        r=depth([ref('2026-10-01'),ref('2026-10-03','C'),ref('2026-10-05','D')],[timed('2026-10-01'),timed('2026-10-04','C')],[timed('2026-10-05','D')],NOW)
        self.assertEqual(r['windows']['90'],0)
    def test_future(self):
        r=depth([ref('2026-12-15')],[],[],NOW)
        self.assertEqual(r['invalid_count'],1); self.assertEqual(r['windows']['90'],0)
if __name__=='__main__': unittest.main()
