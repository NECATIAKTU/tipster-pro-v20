import copy, unittest
from datetime import datetime, timezone
from unittest.mock import patch
from v20_transfer189 import OLD, RETAIN, reconcile, near, review_bank, review_row

NOW=datetime(2026,12,16,21,tzinfo=timezone.utc)
ROW=dict(RETAIN,event_id='401937487',home_team_id='17',away_team_id='5',publish=False,scoreboard_sha256='a'*64)
class Transfer189Test(unittest.TestCase):
    def test_exact_duplicate_removed_only_in_view(self):
        unrelated=dict(OLD,ev='Rosario Central II')
        original=[copy.deepcopy(OLD),copy.deepcopy(RETAIN),unrelated]
        before=copy.deepcopy(original)
        with patch('v20_transfer189.entries',return_value=([ROW],1)),patch('v20_transfer189.independent',return_value=b'summary'):
            effective,proof=reconcile(original,NOW)
            self.assertEqual(effective,[RETAIN,unrelated])
            self.assertEqual(original,before)
            self.assertTrue(proof['isolated_only'])
            with self.assertRaises(ValueError):reconcile([OLD],NOW)
            with self.assertRaises(ValueError):reconcile([OLD,OLD,RETAIN],NOW)
    def test_wrong_identity_denied(self):
        with patch('v20_transfer189.entries',return_value=([dict(ROW,home_team_id='999')],1)),patch('v20_transfer189.independent',return_value=b'summary'):
            with self.assertRaises(ValueError):reconcile([OLD,RETAIN],NOW)
    def test_provider_day_collision_and_different_team(self):
        self.assertTrue(near(OLD,RETAIN))
        self.assertTrue(near(OLD,dict(RETAIN,ev=RETAIN['dep'],dep=RETAIN['ev'])))
        self.assertFalse(near(OLD,dict(RETAIN,ev='Rosario Central II')))
    def test_review_is_nonproduction_and_unique(self):
        rr=review_row(ROW)
        self.assertTrue(review_bank([rr],NOW)['publication_blocked'])
        with self.assertRaises(ValueError):review_bank([rr,rr],NOW)
        with self.assertRaises(ValueError):review_bank([dict(rr,away_team_id='17')],NOW)

    def test_merge_preserves_old_and_replay(self):
        from v20_review_merge189 import merge
        from v20_ingest_commit import same_result
        r=review_row(ROW)
        existing=dict(r,event_id='999',ev='Other Home',dep='Other Away')
        prior=review_bank([existing],NOW)
        incoming=review_bank([r],NOW)
        with patch('v20_review_merge189.independent',return_value=b'summary'),patch('v20_review_merge189.build',return_value={'rejected':[]}):
            result=merge(prior,incoming,[],{},NOW)
            self.assertIn(existing,result['records'])
            self.assertIn(r,result['records'])
            self.assertEqual(merge(result,incoming,[],{},NOW),result)
            conflicting=review_bank([dict(r,ev_gol=3)],NOW)
            with self.assertRaises(ValueError):merge(result,conflicting,[],{},NOW)
        legacy={k:v for k,v in r.items() if k not in ('home_team_id','away_team_id')}
        self.assertTrue(same_result(r,legacy))
        self.assertFalse(same_result(r,dict(r,away_team_id='999')))
