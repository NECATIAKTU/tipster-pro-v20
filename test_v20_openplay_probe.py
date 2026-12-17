import unittest,tempfile
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
from v20_openplay_probe import collect
class Test(unittest.TestCase):
 def run_case(self, matches, shots, error=None):
  with tempfile.TemporaryDirectory() as tmp:
   out=Path(tmp)/'result'; op=SimpleNamespace(matches=lambda *a:pd.DataFrame(matches),shots=lambda *a:pd.DataFrame(shots))
   if error:
    with self.assertRaises(error): collect(op,'2024/25',out)
    self.assertFalse(out.exists())
   else:
    r=collect(op,'2024/25',out);self.assertEqual(r['shots_with_xg'],1);self.assertTrue((out/'report.json').exists())
    with self.assertRaises(FileExistsError):collect(op,'2024/25',out)
 def test_valid(self):self.run_case({'match_id':[1]},{'match_id':[1,1],'xg':[.2,None]})
 def test_orphan(self):self.run_case({'match_id':[1]},{'match_id':[2],'xg':[.2]},ValueError)
 def test_invalid(self):self.run_case({'match_id':[1]},{'match_id':[1],'xg':[1.2]},ValueError)
 def test_duplicate(self):self.run_case({'match_id':[1,1]},{'match_id':[1],'xg':[.2]},ValueError)
 def test_missing(self):self.run_case({'match_id':[1]},{'match_id':[1],'xg':[None]},ValueError)

 def test_blank_id(self):self.run_case({'match_id':[' ']},{'match_id':[' '],'xg':[.2]},ValueError)
 def test_serialized_id_collision(self):self.run_case({'match_id':[1,'1']},{'match_id':[1],'xg':[.2]},ValueError)
