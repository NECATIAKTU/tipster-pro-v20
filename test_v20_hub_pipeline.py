import unittest
from v20_hub_pipeline import run
from v20_europe_source_scope import plan
from motor_ulke_filtresi import sahip
class PipelineTest(unittest.TestCase):
 def setUp(self):
  self.g={'motors':{sahip('nor.2'):[{'league':'nor.2','status':'missing'}]}}
  p=plan(self.g)[0]; self.a={(p['league'],p['url']):{'A':'a','B':'b'}}
  self.fetch=lambda url:{'matches':[{'date':'2025-12-01','team1':'A','team2':'B','score':{'ft':[2,1]}}]}
 def test_approved(self):
  r=run([],self.g,'2026-01-01',self.a,self.fetch); self.assertEqual(r['audit']['added'],1); self.assertFalse(r['production'])
 def test_unapproved(self):
  self.assertEqual(run([],self.g,'2026-01-01',{},self.fetch)['audit']['added'],0)
 def test_failure(self):
  def fail(url): raise OSError('offline')
  r=run([],self.g,'2026-01-01',self.a,fail); self.assertEqual(r['source_results'][0]['status'],'failed'); self.assertEqual(r['audit']['added'],0)
