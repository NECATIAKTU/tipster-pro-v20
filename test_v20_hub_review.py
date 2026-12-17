import unittest
from v20_hub_review import review
from motor_ulke_filtresi import sahip
class ReviewTest(unittest.TestCase):
 def test_no_auto_approval(self):
  g={'motors':{sahip('nor.2'):[{'league':'nor.2','status':'missing'}]}}
  r=review([],g,'2026-01-01',lambda u:{'matches':[{'date':'2025-12-01','team1':'A','team2':'B','score':{'ft':[2,1]}}]})
  self.assertEqual(r['sources'][0]['matches'],1); self.assertEqual(r['approval_template'][0]['aliases'],{}); self.assertEqual(r['audit']['added'],0); self.assertFalse(r['production'])
