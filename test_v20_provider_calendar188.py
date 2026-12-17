import json,unittest
from datetime import datetime,timedelta,date,timezone
from v20_provider_calendar188 import provider_day,provider_days
from v20_fixture_staging import stage_daily as fixtures
from v20_history_staging import stage_daily as history
from test_v20_daily_source188 import event,payload
from v20_daily_source188 import inspect_day,historical_detail

class ProviderCalendar188(unittest.TestCase):
    def test_observed_next_utc_day(self):
        self.assertEqual(provider_day('2026-12-20T02:00:00Z'),date(2026,12,19))
        self.assertEqual(provider_day('2026-12-20T05:00:00Z'),date(2026,12,20))
        self.assertEqual(provider_day('2026-07-20T03:30:00Z'),date(2026,7,19))
        self.assertEqual(provider_day('2026-07-20T04:00:00Z'),date(2026,7,20))
    def test_query_cover_utc_boundary(self):
        now=datetime(2026,12,20,2,tzinfo=timezone.utc)
        days=provider_days(now,now+timedelta(days=7))
        self.assertEqual((days[0],days[-1]),(date(2026,12,19),date(2026,12,26)))
        self.assertEqual(len(days),8)
    def test_fixture_daily_boundary_no_time_shift(self):
        now=datetime(2026,12,19,20,tzinfo=timezone.utc);stamp=datetime(2026,12,20,2,tzinfo=timezone.utc)
        def get(url):
            day=url.split('dates=')[1].split('&')[0]
            if '-' in day:raise OSError('range unavailable')
            return payload([event('1',stamp)] if day=='20261219' else [],'ita.1')
        r=fixtures('ita.1',now,get)
        self.assertEqual(r['status'],'REVIEW_REQUIRED')
        self.assertEqual(len(r['fixtures']),1)
        self.assertEqual(r['fixtures'][0]['kickoff'],stamp.isoformat())
    def test_past_score_next_utc_day(self):
        now=datetime(2026,12,20,14,tzinfo=timezone.utc);stamp=datetime(2026,12,20,2,tzinfo=timezone.utc)
        e=event('1',stamp,True,(3,2));e['competitions'][0]['status']['type']['name']='STATUS_FULL_TIME'
        def get(url):
            day=url.split('dates=')[1].split('&')[0]
            if '-' in day:raise OSError('range unavailable')
            return payload([e] if day=='20261219' else [],'ita.1')
        r=history('ita.1',now,1,get)
        self.assertEqual(r['status'],'REVIEW_REQUIRED')
        self.assertEqual(r['matches'][0]['tarih'],stamp.isoformat())
        raw=payload([e],'ita.1')
        header={'id':'1','league':{'slug':'ita.1'},'competitions':e['competitions']}
        self.assertTrue(historical_detail('ita.1',r['matches'][0],raw,lambda _:json.dumps({'header':header}).encode()))
        header['competitions'][0]['competitors'][1]['score']='4'
        with self.assertRaises(ValueError):historical_detail('ita.1',r['matches'][0],raw,lambda _:json.dumps({'header':header}).encode())
