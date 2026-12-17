import copy,json,unittest
from datetime import datetime,timezone,timedelta
from v20_regulation_status188 import regulation_final
from v20_history_staging import stage
from v20_event_probe import verify
from v20_results184 import verify_final
from test_v20_history_staging import final,NOW,get
from test_v20_event_probe import DATA,ROW

FULL={'name':'STATUS_FULL_TIME','completed':True,'state':'post','description':'Full Time','detail':'FT','shortDetail':'FT'}
class RegulationStatus188(unittest.TestCase):
    def test_observed_full_time_and_legacy_final(self):
        self.assertTrue(regulation_final({'period':2,'type':FULL}))
        self.assertTrue(regulation_final({'type':FULL}))
        self.assertTrue(regulation_final({'type':{'name':'STATUS_FINAL','completed':True}}))
    def test_irregular_statuses_blocked(self):
        for bad in [
            {'period':3,'type':FULL},{'period':0,'type':FULL},
            {'type':dict(FULL,completed=False)},{'type':dict(FULL,state='in')},
            {'type':dict(FULL,name='STATUS_FINAL_AET')},{'type':dict(FULL,name='STATUS_FINAL_PEN')},
            {'type':dict(FULL,detail='FT AET')},{'type':dict(FULL,description='After penalties')},
            {'type':dict(FULL,description='Match abandoned')},{'type':dict(FULL,completed='true')}]:
            self.assertFalse(regulation_final(bad),bad)
    def test_history_scoreboard_and_summary(self):
        d=final();d['events'][0]['competitions'][0]['status']={'period':2,'type':FULL}
        self.assertEqual(len(stage('eng.1',NOW,get=get(d))['matches']),1)
        d['events'][0]['competitions'][0]['status']['period']=3
        self.assertEqual(stage('eng.1',NOW,get=get(d))['matches'],[])
        x=copy.deepcopy(DATA);x['header']['league']=x['header'].pop('leagues')[0];x['header']['competitions'][0]['status']={'type':FULL}
        self.assertEqual(verify(ROW,get(x))['status'],'MATCH_CONFIRMED_REVIEW_ONLY')
        x['header']['competitions'][0]['status']['type']=dict(FULL,detail='AET')
        self.assertEqual(verify(ROW,get(x))['status'],'FAILED')
