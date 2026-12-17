import copy,json,unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from v20_hades_history192 import window_entries,verify_records,sample_depth,provider_scan
from v20_hades_routes192 import daily_routes192,fixture_routes192,validate_seed
from v20_owner_routes191 import daily_routes,fixture_routes
from v20_transfer189 import review_bank
from v20_provider_calendar188 import provider_day
from v20_kabul import utc
from test_v20_history_staging import final
from test_v20_fixture_staging import NOW

BANK={'gecmis':{},'fikstur':{},'karantina':{}}

class Hades192Tests(unittest.TestCase):
    def payload(self):
        d=final();d['leagues'][0]['slug']='slv.1'
        return d
    def test_range_results_exact_identity(self):
        d=self.payload(); day=provider_day(d['events'][0]['date'])
        r=window_entries(day,day,NOW,lambda _:json.dumps(d).encode())
        self.assertEqual(r['status'],'OK');self.assertEqual(len(r['rows']),1)
        self.assertEqual(r['rows'][0]['lig'],'slv.1')
        self.assertEqual(len(r['rows'][0]['scoreboard_sha256']),64)
    def test_wrong_date_or_incomplete_window_fail(self):
        d=self.payload();day=provider_day(d['events'][0]['date'])
        r=window_entries(day+timedelta(days=1),day+timedelta(days=1),NOW,lambda _:json.dumps(d).encode())
        self.assertEqual(r['status'],'FAILED')
        self.assertEqual(r['rows'],[])
    def test_fallback_complete(self):
        d=self.payload();day=provider_day(d['events'][0]['date'])
        def get(url):
            dates=url.split('dates=')[1].split('&')[0]
            if '-' in dates:raise OSError('range unavailable')
            x=copy.deepcopy(d)
            if dates!=day.strftime('%Y%m%d'):x['events']=[]
            return json.dumps(x).encode()
        r=window_entries(day-timedelta(days=1),day,NOW,get)
        self.assertEqual(r['status'],'OK');self.assertEqual(r['mode'],'daily_fallback');self.assertEqual(len(r['rows']),1)
    def test_verify_genuine_and_reject_changed(self):
        d=self.payload();day=provider_day(d['events'][0]['date'])
        rows=window_entries(day,day,NOW,lambda _:json.dumps(d).encode())['rows']
        ev=d['events'][0];summary={'header':{'id':ev['id'],'league':{'slug':'slv.1'},'competitions':ev['competitions']}}
        r,history,proof,held,known=verify_records(rows,[],BANK,NOW,lambda _:json.dumps(summary).encode())
        self.assertEqual(len(history),1);self.assertEqual(len(r['records']),1);self.assertFalse(held);self.assertEqual(len(proof),1)
        bad=copy.deepcopy(summary);bad['header']['competitions'][0]['competitors'][0]['score']='3'
        r,h,proof,held,known=verify_records(rows,[],BANK,NOW,lambda _:json.dumps(bad).encode())
        self.assertEqual(len(h),0);self.assertEqual(len(held),1)
        self.assertFalse(r['production'])
    def test_sufficient_seed_and_append_scope(self):
        now=datetime(2026,12,17,tzinfo=timezone.utc)
        rows=[dict(lig='slv.1',ev='CD FAS',dep='Internacional Santa Tecla',tarih=(now-timedelta(days=i+1)).isoformat(),ev_gol=1,dep_gol=1,event_id=str(100+i),home_team_id='7229',away_team_id='131295',kaynaklar=['ESPN'],publish=False,kind='matches') for i in range(30)]
        seed=review_bank(rows,now-timedelta(minutes=1))
        self.assertEqual(len(validate_seed(seed)),30)
        self.assertEqual(len(daily_routes192()),len(daily_routes())+1)
        self.assertEqual(len(fixture_routes192()),len(fixture_routes())+1)
        with self.assertRaises(ValueError):validate_seed(review_bank(rows[:29],now))
        prior=review_bank([],now-timedelta(hours=1))
        from v20_daily_ingest190 import update
        from v20_transfer189 import OLD,RETAIN
        base=[OLD,RETAIN]
        with patch('v20_daily_ingest190.make_view',return_value={}),patch('v20_daily_ingest190.effective_history',return_value=base),patch('v20_daily_ingest190.merge',return_value=seed),patch('v20_daily_ingest190.entries',return_value=([],0)):
            _,report=update(prior,seed,base,BANK,now,now-timedelta(hours=1),owner_feed191=True,hades_feed192=True,previous_routes=daily_routes())
            self.assertEqual(report['scope_version'],192)
            self.assertEqual(report['league_count'],30)
            self.assertEqual(report['route_windows']['slv.1']['start'],(now-timedelta(days=1)).isoformat())
            with self.assertRaises(ValueError):update(prior,seed,base,BANK,now,now-timedelta(hours=1),owner_feed191=True,previous_routes=daily_routes192())
    def test_no_downgrade_and_191_upgrade(self):
        from v20_current_execution import check_continuity
        a={'output':{'as_of':'2026-12-16T00:00:00+00:00','current_input':{'daily_feed190':{'scope_version':191}}},'inputs':{'history.json':[]}}
        b={'output':{'as_of':'2026-12-17T00:00:00+00:00','current_input':{'daily_feed190':{'scope_version':192}}},'inputs':{'history.json':[]}}
        with patch('v20_current_execution.validate_receipt'):
            self.assertEqual(check_continuity(a,b),(0,0))
            a['output']['current_input']['daily_feed190']['scope_version']=192
            b['output']['current_input']['daily_feed190']['scope_version']=191
            with self.assertRaises(ValueError):check_continuity(a,b)
