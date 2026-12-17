import unittest
from v20_owner_review187 import GROUPS, OWNERS, CANDIDATES, review_scope
from v20_fixture_staging import ALLOWED_LEAGUES, LEAGUES
from v20_fixture_coverage import scope
from motor_ulke_filtresi import sahip, DAGILIM
from v20_e2e187 import transfer_rehearsal, package_audit

class OwnerReview187(unittest.TestCase):
    def test_target_routes_and_ownership(self):
        self.assertEqual(len(CANDIDATES),21)
        self.assertEqual(len(set(CANDIDATES)),21)
        self.assertEqual(len(LEAGUES),10)
        self.assertEqual(len(ALLOWED_LEAGUES),42)
        self.assertEqual(set(DAGILIM),{sahip(l) for l in ALLOWED_LEAGUES})
        for name,codes in GROUPS.items():
            self.assertEqual(review_scope(name),codes)
            for code in codes:
                self.assertEqual(review_scope(code),(code,))
                self.assertEqual(sahip(code),OWNERS[name])
                self.assertIn(code,scope(recovery=True))
    def test_persisted_evidence_and_unknown_route_rejection(self):
        a=package_audit()
        self.assertEqual(len(a['routes']),21)
        self.assertFalse(a['live_confirmed'])
        self.assertTrue(all(r['packaged_history_count']>0 or r['known_fixture_catalogue'] for r in a['routes']))
        for bad in ('eng.1','rus.1','unknown.1','ita.99','../../etc',''):
            with self.assertRaises(ValueError):review_scope(bad)
    def test_provider_staging_transfer_and_conflict(self):
        r=transfer_rehearsal()
        self.assertEqual(r['review_records'],42)
        self.assertEqual(r['independently_confirmed_history'],21)
        self.assertTrue(r['scope_mismatch_blocked'])
