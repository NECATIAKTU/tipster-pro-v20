import unittest,copy
from v20_acceptance_runner import validate_league_chain
class LeagueChainTests(unittest.TestCase):
    def setUp(self):
        self.d={'as_of':'t','eligible_fixture_ids':['a']}
        self.l={'as_of':'t','eligible_fixture_ids':['a'],'summary':{'fixture_snapshot':1},'leagues':[{'kod':'eng.1','fikstur_anlik':1,'aktif':False,'tahmin_uygun':False}]}
        self.t={'as_of':'t','rows':[{'id':'a','league':'eng.1'}]}
    def check(self): validate_league_chain(self.d,self.l,self.t)
    def test_valid(self): self.check()
    def test_time(self):
        self.t['as_of']='other'
        with self.assertRaises(RuntimeError): self.check()
    def test_quarantine(self):
        self.d['eligible_fixture_ids']=[]
        with self.assertRaises(RuntimeError): self.check()
    def test_count(self):
        self.l['leagues'][0]['fikstur_anlik']=2
        with self.assertRaises(RuntimeError): self.check()
    def test_wrong_league(self):
        self.t['rows'][0]['league']='ger.1'
        with self.assertRaises(RuntimeError): self.check()
    def test_activation(self):
        self.l['leagues'][0]['aktif']=True
        with self.assertRaises(RuntimeError): self.check()
