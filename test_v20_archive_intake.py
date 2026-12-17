import unittest,io,zipfile,json
from datetime import date
from v20_archive_intake import intake
A='root/finland/a.json'; B='root/finland/b.json'
def row(ft=[2,1]): return {'date':'2025-05-01','team1':'A','team2':'B','score':{'ft':ft}}
def run(files,mapping):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for p,r in files.items(): z.writestr(p,json.dumps({'matches':r}))
 return intake(b.getvalue(),mapping,date(2025,1,1),date(2025,12,31))
class Tests(unittest.TestCase):
 def test_mapped(self): self.assertEqual(len(run({A:[row()]},{A:'fin.1'})['records']),1)
 def test_unmapped(self): self.assertEqual(run({A:[row()]},{})['records'],[])
 def test_duplicate(self): self.assertEqual(len(run({A:[row()],B:[row()]},{A:'fin.1',B:'fin.1'})['records']),1)
 def test_cross_conflict(self): self.assertEqual(run({A:[row()],B:[row([3,1])]},{A:'fin.1',B:'fin.1'})['records'],[])
 def test_internal_conflict(self): self.assertEqual(run({A:[row(),row([3,1])]},{A:'fin.1'})['records'],[])
 def test_research(self): self.assertFalse(run({A:[row()]},{A:'fin.1'})['records'][0]['production'])
