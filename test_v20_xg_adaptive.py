import unittest
from datetime import date
from v20_xg_adaptive import calibrate
D=date(2025,1,1); T=date(2025,2,1)
def row(i,d=D,y=0,league='a',line='2.5'): return dict(match_id=str(i),date=d,y=y,league=league,line=line,p=.85)
class TestAdaptive(unittest.TestCase):
 def test_sparse(self):
  self.assertEqual(calibrate([row(1,T)],T)['records'][0]['adjusted'],.85)
 def test_local(self):
  r=calibrate([row(i,y=i%2) for i in range(40)]+[row(50,T)],T)['records'][0]; self.assertLess(r['adjusted'],.85); self.assertEqual(r['mode'],'local_shrunk')
 def test_pool(self):
  r=calibrate([row(i,y=i%2,league='b') for i in range(40)]+[row(50,T)],T)['records'][0]; self.assertEqual(r['mode'],'pooled')
 def test_no_leak(self):
  self.assertEqual(calibrate([row(i,T,y=i%2) for i in range(40)],T)['records'][0]['mode'],'unchanged')
 def test_no_escape(self):
  with self.assertRaises(ValueError): calibrate([row(1,T,line='1.5')],T)
 def test_duplicate(self):
  with self.assertRaises(ValueError): calibrate([row(1),row(1)],T)
