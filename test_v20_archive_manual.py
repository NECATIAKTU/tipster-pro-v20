import unittest
from datetime import date
from test_v20_archive_mixed import A,B,J,T
from v20_archive_manual import run, load_mapping, exit_code
import io,zipfile
class Tests(unittest.TestCase):
 def execute(self,files,mapping):
  b=io.BytesIO()
  with zipfile.ZipFile(b,'w') as z:
   for p,r in files.items(): z.writestr(p,r)
  return run(b.getvalue(),mapping,date(2025,1,1),date(2025,12,31))
 def test_discovery_only(self):
  r=self.execute({A:J},{})
  self.assertEqual(r['status'],'no_records');self.assertEqual(len(r['discovery']),1)
 def test_mixed(self):
  r=self.execute({A:J,B:T},{'finland/a.json':{'league':'fin.1'},'finland/b.txt':{'league':'fin.1','season_years':[2025]}})
  self.assertEqual(r['status'],'research_ready');self.assertEqual(len(r['records']),1);self.assertFalse(r['production'])
 def test_conflict(self):
  r=self.execute({A:J,B:T.replace('2-1','3-1')},{'finland/a.json':{'league':'fin.1'},'finland/b.txt':{'league':'fin.1','season_years':[2025]}})
  self.assertEqual(r['status'],'blocked');self.assertEqual(r['records'],[])
 def test_missing_mapping(self):
  r=self.execute({A:J},{'finland/missing.json':{'league':'fin.1'}})
  self.assertEqual(r['unmatched_mapping'],['finland/missing.json'])

 def test_verified_mapping(self):
  m=load_mapping("verified")
  self.assertEqual(len(m),7)
  self.assertEqual(m["finland/2025_fi1.txt"]["league"],"fin.1")
  self.assertEqual(load_mapping("{}"),{})

 def test_exit_status(self):
  self.assertEqual(exit_code({"status":"no_records"},{"x":1}),3)
  self.assertEqual(exit_code({"status":"no_records"},{}),0)
  self.assertEqual(exit_code({"status":"blocked"},{}),2)
  self.assertEqual(exit_code({"status":"research_ready"},{"x":1}),0)
