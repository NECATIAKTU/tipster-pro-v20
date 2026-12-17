import copy,json,unittest
from datetime import datetime,timedelta,timezone,date
from urllib.parse import urlparse,parse_qs
from v20_daily_source188 import day_response,inspect_day,audit_league,fixture_detail,audit

NOW=datetime(2026,12,16,12,tzinfo=timezone.utc)
LEAGUE='ita.1'
def event(event_id,stamp,completed=False,score=None):
    comp={'id':event_id,'date':stamp.isoformat(),'competitors':[
        {'homeAway':'home','team':{'id':'11','displayName':'Prova A'}},
        {'homeAway':'away','team':{'id':'12','displayName':'Prova B'}}],
        'status':{'type':{'name':'STATUS_FINAL' if completed else 'STATUS_SCHEDULED','completed':completed}}}
    if score is not None:
        for row,s in zip(comp['competitors'],score):row['score']=str(s)
    return {'id':event_id,'date':stamp.isoformat(),'competitions':[comp]}
def payload(events,league=LEAGUE):
    return json.dumps({'leagues':[{'slug':league}],'events':events}).encode()
class DailyAudit188(unittest.TestCase):
    def test_empty_not_failure(self):
        info,rows=inspect_day(LEAGUE,NOW.date(),NOW,lambda _:payload([]),[],'today')
        self.assertEqual((info['status'],info['event_count'],rows),('EMPTY',0,[]))
    def test_wrong_league_wrong_day_duplicate_rejected(self):
        ev=event('1',NOW+timedelta(hours=2))
        for raw in (payload([ev],'fra.1'),payload([ev,ev]),payload([event('2',NOW+timedelta(days=1))])):
            with self.subTest(raw=raw):
                info,rows=inspect_day(LEAGUE,NOW.date(),NOW,lambda _:raw,[],'today')
                self.assertEqual(info['status'],'FAILED');self.assertFalse(rows)
    def test_historical_scheduled_not_result(self):
        stamp=NOW-timedelta(days=3)
        ev=event('1',stamp)
        old=dict(lig=LEAGUE,ev='Prova A',dep='Prova B',tarih=stamp.isoformat(),ev_gol=2,dep_gol=1)
        info,rows=inspect_day(LEAGUE,stamp.date(),NOW,lambda _:payload([ev]),[old],'archive_sample')
        self.assertEqual(info['status'],'DATA');self.assertEqual(info['final'],0)
        self.assertEqual(info['archived_not_found'],1);self.assertEqual(info['status_counts'],{'STATUS_SCHEDULED':1})
        self.assertFalse(rows)
    def test_exact_and_score_time_conflict(self):
        stamp=NOW-timedelta(days=3)
        ev=event('1',stamp,True,(2,1))
        old=dict(lig=LEAGUE,ev='Prova A',dep='Prova B',tarih=stamp.isoformat(),ev_gol=2,dep_gol=1)
        for candidate,field in [(old,'archived_exact'),(dict(old,ev_gol=3),'archived_score_conflict'),(dict(old,tarih=(stamp+timedelta(minutes=1)).isoformat()),'archived_time_conflict'),(dict(old,ev='Prova A U21'),'archived_not_found')]:
            info,_=inspect_day(LEAGUE,stamp.date(),NOW,lambda _:payload([ev]),[candidate],'archive_sample')
            self.assertEqual(info['final'],1);self.assertEqual(info[field],1)
    def test_summary_exact_team_id_and_kickoff(self):
        stamp=NOW+timedelta(hours=2)
        ev=event('1',stamp)
        _,rs=inspect_day(LEAGUE,NOW.date(),NOW,lambda _:payload([ev]),[],'today')
        self.assertEqual(len(rs),1)
        header={'id':'1','leagues':[{'slug':LEAGUE}],'competitions':ev['competitions']}
        self.assertTrue(fixture_detail(rs[0],lambda _:json.dumps({'header':header}).encode(),lambda:NOW))
        for change in ('id','time','name'):
            bad=copy.deepcopy(header);c=bad['competitions'][0]
            if change=='id':c['competitors'][0]['team']['id']='999'
            elif change=='time':c['date']=(stamp+timedelta(minutes=1)).isoformat()
            else:c['competitors'][0]['team']['displayName']='Prova A U21'
            with self.assertRaises(ValueError):fixture_detail(rs[0],lambda _:json.dumps({'header':bad}).encode(),lambda:NOW)
        with self.assertRaises(ValueError):fixture_detail(rs[0],lambda _:b'',lambda:stamp)
    def test_partial_no_fake_success_and_unique_scope(self):
        def get(url):
            day=parse_qs(urlparse(url).query)['dates'][0]
            if day=='20261219':raise OSError('source unavailable')
            return payload([])
        r=audit_league(LEAGUE,NOW,[],get,lambda:NOW)
        self.assertEqual(r['status'],'PARTIAL_SAMPLE')
        self.assertEqual(r['successful_days'],2)
        self.assertEqual(r['scheduled_count'],0)
        self.assertEqual(r['identity_attempts'],0)
        with self.assertRaises(ValueError):audit([LEAGUE,LEAGUE],NOW,[],get)
    def test_scope_cannot_route_unknown_league(self):
        with self.assertRaises(ValueError):audit(['unknown.1'],NOW,[])
