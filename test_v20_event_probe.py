import unittest,json,copy
from v20_event_probe import verify,report

ROW={'league':'eng.1','event_id':'123','home':'A','away':'B','score':[2,1],'status':'PROVIDER_REVIEW_REQUIRED','evidence':[{'kickoff':'2020-01-01T12:00:00Z'}]}
DATA={'header':{'id':'123','leagues':[{'slug':'eng.1'}],'competitions':[{'id':'123','date':'2020-01-01T12:00:00Z','status':{'type':{'completed':True,'name':'STATUS_FINAL'}},'competitors':[{'homeAway':'home','team':{'displayName':'A'},'score':'2'},{'homeAway':'away','team':{'displayName':'B'},'score':'1'}]}]}}
def get(data): return lambda _:json.dumps(data).encode()
class EventProbeTests(unittest.TestCase):
    def test_confirm_only(self):
        r=report([ROW],get(DATA)); self.assertEqual(r['confirmed'],1); self.assertEqual(r['promoted'],0); self.assertFalse(r['production']); self.assertTrue(r['groups'][0]['matches_archived_time'])
    def test_wrong_league(self):
        d=copy.deepcopy(DATA); d['header']['leagues'][0]['slug']='eng.2'; self.assertEqual(verify(ROW,get(d))['status'],'FAILED')
    def test_wrong_score(self):
        d=copy.deepcopy(DATA); d['header']['competitions'][0]['competitors'][0]['score']='3'; self.assertEqual(verify(ROW,get(d))['status'],'FAILED')
    def test_wrong_team(self):
        d=copy.deepcopy(DATA); d['header']['competitions'][0]['competitors'][0]['team']['displayName']='C'; self.assertEqual(verify(ROW,get(d))['status'],'FAILED')
    def test_unfinished(self):
        d=copy.deepcopy(DATA); d['header']['competitions'][0]['status']['type']['completed']=False; self.assertEqual(verify(ROW,get(d))['status'],'FAILED')
    def test_invalid_id_no_fetch(self):
        r=dict(ROW,event_id='../../bad'); self.assertEqual(verify(r,lambda _:self.fail('network called'))['status'],'FAILED')
    def test_connection_failure(self):
        def fail(_): raise OSError('DNS')
        self.assertEqual(report([ROW],fail)['confirmed'],0)
