import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from v20_pusula_data_recovery import sample_reason, audit_fixture
class RecoveryTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,1,tzinfo=timezone.utc)
        self.f=dict(lig='L',ev='A',dep='B',tarih=(self.now+timedelta(days=1)).isoformat())
    def rows(self, days=210):
        return [dict(lig='L',ev='A',dep='B',ev_gol=2,dep_gol=1,tarih=(self.now-timedelta(days=days+i)).isoformat()) for i in range(35)]
    def gate(self, rows):
        return SimpleNamespace(now=self.now,history={'L':rows},get=lambda *a:dict(fixture=self.f,history=[]))
    def test_short(self): self.assertEqual(sample_reason(self.f,[]),'league_sample_short')
    def test_recover(self):
        r=audit_fixture(self.gate(self.rows()),'x'); self.assertTrue(r['recovered']); self.assertEqual(r['window'],270); self.assertFalse(r['publish']); self.assertFalse(r['locked'])
    def test_future(self): self.assertFalse(audit_fixture(self.gate(self.rows(-80)),'x')['recovered'])
    def test_no_data(self): self.assertFalse(audit_fixture(self.gate([]),'x')['recovered'])
    def test_team_short(self): self.assertEqual(sample_reason(dict(ev='X',dep='B'),self.rows()),'team_sample_short')
if __name__=='__main__': unittest.main()
