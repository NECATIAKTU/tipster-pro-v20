import copy, unittest
from test_v20_fixture_staging import payload, get, NOW
from test_v20_history_staging import final
from v20_fixture_staging import report as fixtures
from v20_history_staging import report as history

class SourceIntegrityTests(unittest.TestCase):
    def test_partial_fixture_response_fails_closed(self):
        d=payload(); bad=copy.deepcopy(d['events'][0]); bad['id']='987'; bad['competitions'][0]['id']='987'; bad['competitions'][0]['competitors'][0]['team']['id']='bad'; d['events'].append(bad)
        r=fixtures(['eng.1'],NOW,get(d))['leagues'][0]
        self.assertEqual(r['status'],'FAILED'); self.assertEqual(r['fixtures'],[])
    def test_partial_history_response_fails_closed(self):
        d=final(); bad=copy.deepcopy(d['events'][0]); bad['id']='987'; bad['competitions'][0]['id']='987'; bad['competitions'][0]['competitors'][0]['score']='bad'; d['events'].append(bad)
        r=history(['eng.1'],NOW,[],get=get(d))['leagues'][0]
        self.assertEqual(r['status'],'FAILED'); self.assertEqual(r['matches'],[])
    def test_normal_non_target_status_is_not_failure(self):
        self.assertEqual(history(['eng.1'],NOW,[],get=get(payload()))['leagues'][0]['status'],'REVIEW_REQUIRED')
        self.assertEqual(fixtures(['eng.1'],NOW,get(final()))['leagues'][0]['status'],'REVIEW_REQUIRED')
    def test_duplicate_fails_entire_league(self):
        d=payload();d['events'].append(copy.deepcopy(d['events'][0]))
        self.assertEqual(fixtures(['eng.1'],NOW,get(d))['leagues'][0]['status'],'FAILED')
    def test_bad_status_fails(self):
        d=payload();d['events'][0]['competitions'][0]['status']['type']={}
        self.assertEqual(fixtures(['eng.1'],NOW,get(d))['leagues'][0]['status'],'FAILED')
