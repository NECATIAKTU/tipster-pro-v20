import unittest,json,copy
from datetime import datetime,timezone
from v20_fixture_staging import stage,report
NOW=datetime(2026,12,14,tzinfo=timezone.utc)
def payload():
    date='2026-12-15T20:00:00Z'
    return {'leagues':[{'slug':'eng.1'}],'events':[{'id':'123','date':date,'competitions':[{'id':'123','date':date,'status':{'type':{'completed':False,'name':'STATUS_SCHEDULED'}},'competitors':[{'homeAway':'home','team':{'id':'1','displayName':'Arsenal'}},{'homeAway':'away','team':{'id':'2','displayName':'Chelsea'}}]}]}]}
def get(obj): return lambda _:json.dumps(obj).encode()
class FixtureStagingTest(unittest.TestCase):
    def test_valid(self):
        r=stage('eng.1',NOW,get(payload())); self.assertEqual(len(r['fixtures']),1); self.assertFalse(r['fixtures'][0]['publish'])
    def test_wrong_league(self):
        with self.assertRaises(ValueError): stage('ger.1',NOW,get(payload()))
    def test_duplicate(self):
        d=payload();d['events'].append(copy.deepcopy(d['events'][0]));self.assertEqual(stage('eng.1',NOW,get(d))['fixtures'],[])
    def test_final(self):
        d=payload();d['events'][0]['competitions'][0]['status']['type']['completed']=True;self.assertEqual(stage('eng.1',NOW,get(d))['fixtures'],[])
    def test_date_conflict(self):
        d=payload();d['events'][0]['date']='2026-12-16T20:00:00Z';self.assertEqual(stage('eng.1',NOW,get(d))['fixtures'],[])
    def test_failure_blocked(self):
        r=report(['ger.1'],NOW,get(payload()));self.assertEqual(r['leagues'][0]['status'],'FAILED');self.assertTrue(r['publication_blocked']);self.assertFalse(r['live_verified'])

    def test_truncated_response_blocked(self):
        d=payload();d['events']*=500
        self.assertEqual(report(['eng.1'],NOW,get(d))['leagues'][0]['status'],'FAILED')
    def test_events_not_list(self):
        d=payload();d['events']={}
        with self.assertRaises(ValueError):stage('eng.1',NOW,get(d))
    def test_non_utc_reference(self):
        from datetime import timedelta
        with self.assertRaises(ValueError):stage('eng.1',NOW.astimezone(timezone(timedelta(hours=1))),get(payload()))
    def test_invalid_team_id(self):
        d=payload();d['events'][0]['competitions'][0]['competitors'][0]['team']['id']='unknown'
        r=stage('eng.1',NOW,get(d));self.assertEqual(r['fixtures'],[]);self.assertEqual(r['rejected'][0]['reason'],'Team identity')

    def test_daily_fallback(self):
        from v20_fixture_staging import stage_daily
        def fetch(url):
            date=url.split('dates=')[1].split('&')[0]
            if '-' in date: raise TimeoutError()
            d=payload()
            if date!='20261215': d['events']=[]
            return json.dumps(d).encode()
        r=stage_daily('eng.1',NOW,fetch)
        self.assertEqual(r['request_mode'],'daily_fallback')
        self.assertEqual(len(r['fixtures']),1)
        self.assertFalse(r['fixtures'][0]['publish'])

    def test_daily_partial_failure(self):
        def fetch(url):
            if '20261216' in url or '-' in url.split('dates=')[1].split('&')[0]: raise TimeoutError()
            d=payload(); d['events']=[]
            return json.dumps(d).encode()
        r=report(['eng.1'],NOW,fetch)['leagues'][0]
        self.assertEqual(r['status'],'FAILED')
        self.assertEqual(r['fixtures'],[])
