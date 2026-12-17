import unittest
from v20_open_verified import enrich,MANIFEST
from v20_kabul import read
class Verified(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows=read('v20_data/date_only_reference.json')
    def test_matches(self):
        enriched, audit=enrich(self.rows)
        self.assertTrue(all(x['matched'] for x in audit.values()))
        self.assertEqual(sum(x['count'] for x in audit.values()),1085)
    def test_tampered(self):
        rows=[dict(r) for r in self.rows]
        r=next(r for r in rows if r.get('lig_kodu')=='eng.3' and r.get('kaynak')=='OpenFootball');r['ev_gol']+=1
        _,audit=enrich(rows);self.assertFalse(audit['eng.3']['matched'])
    def test_no_input_mutation(self):
        before=[dict(r) for r in self.rows];enrich(self.rows);self.assertEqual(before,self.rows)
    def test_report(self):
        r=read('v20_data/open_verified_stage7.json');self.assertFalse(r['production']);self.assertEqual(r['count'],1351);self.assertTrue(all(x['precision']=='date' for x in r['records']))
