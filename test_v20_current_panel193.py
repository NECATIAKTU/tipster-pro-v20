import copy,unittest
from unittest.mock import patch
from datetime import timedelta
from v20_e2e186 import Provider,NOW
from v20_transfer189 import OLD,RETAIN
from test_v20_daily_ingest190 import PROOF
from v20_current_execution import prepare,make_receipt
from v20_snapshot_execution import calculate_data
from v20_receipt_recompute import verify_calculation
from v20_current_panel193 import build_panel
from v20_ingest_commit import payload_hash
from v20_hades_routes192 import daily_routes192,fixture_routes192
from v20_daily_ingest190 import owner_audit
from motor_ulke_filtresi import DAGILIM

class Panel193Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Provider(('eng.1','slv.1'))
        review=p.review()
        now=NOW
        routes=daily_routes192()
        days=['2026-12-14']
        daily=dict(scope_version=192,production=False,publication_blocked=True,live_verified=False,checked_at=now.isoformat(),review_sha256=review['sha256'],owner_audit=owner_audit(routes),league_count=len(routes),route_windows={l:dict(days=days) for l in routes},day_queries=len(routes))
        def marker(h,*_):
            return dict(schema=1,production=False,publication_blocked=True,proof=PROOF,base_sha256=payload_hash(h),effective_sha256=payload_hash([r for r in h if r!=OLD]))
        from v20_fixture_staging import report
        from v20_fixture_scope193 import HELD,ERROR
        def simulated_report(leagues,now,get,**kw):
            actual=report(p.leagues,now,get)
            by={r['league']:r for r in actual['leagues']}
            for l in leagues:
                by.setdefault(l,dict(league=l,status='FAILED',error=ERROR,fixtures=[]) if l in HELD else dict(league=l,status='REVIEW_REQUIRED',fixtures=[]))
            return dict(actual,leagues=[by[l] for l in leagues])
        with patch('v20_history_view190.make_view',side_effect=marker),patch('v20_current_execution.report',side_effect=simulated_report):
            d,m=prepare([OLD,RETAIN],review,{'gecmis':{},'fikstur':{},'karantina':{}},{},now,p.get,fixture_routes192(),recheck_clock=lambda:now,daily_feed190=daily,coverage193=True)
        output=calculate_data({'run_id':'test193'},d,180)
        cls.receipt=make_receipt(d,m,output)
        cls.evidence=verify_calculation(cls.receipt)

    def test_projection_receipt_identical_counts_no_scores(self):
        out=build_panel(self.receipt,self.evidence)
        self.assertEqual(out['fixture_count'],2)
        self.assertEqual(out['counts'],self.receipt['output']['counts'])
        self.assertEqual(out['receipt_sha256'],self.receipt['sha256'])
        self.assertFalse(out['production']);self.assertTrue(out['publication_blocked'])
        self.assertFalse(out['live_verified'])
        self.assertEqual({r['owner'] for r in out['rows']},{'PUSULA X','HADES X'})
        for r in out['rows']:
            self.assertEqual(r['id'],r['source_identity']['event_id'])
            self.assertTrue(all(set(p)=={'probabilities','publish'} for p in r['predictions'].values()))
            self.assertTrue(all(m==r['owner'] or m not in DAGILIM for m in r['predictions']))
        self.assertNotIn('history.json',out)
        self.assertEqual(out['fixture_coverage']['held'],{'ger.3':'HTTP_400','pol.1':'HTTP_400'})
    def test_wrong_evidence_rejected(self):
        with self.assertRaises(ValueError):build_panel(self.receipt,dict(self.evidence,calculation_sha256='a'*64))
    def test_no_old_scope_even_rehashed(self):
        r=copy.deepcopy(self.receipt);r['output']['current_input']['daily_feed190']['scope_version']=191
        r['sha256']=payload_hash({k:v for k,v in r.items() if k!='sha256'})
        with self.assertRaises(ValueError):build_panel(r,self.evidence)
    def test_tampered_probability_rejected(self):
        r=copy.deepcopy(self.receipt)
        next(iter(r['output']['rows'][0]['predictions'].values()))['probabilities']['2.5']=101
        with self.assertRaises(ValueError):build_panel(r,self.evidence)
    def test_expiry_exactly_one_day(self):
        from v20_kabul import utc
        out=build_panel(self.receipt,self.evidence)
        self.assertEqual(utc(out['valid_until'])-utc(out['as_of']),timedelta(hours=24))

    def test_only_known_http_400_may_be_held(self):
        from v20_fixture_scope193 import partition,ERROR
        groups=[dict(league=l,status='REVIEW_REQUIRED',fixtures=[]) for l in fixture_routes192()]
        bad=copy.deepcopy(groups)
        bad[0].update(status='FAILED',error=ERROR)
        with self.assertRaises(ValueError):partition({'leagues':bad})
        bad=copy.deepcopy(groups)
        next(r for r in bad if r['league']=='ger.3').update(status='FAILED',error='DNS')
        with self.assertRaises(ValueError):partition({'leagues':bad})
        good,scope=partition({'leagues':groups})
        self.assertEqual(len(good['leagues']),37)
        self.assertFalse(scope['held'])
