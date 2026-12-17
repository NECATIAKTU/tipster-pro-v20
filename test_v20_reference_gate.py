import unittest
from v20_reference_gate import audit
from v20_kabul import utc
class ReferenceGateTests(unittest.TestCase):
    def setUp(self):
        self.now=utc('2026-12-14T12:00Z')
        self.r=dict(lig_kodu='eng.1',ev_sahibi='A',deplasman='B',tarih='2026-12-12',ev_gol=2,dep_gol=1,durum='FINISHED',kaynak='Football-Data')
        self.h=dict(lig='eng.1',ev='A',dep='B',tarih='2026-12-13T00:30Z',ev_gol=2,dep_gol=1)
    def test_adjacent(self):
        self.assertEqual(audit([self.r],[self.h],[],self.now)['outcomes'],{'NEAR_DATE_OVERLAP':1})
    def test_held(self):
        self.assertEqual(audit([self.r],[],[self.h],self.now)['outcomes'],{'HELD_OVERLAP':1})
    def test_league_scope(self):
        self.assertEqual(audit([self.r],[dict(self.h,lig='eng.2')],[],self.now)['outcomes'],{'REFERENCE_ONLY':1})
    def test_no_promotion(self):
        x=audit([self.r],[],[],self.now); self.assertEqual(x['sources'],{'Football-Data':1}); self.assertEqual(x['promoted'],0); self.assertFalse(x['football_data_enabled']); self.assertFalse(x['production'])
    def test_source_windows_no_double_count(self):
        r=dict(self.r,kaynak='OpenFootball')
        x=audit([self.r,r,r],[],[],self.now)
        self.assertEqual(x['reference_only_window_groups']['90'],1)
        self.assertEqual(x['source_reference_window_groups']['OpenFootball']['90'],1)
        self.assertEqual(x['source_reference_window_groups']['Football-Data']['90'],1)
        self.assertTrue(x['source_counts_are_nonadditive'])
    def test_cross_source_conflict_blocks_both(self):
        x=audit([self.r,dict(self.r,kaynak='OpenFootball',ev_gol=3)],[],[],self.now)
        self.assertEqual(x['source_outcome_groups']['OpenFootball'],{'REFERENCE_CONFLICT':1})
        self.assertEqual(x['source_reference_window_groups']['Football-Data']['180'],0)
    def test_invalid_row_not_attributed(self):
        x=audit([self.r,dict(self.r,kaynak='OpenFootball',ev_gol=-1)],[],[],self.now)
        self.assertEqual(x['source_reference_window_groups']['OpenFootball']['90'],0)
        self.assertEqual(x['invalid_count'],1)
