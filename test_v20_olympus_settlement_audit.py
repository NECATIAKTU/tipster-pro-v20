import unittest
from test_v20_olympus_locked_audit import rows
from v20_olympus_settlement_audit import audit_settlement

class SettlementAuditTest(unittest.TestCase):
    def sample(self):
        return [dict(r, settled_at='2026-01-01T13:00:00+00:00') for r in rows()]
    def test_valid(self):
        a = audit_settlement(self.sample())
        self.assertEqual(a['matched_audit']['common_matches'], 1)
        self.assertFalse(a['production_gate'])
    def test_early(self):
        r = self.sample(); r[0]['settled_at'] = r[0]['kickoff']
        a = audit_settlement(r)
        self.assertEqual(a['matched_audit']['common_matches'], 0)
        self.assertEqual(a['by_engine'][r[0]['engine']]['invalid_settlement_time'], 1)
    def test_missing(self):
        r = self.sample(); del r[0]['settled_at']
        self.assertEqual(audit_settlement(r)['matched_audit']['common_matches'], 0)
    def test_pending(self):
        r = self.sample(); r[0]['status'] = 'BEKLIYOR'
        self.assertEqual(audit_settlement(r)['by_engine'][r[0]['engine']]['not_completed'], 1)
    def test_invalid(self):
        self.assertEqual(audit_settlement([None, {}])['invalid_records'], 2)

    def test_duplicate_invalid_time(self):
        r = self.sample(); r.append(dict(r[0], settled_at=None))
        a = audit_settlement(r)
        self.assertEqual(a['duplicate_match_ids'], 1)
        self.assertEqual(a['matched_audit']['common_matches'], 0)
    def test_duplicate_pending(self):
        r = self.sample(); r.append(dict(r[0], status='BEKLIYOR'))
        self.assertEqual(audit_settlement(r)['matched_audit']['common_matches'], 0)
    def test_duplicate_does_not_block_other_match(self):
        r = self.sample(); other = [dict(x, match_id='other') for x in r]
        a = audit_settlement(r + other + [r[0]])
        self.assertEqual(a['matched_audit']['common_matches'], 1)
