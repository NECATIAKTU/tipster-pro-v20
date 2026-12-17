import unittest
from v20_source_audit import inventory
from v20_kabul import normalize,utc
class SourceAuditTests(unittest.TestCase):
    def setUp(self):
        self.now=utc('2026-12-14T12:00:00Z'); self.raw=dict(lig='eng.1',ev='A',dep='B',tarih='2026-12-12T12:00:00Z',ev_gol=2,dep_gol=1)
    def test_lineage(self):
        r=normalize(self.raw,'X'); report=inventory([('X',[self.raw],None)],[r],self.now,set()); self.assertEqual(report['history_count'],1); self.assertFalse(report['live_verified'])
    def test_fake_provenance(self):
        with self.assertRaises(RuntimeError): inventory([('X',[self.raw],None)],[normalize(self.raw,'Y')],self.now,set())
    def test_date_only(self):
        report=inventory([('X',[dict(self.raw,tarih='2026-12-12')],None)],[],self.now,set()); self.assertEqual(report['sources']['X']['counts']['date_only'],1)
    def test_stale(self):
        report=inventory([('X',[],'2026-12-01T00:00:00Z')],[],self.now,set()); self.assertEqual(report['sources']['X']['freshness'],'STALE')
    def test_variants(self):
        report=inventory([('X',[self.raw,dict(self.raw,tarih='2026-12-12T13:00:00Z')],None)],[],self.now,set()); self.assertEqual(report['same_day_variant_count'],1)
    def test_duplicate(self):
        r=normalize(self.raw,'X'); self.assertRaises(RuntimeError,inventory,[('X',[self.raw],None)],[r,r],self.now,set())
