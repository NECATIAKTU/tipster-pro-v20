import unittest
from datetime import date
from v20_premier_extended_research import audit,research_view,ROOT
from v20_open_europe_offline import load

class PremierResearchTests(unittest.TestCase):
    def test_bank(self):
        bank=load(ROOT/'open_premier_extended_stage7.json');self.assertEqual(bank['count'],733);self.assertEqual(sum(r['half_time'] is not None for r in bank['records']),717)
    def test_no_synthetic_time(self):
        bank=load(ROOT/'open_premier_extended_stage7.json');self.assertTrue(all(r['precision']=='date' and 'kickoff' not in r and not r['production'] for r in bank['records']))
    def test_asof(self):
        bank=load(ROOT/'open_premier_extended_stage7.json');old,extra=research_view([],bank,date(2025,8,4),date(2025,8,2),365);self.assertTrue(all(r['match_date']<='2025-07-31' for r in extra))
    def test_audit(self):
        report=audit();self.assertEqual(report['fixture_count'],162);self.assertTrue(all(sum(c.values())==162 for c in report['counts'].values()));self.assertTrue(all(not r['publish'] and not r['locked'] for r in report['rows']))
    def test_overlap(self):
        bank=load(ROOT/'open_premier_extended_stage7.json');r={'lig':'eng.1','tarih':'2025-05-25T12:00:00Z','ev_gol':0,'dep_gol':0}
        with self.assertRaises(ValueError):research_view([r],bank,date(2025,6,1),date(2025,6,1),365)
