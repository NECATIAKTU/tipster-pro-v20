import unittest
from v20_shared_identity_inputs import aliases, normalize_history, SharedIdentityInputs, audit
from v20_motor_inputs import MotorInputs
from v20_kabul import read
class SharedIdentityTest(unittest.TestCase):
 def row(self,**kw):
  return dict(dict(lig='eng.1',ev='Liverpool FC',dep='Everton FC',tarih='2026-08-01T12:00:00+00:00',ev_gol=2,dep_gol=1,kaynaklar=['DVM']),**kw)
 def test_scope(self):
  r=self.row(lig='eng.2'); self.assertEqual(normalize_history([r],aliases())[0][0]['ev'],'Liverpool FC')
 def test_duplicate(self):
  r=self.row(); rows,n,c=normalize_history([r,self.row(ev='Liverpool',dep='Everton',kaynaklar=['MERSIN'])],aliases()); self.assertEqual((len(rows),n,c),(1,1,[])); self.assertEqual(rows[0]['kaynaklar'],['DVM','MERSIN']); self.assertEqual(r['ev'],'Liverpool FC')
 def test_conflict(self):
  for r in (self.row(ev_gol=3),self.row(tarih='2026-08-01T13:00:00+00:00')):
   self.assertEqual(len(normalize_history([self.row(),r],aliases())[2]),1)
 def test_self(self): self.assertEqual(len(normalize_history([self.row(dep='Liverpool')],aliases())[2]),1)
 def test_snapshot(self):
  args=[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]; old=MotorInputs(*args); new=SharedIdentityInputs(*args); r=audit(old,new); self.assertEqual(set(old.fixtures),set(new.fixtures)); self.assertEqual(sum(r['windows'].values()),r['fixtures']); self.assertEqual(r['duplicates'],35); self.assertFalse(r['production']); self.assertEqual(len(r['conflicts']),0)
  for ident in new.fixtures:
   x=new.get(ident,270); self.assertFalse(x['production']); self.assertEqual(len(x['history']),len(x['olympus_history']))
 def test_window(self):
  args=[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]; g=SharedIdentityInputs(*args)
  with self.assertRaises(ValueError): g.get(next(iter(g.fixtures)),999)
