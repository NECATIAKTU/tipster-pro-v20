import unittest
from datetime import datetime, timezone
from v20_league_registry import build
class LeagueRegistryTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.base={'eng.1':'Premier League'}
        self.cat={'adaylar':[{'kod':'eng.1','ad':'candidate'},{'kod':'xyz.1','ad':'Unknown'}]}
        self.map={'ligler':[], 'kaynak_eslestirmeleri':{'ger.3':[{'aktif':False}]},'pasif_arsiv_ligleri':['ger.3']}
        self.bank={'gecmis':{},'fikstur':{},'karantina':{},'ana_sistem_baglantisi':False,'guncelleme':'2026-12-01T00:00:00Z'}
    def report(self,history=()): return build(self.base,self.cat,self.map,history,self.bank,self.now)
    def test_union(self): self.assertEqual(self.report()['summary']['total'],3)
    def test_base_name(self): self.assertEqual(self.report()['leagues'][0]['lig'],'Premier League')
    def test_no_activation(self): self.assertTrue(all(not r['aktif'] and not r['tahmin_uygun'] for r in self.report()['leagues']))
    def test_stale(self): self.assertTrue(self.report()['snapshot_stale'])
    def test_passive(self): self.assertTrue(self.report()['leagues'][1]['pasif_arsiv'])
    def test_future_history(self): self.assertEqual(self.report([{'lig':'eng.1','tarih':'2027-01-01T00:00:00Z'}])['summary']['history'],0)
    def test_history_only_code(self): self.assertEqual(self.report([{'lig':'foo.1','tarih':'2026-12-01T00:00:00Z'}])['summary']['total'],4)
