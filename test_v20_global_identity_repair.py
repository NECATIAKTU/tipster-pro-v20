import unittest
from v20_global_identity_repair import reconcile
class TestRepair(unittest.TestCase):
 def setUp(self):
  self.h=[dict(lig='x',ev='A',dep='B',tarih='2025-01-01',ev_gol=2,dep_gol=1,kaynaklar=['s']),dict(lig='x',ev='AA',dep='B',tarih='2025-01-01',ev_gol=2,dep_gol=1,kaynaklar=['t'])]; self.c=dict(league='x',alternative='AA',existing='A',dates=['1','2'])
 def test_merge(self):
  rows,r=reconcile(self.h,[self.c]); self.assertEqual(len(rows),1); self.assertEqual(rows[0]['kaynaklar'],['s','t'])
 def test_single(self): self.assertEqual(reconcile(self.h,[dict(self.c,dates=['1'])])[1]['pending'],1)
 def test_conflict(self):
  self.h[1]['ev_gol']=3; rows,r=reconcile(self.h,[self.c]); self.assertEqual(rows,self.h); self.assertEqual(len(r['conflicts']),1)
 def test_scope(self): self.assertEqual(reconcile(self.h,[dict(self.c,league='y')])[1]['changed_rows'],0)
 def test_no_mutation(self): reconcile(self.h,[self.c]); self.assertEqual(self.h[1]['ev'],'AA')
