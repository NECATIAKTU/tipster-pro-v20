import unittest
import json
import tempfile
from pathlib import Path
from datetime import date
from v20_open_europe_offline import load, history_before, research_pusula

class OfflineResearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.bank=load()
    def test_count(self):
        self.assertEqual(self.bank['count'],1012)
        self.assertEqual(self.bank['leagues'],{'fin.1':197,'rou.1':479,'rus.1':336})
        self.assertEqual(self.bank['half_time_count'],926)
    def test_research_only(self):
        self.assertTrue(all(not r['production'] and r['precision']=='date' and 'kickoff' not in r for r in self.bank['records']))
    def test_prior_margin(self):
        rows=history_before(self.bank,'fin.1',date(2025,4,7),1095)
        self.assertTrue(any(r['match_date']=='2025-04-05' for r in rows))
        self.assertTrue(all(r['match_date']<='2025-04-05' and r['lig']=='fin.1' for r in rows))
    def test_current_window(self):
        self.assertEqual(history_before(self.bank,'fin.1',date(2026,12,14),365),[])
        self.assertEqual(len(history_before(self.bank,'fin.1',date(2026,12,14),1095)),197)
    def test_tamper(self):
        x=json.loads(json.dumps(self.bank));x['records'][0]['home_goals']+=1
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.json';p.write_text(json.dumps(x),encoding='utf-8')
            with self.assertRaises(ValueError):load(p)
    def test_pusula_original(self):
        for league in ['fin.1','rou.1','rus.1']:
            result=research_pusula(self.bank,league,date(2026,12,14),1095)
            self.assertEqual(len(result['probabilities']),6)
            self.assertFalse(result['production'])
            self.assertFalse(result['locked'])
    def test_other_league(self):
        self.assertIsNone(research_pusula(self.bank,'eng.1',date(2026,12,14),1095)['probabilities'])
if __name__=='__main__':unittest.main()
