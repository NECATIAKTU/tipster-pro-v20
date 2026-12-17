import sys, unittest, json
from pathlib import Path
from unittest.mock import patch
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent/'mersin_lab'))
from team_keys import team_key
import gecmis_veri as g
from v20_recovery_scope import RECOVERY_LEAGUES
import entegrasyon as e
class Recovery(unittest.TestCase):
 def test_scope(self):
  self.assertTrue(set(RECOVERY_LEAGUES)<=set(g.recovery_scope())); self.assertEqual(len(g.recovery_scope()),len(set(g.recovery_scope())))
 def test_alias(self):
  self.assertEqual(team_key('eng.1',' Manchester United '),team_key('eng.1','Man United'))
  self.assertNotEqual(team_key('eng.2','Manchester United'),team_key('eng.2','Man United'))
 def test_cycle(self):
  with patch('team_keys.aliases',return_value={'a':{'x':'y','y':'x'}}): self.assertEqual(team_key('a','X'),'x')
 def test_integration(self):
  row={'lig':'eng.1','id':'1','tarih':'2020-01-01T00:00:00Z','ev':'Manchester United','dep':'B','ev_gol':2,'dep_gol':1}
  with patch.object(e,'verileri_al',return_value={'gecmis':[row],'fikstur':[]}):
   self.assertEqual(e.hazirla()['takimlar'][('eng.1','h',team_key('eng.1','Man United'))],[row])
 def test_archive_collisions(self):
  rows=json.loads(Path('mersin_lab/mersin_kalici_arsiv.json').read_text())['maclar']; keys={}
  for r in rows:
   for k in ('ev','dep'):
    key=(r['lig'],team_key(r['lig'],r[k])); keys.setdefault(key,set()).add(r[k+'_id'])
  self.assertFalse([k for k,v in keys.items() if len(v)>1])
