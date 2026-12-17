import unittest
from v20_europe_source_scope import plan,collect
class TestScope(unittest.TestCase):
 def test_scope(self):
  r={'motors':{'ASLAN':[{'league':'pol.2','status':'missing'},{'league':'gre.1','status':'present'},{'league':'nor.2','status':'missing'},{'league':'pol.5','status':'missing'}]}}
  self.assertEqual([x['league'] for x in plan(r)],['pol.2'])
 def test_collect(self):
  r={'motors':{'ASLAN':[{'league':'pol.2','status':'missing'}]}}
  a=collect(r,'2026-12-14',lambda u:{'matches':[{'date':'2025-01-01','team1':'A','team2':'B','score':{'ft':[2,1]}}]})
  self.assertEqual(len(a['results'][0]['records']),1)
  self.assertFalse(a['production'])
 def test_failure(self):
  def fail(u): raise OSError('offline')
  r={'motors':{'ASLAN':[{'league':'pol.2','status':'missing'}]}}
  self.assertEqual(collect(r,'2026-12-14',fail)['results'][0]['status'],'failed')
