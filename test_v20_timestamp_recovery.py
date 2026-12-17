import unittest
from datetime import date
from v20_timestamp_recovery import archive
from v20_gap_inventory import inventory
class TimestampRecoveryTests(unittest.TestCase):
    def test_sources_and_quarantine(self):
        r=dict(lig_kodu='eng.1',ev_sahibi='A',deplasman='B',tarih='2025-01-01T12:00:00+00:00',ev_gol=2,dep_gol=1,durum='FINISHED',kaynak='OpenFootball')
        b=dict(gecmis={'a':r,'b':dict(r,ev_sahibi='C',kaynak='Football-Data'),'c':dict(r,ev_sahibi='D'),'d':dict(r,ev_sahibi='E',tarih='2025-01-01')},fikstur={},karantina={'c':{}})
        a=archive(b); self.assertEqual(len(a['records']),1);self.assertEqual(a['records'][0]['match_date'],'2025-01-01')
    def test_window_inventory(self):
        h=('eng.1','a');a=('eng.1','b'); old=(date(2025,1,1),'eng.1',h,a,1,0);target=(date(2026,1,1),'eng.1',h,a,2,0)
        r=inventory([old,target],{target},730,365)['matches'][0];self.assertEqual(r['league_prior'],1);self.assertEqual(r['home_prior'],1)
        self.assertEqual(inventory([old,target],{target})['matches'][0]['league_prior'],0)
