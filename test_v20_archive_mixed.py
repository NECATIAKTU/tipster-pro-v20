import io,zipfile,json,unittest
from datetime import date
from v20_archive_mixed import intake_mixed
A='root/finland/a.json'; B='root/finland/b.txt'
J=json.dumps({'matches':[{'date':'2025-05-01','team1':'A','team2':'B','score':{'ft':[2,1]}}]})
T='Thu May 1 2025\nA v B 2-1 (1-0)'
M={A:{'league':'fin.1'},B:{'league':'fin.1','season_years':[2025]}}
def run(files,mapping=M,start=date(2025,1,1)):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for p,r in files.items():z.writestr(p,r)
 return intake_mixed(b.getvalue(),mapping,start,date(2025,12,31))
class Tests(unittest.TestCase):
 def test_txt(self): self.assertEqual(run({B:T})['records'][0]['second_half'],[1,1])
 def test_merge(self): self.assertEqual(len(run({A:J,B:T})['records']),1)
 def test_enrich(self): self.assertEqual(run({A:J,B:T})['records'][0]['half_time'],[1,0])
 def test_conflict(self): self.assertEqual(run({A:J,B:T.replace('2-1','3-1')})['cross_file_conflicts'],1)
 def test_no_season(self): self.assertEqual(run({B:T},{B:{'league':'fin.1'}})['records'],[])
 def test_range(self): self.assertEqual(run({B:T},start=date(2025,6,1))['records'],[])
 def test_unmapped(self): self.assertEqual(run({B:T},{})['records'],[])
 def test_research(self): self.assertFalse(run({B:T})['records'][0]['production'])
 def test_internal_conflict(self): self.assertTrue(run({B:T+'\nA v B 3-1'})['blocked'])
