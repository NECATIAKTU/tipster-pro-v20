import unittest
from v20_xg_features import team_history,features
class Test(unittest.TestCase):
 def setUp(self):
  self.m=[dict(match_id='m',date='2025-01-01',home_id='a',away_id='b',coverage_verified=True)]
  self.s=[dict(match_id='m',team_id='a',shot_id='1',xg=.8),dict(match_id='m',team_id='b',shot_id='2',xg=.2)]
 def test_split(self):
  r=team_history(self.m,self.s);self.assertEqual(features(r,'a','2025-01-02',minimum=1)['xga'],.2)
 def test_same_day(self):self.assertIsNone(features(team_history(self.m,self.s),'a','2025-01-01',minimum=1)['xg'])
 def test_missing(self):
  self.s[0]['xg']=None;self.assertEqual(team_history(self.m,self.s),[])
 def test_unverified(self):
  self.m[0]['coverage_verified']=False;self.assertEqual(team_history(self.m,self.s),[])
 def test_duplicate(self):self.assertRaises(ValueError,team_history,self.m,self.s+self.s)
 def test_wrong_team(self):
  self.s[0]['team_id']='c';self.assertRaises(ValueError,team_history,self.m,self.s)
 def test_minimum(self):self.assertIsNone(features(team_history(self.m,self.s),'a','2025-01-02')['xg'])
 def test_venue(self):self.assertEqual(features(team_history(self.m,self.s),'a','2025-01-02',minimum=1,venue='away')['matches'],0)
 def test_zero(self):
  self.s[0]['xg']=0;self.assertEqual(features(team_history(self.m,self.s),'a','2025-01-02',minimum=1)['xg'],0)

 def test_duplicate_history(self):
  r=team_history(self.m,self.s);self.assertRaises(ValueError,features,r+r,'a','2025-01-02',minimum=1)
 def test_invalid_history_xg(self):
  r=team_history(self.m,self.s)
  for v in (float('nan'),float('inf'),-1,True):
   r[0]['xg']=v;self.assertRaises(ValueError,features,r,'a','2025-01-02',minimum=1)
 def test_window_type(self):
  self.assertRaises(ValueError,features,[],'a','2025-01-02',minimum=True)
 def test_iterator(self):
  r=team_history(self.m,self.s);self.assertEqual(features(iter(r),'a','2025-01-02',minimum=1)['matches'],1)

 def test_reciprocal_conflict(self):
  r=team_history(self.m,self.s)
  for key,value in [('xg',.99),('xga',.99),('venue',r[0]['venue']),('date',r[0]['date'].replace(day=2))]:
   bad=[r[0],dict(r[1],**{key:value})]
   with self.assertRaises(ValueError): features(bad,'a','2025-01-03',minimum=1)
 def test_third_team(self):
  r=team_history(self.m,self.s)
  with self.assertRaises(ValueError): features(r+[dict(r[0],team_id='c')],'a','2025-01-02',minimum=1)
 def test_single_team_history(self):
  r=team_history(self.m,self.s)
  self.assertEqual(features(r[:1],r[0]['team_id'],'2025-01-02',minimum=1)['xg'],r[0]['xg'])

class IndexedHistoryTest(unittest.TestCase):
 def test_index_reference_equivalence(self):
  from v20_xg_features import HistoryIndex
  from datetime import date, timedelta
  from math import fsum
  rows=[dict(match_id=str(i),date=date(2025,1,1)+timedelta(days=i),team_id='a',venue='home' if i%2 else 'away',xg=i/10,xga=i/20) for i in range(40)]
  index=HistoryIndex(reversed(rows))
  for cutoff in (date(2025,1,1),date(2025,1,20),date(2025,3,1)):
   for venue in (None,'home','away'):
    for age in (None,7,30):
     selected=[r for r in rows if r['date']<cutoff and (venue is None or r['venue']==venue) and (age is None or (cutoff-r['date']).days<=age)][-5:]
     actual=index.features('a',cutoff,5,2,venue,age)
     self.assertEqual(actual['matches'],len(selected))
     self.assertEqual(actual['xg'],fsum(r['xg'] for r in selected)/len(selected) if len(selected)>=2 else None)
     self.assertEqual(actual['xga'],fsum(r['xga'] for r in selected)/len(selected) if len(selected)>=2 else None)
 def test_index_snapshot(self):
  from v20_xg_features import HistoryIndex
  from datetime import date
  row=dict(match_id='m',date=date(2025,1,1),team_id='a',venue='home',xg=1.,xga=2.)
  index=HistoryIndex([row]);row['xg']=99
  self.assertEqual(index.features('a',date(2025,1,2),1,1,'home',None)['xg'],1.)

 def test_index_same_date_tiebreak(self):
  from v20_xg_features import HistoryIndex
  from datetime import date
  rows=[dict(match_id=str(i),date=date(2025,1,1),team_id='a',venue='home',xg=float(i),xga=0.) for i in range(5)]
  index=HistoryIndex(reversed(rows))
  self.assertEqual(index.features('a',date(2025,1,1),2,1,'home',None)['matches'],0)
  self.assertEqual(index.features('a',date(2025,1,2),2,1,'home',1)['xg'],3.5)
 def test_index_invalid_query(self):
  from v20_xg_features import HistoryIndex
  from datetime import date
  index=HistoryIndex([])
  for args in [(date.today(),0,1,None,None),(date.today(),2,1,'bad',None),(date.today(),2,1,None,True),('2025-01-01',2,1,None,None)]:
   with self.assertRaises(ValueError): index.features('a',*args)
class CanonicalIdentityTest(unittest.TestCase):
 setUp = Test.setUp
 def test_canonical_match_shot_ids(self):
  for invalid in (True, 1, [], ' ', 'm ', 'm\u200b', 'm\x00'):
   for field in ('match_id','home_id','away_id'):
    with self.subTest(field=field,invalid=invalid):
     with self.assertRaises(ValueError): team_history([dict(self.m[0], **{field:invalid})],self.s)
   for field in ('match_id','team_id','shot_id'):
    with self.subTest(field=field,invalid=invalid):
     with self.assertRaises(ValueError): team_history(self.m,[dict(self.s[0], **{field:invalid}),self.s[1]])
 def test_canonical_history_and_query_ids(self):
  from v20_xg_features import HistoryIndex
  from datetime import date
  rows=team_history(self.m,self.s)
  for invalid in (True, 1, [], ' ', 'a ', 'a\u200b'):
   for field in ('match_id','team_id'):
    with self.assertRaises(ValueError): HistoryIndex([dict(rows[0], **{field:invalid})])
   with self.assertRaises(ValueError): HistoryIndex(rows).features(invalid,date(2025,1,2),2,1,None,None)
