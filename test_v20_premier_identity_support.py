import unittest
from v20_premier_identity_support import reconcile
class TestIdentity(unittest.TestCase):
    def row(self,home='Arsenal',score=2,league='eng.1'):
        return dict(lig=league,ev=home,dep='Chelsea',tarih='2026-09-06T15:30:00+00:00',ev_gol=score,dep_gol=1,kaynaklar=['A'])
    def test_merge(self):
        a=self.row(); b=self.row('Arsenal FC'); b['kaynaklar']=['B']; rows,r=reconcile([a,b]); self.assertEqual(len(rows),1); self.assertEqual(rows[0]['kaynaklar'],['A','B']); self.assertEqual(r['merged'],1); self.assertEqual(a['ev'],'Arsenal')
    def test_conflict(self):
        rows,r=reconcile([self.row(),self.row('Arsenal FC',3)]); self.assertFalse(rows); self.assertEqual(len(r['conflicts']),1)
    def test_other_league(self):
        a=self.row(league='eng.2'); self.assertEqual(reconcile([a])[0],[a])
    def test_unknown(self):
        self.assertEqual(reconcile([self.row('Unknown')])[0][0]['ev'],'Unknown')
