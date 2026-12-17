import unittest
from v20_olympus_ownership_audit import audit
from olympus_lab.config import GOAL_LINES

def row(league='fra.1'):
    p={'probabilities': {str(k): .5 for k in GOAL_LINES}, 'locked_at':'2026-01-01T12:00:00+00:00','status':'BEKLIYOR'}
    return {'match_id':'a','league':league,'kickoff':'2026-01-02T12:00:00+00:00','engines':{'ZEUS X':dict(p),'ATHENA X':dict(p),'CHAOS X':dict(p)}}

class OwnershipTests(unittest.TestCase):
    def test_scope(self):
        e=audit([row()])['engines']; self.assertEqual(e['ZEUS X']['pre_match_vectors'],1); self.assertEqual(e['ATHENA X']['outside_publication_scope'],1); self.assertEqual(e['CHAOS X']['eligible_matches'],1)
    def test_duplicate(self):
        self.assertEqual(audit([row(),row()])['errors']['duplicate_row'],2)
    def test_missing(self):
        r=row(); del r['engines']['ZEUS X']; self.assertEqual(audit([r])['engines']['ZEUS X']['missing_or_invalid'],1)
    def test_late(self):
        r=row();r['engines']['ZEUS X']['locked_at']=r['kickoff'];self.assertEqual(audit([r])['engines']['ZEUS X']['invalid_lock'],1)
