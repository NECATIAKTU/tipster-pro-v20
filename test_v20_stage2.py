import unittest,json
from datetime import datetime,timezone,timedelta
from v20_kabul import lock,LINES
from v20_lists import performance
from v20_replay import report,OUT
class Stage2(unittest.TestCase):
 def test_no_score_goal_selection(self):
  now=datetime(2026,12,14,tzinfo=timezone.utc)
  self.assertEqual(lock({},'A','1',(now+timedelta(days=1)).isoformat(),dict(zip(LINES,[99,85,70,40,20,10])),now)['choice'],'3.5 UST')
 def test_score_input_not_mutable(self):
  now=datetime(2026,12,14,tzinfo=timezone.utc); score=[3,1]
  r=lock({},'A','1',(now+timedelta(days=1)).isoformat(),dict(zip(LINES,[99,85,70,40,20,10])),now,score); score[0]=0
  self.assertIsNone(r['score'])
 def test_future_day_not_in_performance(self):
  now=datetime(2026,12,14,tzinfo=timezone.utc)
  row=dict(engine='A',kickoff=(now+timedelta(days=1)).isoformat(),state='BEKLIYOR',score_state='BEKLIYOR')
  self.assertTrue(all(not v for v in performance([row],now).values()))
 def test_window_examples(self):
  rows=json.loads((OUT/'history.json').read_text()); r=report(rows,2)
  self.assertEqual(set(r['examples_by_window']),{'90','150','180'})
  self.assertTrue(all(len(v)==2 for v in r['examples_by_window'].values()))
  self.assertEqual(r['examples'],r['examples_by_window']['150'])
