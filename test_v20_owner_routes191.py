import unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from v20_owner_routes191 import REPRESENTATIVE,ADDITIONAL,validate_routes,review_leagues,daily_routes,fixture_routes
from v20_daily_ingest190 import update
from v20_owner_review187 import CANDIDATES
from v20_transfer189 import review_bank,OLD,RETAIN
from v20_kabul import utc
from motor_ulke_filtresi import DAGILIM,sahip
from v20_owner_audit191 import calculate_one
from v20_e2e186 import Provider,NOW
from v20_fixture_staging import ALLOWED_LEAGUES

class OwnerRoutes191Tests(unittest.TestCase):
    def test_scope_additive_and_complete(self):
        self.assertEqual(len(ALLOWED_LEAGUES),42)
        self.assertEqual(len(review_leagues()),47)
        self.assertEqual(len(daily_routes()),29)
        self.assertEqual(len(fixture_routes()),36)
        self.assertTrue(set(ALLOWED_LEAGUES)<=set(review_leagues()))
        self.assertTrue(set(CANDIDATES)<=set(daily_routes()))
        self.assertEqual(set(DAGILIM),{sahip(l) for l in daily_routes()})
        self.assertEqual(set(ADDITIONAL),set(review_leagues())-set(ALLOWED_LEAGUES))
    def test_real_math_leakage_and_wrong_owner(self):
        p=Provider(('eng.1',))
        ident,fixture=next(iter(p.fixtures.items()))
        f=dict(league='eng.1',event_id=ident,home=fixture['competitors'][0]['team']['displayName'],away=fixture['competitors'][1]['team']['displayName'],kickoff=fixture['date'])
        rows=p.records
        a=calculate_one(rows,f,NOW,{},'PUSULA X')
        self.assertEqual(a['status'],'OWNER_OUTPUT');self.assertEqual(a['main_outputs'],['PUSULA X'])
        future=dict(rows[0],tarih=fixture['date'],ev_gol=30,dep_gol=30)
        other=dict(rows[0],lig='esp.1')
        b=calculate_one(rows+[future,other],f,NOW,{},'PUSULA X')
        self.assertEqual(a,b)
        with self.assertRaises(ValueError):calculate_one(rows,f,NOW,{},'ATLAS X')
        with self.assertRaises(ValueError):calculate_one(rows,f,utc(f['kickoff']),{},'PUSULA X')
    def test_new_routes_start_from_own_archive(self):
        now=datetime(2026,12,17,tzinfo=timezone.utc);start=now-timedelta(hours=1)
        base=[OLD,RETAIN]+[dict(RETAIN,lig=l,tarih=(now-timedelta(days=3)).isoformat()) for l in daily_routes() if l not in CANDIDATES]
        old=review_bank([],start);hits=[]
        def entries(league,day,*_):hits.append((league,day.isoformat()));return [],0
        with patch('v20_daily_ingest190.make_view',return_value={}),patch('v20_daily_ingest190.effective_history',return_value=base),patch('v20_daily_ingest190.entries',side_effect=entries):
            result,report=update(old,old,base,{'gecmis':{},'fikstur':{},'karantina':{}},now,start,owner_feed191=True)
            self.assertEqual(result['records'],[])
            self.assertEqual(report['league_count'],29)
            self.assertEqual(report['day_queries'],len(hits))
            self.assertEqual(report['scope_version'],191)
            self.assertEqual(report['route_windows']['esp.1']['start'],(now-timedelta(days=3)).isoformat())
            self.assertEqual(report['route_windows']['ita.1']['start'],start.isoformat())
            result,report=update(old,old,base,{'gecmis':{},'fikstur':{},'karantina':{}},now,start,owner_feed191=True,previous_routes=daily_routes())
            self.assertEqual(report['route_windows']['esp.1']['start'],start.isoformat())
            with self.assertRaises(ValueError):update(old,old,base,{},now,start,previous_routes=daily_routes())
            with patch('v20_daily_ingest190.effective_history',return_value=[]):
                with self.assertRaises(ValueError):update(old,old,[],{'gecmis':{},'fikstur':{},'karantina':{}},now,start,owner_feed191=True)
    def test_previous_all_owner_mode_cannot_shrink(self):
        from v20_current_execution import check_continuity
        a={'output':{'as_of':'2026-12-16T00:00:00+00:00','current_input':{'daily_feed190':{'scope_version':191}}},'inputs':{'history.json':[OLD,RETAIN]}}
        b={'output':{'as_of':'2026-12-17T00:00:00+00:00','current_input':{'daily_feed190':{}}},'inputs':{'history.json':[OLD,RETAIN]}}
        with patch('v20_current_execution.validate_receipt'):
            with self.assertRaises(ValueError):check_continuity(a,b)
            b['output']['current_input']['daily_feed190']['scope_version']=191
            self.assertEqual(check_continuity(a,b),(2,0))
