import unittest
from v20_gap_catalogue_discovery import discover
class TestDiscovery(unittest.TestCase):
    def test_mapping(self):
        report={'motors':{'P':[{'league':'eng.6','status':'missing'},{'league':'eng.1','status':'present'}]}}
        def fetch(url):
            if 'api.github' in url: return [{'name':'en.6.json','type':'file'},{'name':'en.1.json','type':'file'}]
            return {'matches':[{'date':'2026-01-01','team1':'A','team2':'B','score':{'ft':[2,1]}}]}
        result=discover(report,'2026-12-14',fetch)
        self.assertEqual(len(result['results']),2)
        self.assertTrue(all(r['league']=='eng.6' for r in result['results']))
        self.assertFalse(result['production'])
    def test_failure(self):
        def fetch(url): raise OSError('offline')
        self.assertEqual(len(discover({'motors':{}},'2026-12-14',fetch)['errors']),2)
