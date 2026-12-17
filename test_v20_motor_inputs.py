import unittest, copy
from v20_motor_inputs import MotorInputs
from v20_team_registry import team_id
class TestInputs(unittest.TestCase):
    def setUp(self):
        self.h=[dict(lig='L',ev='A',dep='B',tarih='2026-12-01T00:00:00+00:00',ev_gol=2,dep_gol=1)]
        self.t=dict(as_of='2026-12-14T00:00:00+00:00',rows=[dict(id='m',league='L',kickoff='2026-12-15T00:00:00+00:00',status='matched',match={'home':{'team':'A'},'away':{'team':'B'}},team_ids={'home':team_id('L','A'),'away':team_id('L','B')})]); self.d=dict(as_of=self.t['as_of'],eligible_fixture_ids=['m'])
    def gate(self): return MotorInputs(self.h,self.t,self.d,self.d)
    def test_contract(self):
        x=self.gate().get('m',90); self.assertFalse(x['production']); self.assertIsNone(x['olympus_fixture']['home_goals']); self.assertEqual(len(x['history']),1)
    def test_wrong_identity(self):
        self.t['rows'][0]['team_ids']['home']='bad'
        with self.assertRaises(ValueError): self.gate()
    def test_future(self):
        self.h[0]['tarih']='2026-12-14T00:00:00+00:00'
        with self.assertRaises(ValueError): self.gate()
    def test_unmatched(self):
        self.t['rows'][0]['status']='unresolved'
        with self.assertRaises(KeyError): self.gate().get('m',90)
    def test_cross_league(self):
        self.h[0]['lig']='other'
        with self.assertRaises(ValueError): self.gate()
    def test_snapshot(self):
        self.d['as_of']='other'
        with self.assertRaises(ValueError): self.gate()
    def test_index_matches_original_order_and_bounds(self):
        from datetime import timedelta
        from v20_kabul import utc
        self.h += [dict(self.h[0],tarih=t) for t in ('2026-09-16T00:00:00+00:00','2026-09-15T23:59:59+00:00','2026-11-01T00:00:00+00:00')]
        g=self.gate()
        for days in (90,150,180):
            start=utc(g.fixtures['m']['tarih'])-timedelta(days=days)
            expected=[r for r in self.h if start<=utc(r['tarih'])<g.now]
            self.assertEqual(g.get('m',days)['history'],expected)
    def test_index_copy_isolation(self):
        g=self.gate(); g.get('m',90)['history'][0]['ev']='changed'
        self.assertEqual(g.get('m',90)['history'][0]['ev'],'A')

    def test_cached_adapter_matches_uncached_and_isolated(self):
        from v20_replay import adapter
        g=self.gate()
        for days in (90,150,180):
            x=g.get('m',days)
            self.assertEqual(x['olympus_history'],[adapter(r) for r in x['history']])
            x['olympus_history'][0]['home']='changed'
            self.assertEqual(g.get('m',days)['olympus_history'][0]['home'],'A')
