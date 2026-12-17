import unittest
from datetime import datetime, timezone
from v20_dvm_audit import inspect
class DvmAudit(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.r=dict(lig_kodu='eng.1',ev_sahibi='A',deplasman='B',tarih='2026-12-10T12:00:00Z',ev_gol=2,dep_gol=1,durum='FINISHED')
        self.b=dict(gecmis={'a':self.r},fikstur={},karantina={},ana_sistem_baglantisi=False,guncelleme='2026-12-01T00:00:00Z')
    def check(self): return inspect(self.b,self.now)
    def test_stale(self): self.assertTrue(self.check()['snapshot_stale']); self.assertFalse(self.check()['production_eligible'])
    def test_date_only(self): self.r['tarih']='2026-12-10'; self.assertEqual(self.check()['counts']['date_only_history'],1)
    def test_conflict(self): self.b['gecmis']['b']=dict(self.r,ev_gol=3); self.assertEqual(self.check()['counts']['exact_history_unique'],0)
    def test_quarantine(self): self.b['karantina']['a']=[]; self.assertEqual(self.check()['counts']['exact_history_unique'],0)
    def test_expired(self): self.b['fikstur']['x']=dict(self.r,durum='SCHEDULED',ev_gol=None,dep_gol=None); self.assertEqual(self.check()['counts']['expired_fixture'],1)
    def test_future_history(self): self.r['tarih']='2027-01-01T00:00:00Z'; self.assertEqual(self.check()['counts']['exact_history_unique'],0)
    def test_isolation(self): self.b['ana_sistem_baglantisi']=True; self.assertRaises(ValueError,self.check)
