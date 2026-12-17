import unittest
from datetime import datetime,timezone
from v20_open_reference import bank,prior_records
NOW=datetime(2026,12,14,tzinfo=timezone.utc)
def row(**kw):
    return dict(dict(lig_kodu='esp.1',ev_sahibi='A',deplasman='B',tarih='2026-12-10',ev_gol=2,dep_gol=1,durum='FINISHED',kaynak='OpenFootball',kaynaklar=['OpenFootball']),**kw)
class TestOpen(unittest.TestCase):
    def test_valid(self):
        r=bank([row()],[],[],NOW); self.assertEqual(r['count'],1); self.assertFalse(r['production']); self.assertNotIn('kickoff',r['records'][0])
    def test_duplicate(self): self.assertEqual(bank([row(),row()],[],[],NOW)['count'],1)
    def test_conflict(self): self.assertEqual(bank([row(),row(ev_gol=3)],[],[],NOW)['count'],0)
    def test_no_provenance(self): self.assertEqual(bank([row(kaynaklar=None)],[],[],NOW)['count'],0)
    def test_other(self): self.assertEqual(bank([row(kaynak='Football-Data',kaynaklar=['Football-Data'])],[],[],NOW)['count'],0)
    def test_recent(self): self.assertEqual(bank([row(tarih='2026-12-13')],[],[],NOW)['count'],0)
    def test_cutoff(self):
        r=bank([row()],[],[],NOW); self.assertEqual(len(prior_records(r,'2026-12-11')),0); self.assertEqual(len(prior_records(r,'2026-12-12')),1)
    def test_overlap(self):
        h=dict(lig='esp.1',ev='A',dep='B',tarih='2026-12-10T12:00:00+00:00',ev_gol=2,dep_gol=1); self.assertEqual(bank([row()],[h],[],NOW)['count'],0)
if __name__=='__main__': unittest.main()
