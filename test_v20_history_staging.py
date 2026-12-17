import copy, unittest
from datetime import timedelta
from test_v20_fixture_staging import payload, get, NOW
from v20_history_staging import stage, report

def final():
    d=payload(); e=d['events'][0]; c=e['competitions'][0]
    e['date']=c['date']=(NOW-timedelta(days=1)).isoformat()
    c['status']['type']={'completed':True,'name':'STATUS_FINAL'}
    c['competitors'][0]['score']='2'; c['competitors'][1]['score']='1'
    return d

class HistoryStagingTest(unittest.TestCase):
    def test_valid(self):
        r=stage('eng.1',NOW,get=get(final()))['matches'][0]; self.assertEqual((r['ev_gol'],r['dep_gol']),(2,1)); self.assertFalse(r['publish'])
    def test_duplicate(self):
        d=final();d['events'].append(copy.deepcopy(d['events'][0]));self.assertEqual(stage('eng.1',NOW,get=get(d))['matches'],[])
    def test_scheduled(self): self.assertEqual(stage('eng.1',NOW,get=get(payload()))['matches'],[])
    def test_invalid_score(self):
        d=final();d['events'][0]['competitions'][0]['competitors'][0]['score']='-1';self.assertEqual(stage('eng.1',NOW,get=get(d))['matches'],[])
    def test_future_final(self):
        d=final();e=d['events'][0];e['date']=e['competitions'][0]['date']=(NOW+timedelta(days=1)).isoformat();self.assertEqual(stage('eng.1',NOW,get=get(d))['matches'],[])
    def test_conflicts(self):
        d=final();r=stage('eng.1',NOW,get=get(d))['matches'][0]
        for old,expected in [(r,'EXACT_EXISTING'),(dict(r,ev_gol=3),'SCORE_CONFLICT'),(dict(r,tarih=(NOW-timedelta(days=1)+timedelta(hours=1)).isoformat()),'TIME_REVIEW')]:
            out=report(['eng.1'],NOW,[old],get=get(d));self.assertEqual(out['leagues'][0]['matches'][0]['review_status'],expected);self.assertEqual(out['promoted'],0)
    def test_failure(self):
        r=report(['ger.1'],NOW,[],get=get(final()));self.assertEqual(r['leagues'][0]['status'],'FAILED');self.assertTrue(r['publication_blocked'])

class DailyHistoryFallbackTest(unittest.TestCase):
    def test_daily_complete(self):
        import json
        from v20_history_staging import stage_daily
        def fetch(url):
            day=url.split('dates=')[1].split('&')[0]
            if '-' in day: raise OSError('range rejected')
            d=final()
            if day!='20261212':d['events']=[]
            return json.dumps(d).encode()
        result=stage_daily('eng.1',NOW,get=fetch)
        self.assertEqual(result['request_mode'],'daily_fallback')
        self.assertEqual(len(result['matches']),1)
        self.assertEqual(result['status'],'REVIEW_REQUIRED')
    def test_missing_day_never_partial(self):
        import json
        def fetch(url):
            day=url.split('dates=')[1].split('&')[0]
            if '-' in day or day=='20261211':raise OSError('unavailable')
            d=final()
            if day!='20261212':d['events']=[]
            return json.dumps(d).encode()
        result=report(['eng.1'],NOW,[],get=fetch)['leagues'][0]
        self.assertEqual(result['status'],'FAILED')
        self.assertEqual(result['matches'],[])
    def test_wrong_day_rejected(self):
        import json
        def fetch(url):
            day=url.split('dates=')[1].split('&')[0]
            if '-' in day: raise OSError('range rejected')
            return json.dumps(final()).encode()
        result=report(['eng.1'],NOW,[],get=fetch)['leagues'][0]
        self.assertEqual(result['status'],'FAILED')
    def test_range_success_unchanged(self):
        result=report(['eng.1'],NOW,[],get=get(final()))['leagues'][0]
        self.assertEqual(result['request_mode'],'range')
        self.assertEqual(len(result['matches']),1)
