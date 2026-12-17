import unittest
from v20_pusula_identity import clean, canonical_row
class Identity(unittest.TestCase):
 def row(self,**kw):
  return dict(dict(lig='eng.1',ev='Liverpool FC',dep='Everton FC',tarih='2026-08-01T12:00:00+00:00',ev_gol=2,dep_gol=1,kaynaklar=['DVM']),**kw)
 def test_alias(self): self.assertEqual(canonical_row(self.row())['ev'],'Liverpool')
 def test_scope(self): self.assertEqual(canonical_row(self.row(lig='eng.2'))['ev'],'Liverpool FC')
 def test_duplicate(self):
  a,b,c=clean([self.row(),self.row(ev='Liverpool',dep='Everton',kaynaklar=['MERSIN'])]); self.assertEqual((len(a),b,len(c)),(1,1,0)); self.assertEqual(a[0]['kaynaklar'],['DVM','MERSIN'])
 def test_score_conflict(self): self.assertEqual(len(clean([self.row(),self.row(ev_gol=3)])[2]),1)
 def test_time_conflict(self): self.assertEqual(len(clean([self.row(),self.row(tarih='2026-08-01T13:00:00+00:00')])[2]),1)
 def test_immutable(self):
  r=self.row(); clean([r]); self.assertEqual(r['ev'],'Liverpool FC')
 def test_self_match(self): self.assertEqual(len(clean([self.row(dep='Liverpool')])[2]),1)
if __name__=='__main__': unittest.main()
