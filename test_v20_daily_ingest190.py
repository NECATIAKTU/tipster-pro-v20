import copy, unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from v20_daily_ingest190 import update,owner_audit
from v20_transfer189 import OLD,RETAIN,review_bank
from v20_history_view190 import make_view,effective_history
from v20_ingest_commit import payload_hash
from v20_motor_inputs import MotorInputs
from v20_kabul import key
NOW=datetime(2026,12,17,tzinfo=timezone.utc)
BANK={'gecmis':{},'fikstur':{},'karantina':{}}
PROOF=dict(event_id='401937487',league='arg.1',isolated_only=True,excluded=OLD,retained=RETAIN,excluded_sha256=payload_hash(OLD),retained_sha256=payload_hash(RETAIN),scoreboard_sha256='a'*64,summary_sha256='b'*64)

class Daily190Tests(unittest.TestCase):
    def setUp(self):
        self.history=[copy.deepcopy(OLD),copy.deepcopy(RETAIN)]
        self.prior=review_bank([],NOW-timedelta(hours=1))
        self.marker=dict(schema=1,production=False,publication_blocked=True,proof=PROOF,base_sha256=payload_hash(self.history),effective_sha256=payload_hash([RETAIN]))
    def test_view_preserves_original_and_rejects_tampering(self):
        original=copy.deepcopy(self.history)
        self.assertEqual(effective_history(self.history,self.marker),[RETAIN])
        self.assertEqual(self.history,original)
        for field,value in [('excluded',RETAIN),('event_id','7'),('summary_sha256','')]:
            bad=copy.deepcopy(self.marker);bad['proof'][field]=value
            with self.assertRaises(ValueError):effective_history(self.history,bad)
        with self.assertRaises(ValueError):effective_history([OLD],self.marker)
    def test_motor_input_raw_vs_effective(self):
        scope=dict(as_of=NOW.isoformat(),eligible_fixture_ids=[],live_verified=False)
        teams=dict(as_of=NOW.isoformat(),rows=[],history_view190=self.marker,owner_scope190=True)
        g=MotorInputs(self.history,teams,scope,scope)
        self.assertEqual(g.history['arg.1'],[RETAIN]);self.assertEqual(len(self.history),2)
    def test_all_country_routes(self):
        a=owner_audit()
        self.assertEqual(a['motors'],10);self.assertEqual(len(a['routes']),21)
        self.assertEqual(a['routes']['arg.1'],'ATHENA X')
        self.assertEqual(a['routes']['ita.1'],'MATRIX X')
    def test_empty_days_are_not_failed(self):
        with patch('v20_daily_ingest190.make_view',return_value=self.marker),patch('v20_daily_ingest190.entries',return_value=([],0)):
            result,report=update(self.prior,self.prior,self.history,BANK,NOW,NOW-timedelta(hours=1))
            self.assertEqual(result['records'],[])
            self.assertEqual(report['day_queries'],42)
            self.assertTrue(report['publication_blocked'])
    def test_failure_leaves_previous_untouched(self):
        before=copy.deepcopy(self.prior)
        with patch('v20_daily_ingest190.make_view',return_value=self.marker),patch('v20_daily_ingest190.entries',side_effect=OSError('DNS')):
            with self.assertRaises(OSError):update(self.prior,self.prior,self.history,BANK,NOW,NOW-timedelta(hours=1))
        self.assertEqual(self.prior,before)
        with self.assertRaises(ValueError):update(self.prior,self.prior,self.history,BANK,NOW,NOW-timedelta(days=8))
    def test_duplicate_source_not_accepted(self):
        row=dict(lig='ita.1',ev='A',dep='B',tarih=(NOW-timedelta(hours=2)).isoformat(),ev_gol=1,dep_gol=1,event_id='111',kaynaklar=['ESPN'],publish=False,home_team_id='1',away_team_id='2')
        with patch('v20_daily_ingest190.make_view',return_value=self.marker),patch('v20_daily_ingest190.entries',return_value=([row],1)):
            with self.assertRaises(ValueError):update(self.prior,self.prior,self.history,BANK,NOW,NOW-timedelta(hours=1))
    def test_new_final_is_appended_and_replay_is_idempotent(self):
        row=dict(lig='ita.1',ev='A',dep='B',tarih='2026-12-16T22:00:00+00:00',ev_gol=1,dep_gol=1,event_id='111',kaynaklar=['ESPN'],publish=False,home_team_id='1',away_team_id='2')
        def entries(l,d,*_):
            return ([row],1) if l=='ita.1' and d.isoformat()=='2026-12-16' else ([],0)
        with patch('v20_daily_ingest190.make_view',return_value=self.marker),patch('v20_daily_ingest190.entries',side_effect=entries),patch('v20_review_merge189.independent',return_value=b'summary'),patch('v20_review_merge189.build',return_value={'rejected':[]}):
            new,report=update(self.prior,self.prior,self.history,BANK,NOW,NOW-timedelta(hours=1))
            self.assertEqual(len(new['records']),1)
            self.assertEqual(report['new_daily_results'],1)
            again,report=update(new,self.prior,self.history,BANK,NOW,NOW-timedelta(hours=1))
            self.assertEqual(again,new)
            self.assertEqual(report['new_daily_results'],0)
    def test_durable_mode_cannot_be_silently_dropped(self):
        from v20_current_execution import check_continuity
        a={'output':{'as_of':'2026-12-16T00:00:00+00:00','current_input':{'daily_feed190':{}}},'inputs':{'history.json':self.history}}
        b={'output':{'as_of':NOW.isoformat(),'current_input':{}},'inputs':{'history.json':self.history}}
        with patch('v20_current_execution.validate_receipt'):
            with self.assertRaises(ValueError):check_continuity(a,b)
            b['output']['current_input']['daily_feed190']={}
            self.assertEqual(check_continuity(a,b),(2,0))
            b['inputs']['history.json']=[RETAIN]
            with self.assertRaises(ValueError):check_continuity(a,b)
