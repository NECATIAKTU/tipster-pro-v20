import unittest, copy
from datetime import datetime, timezone, timedelta
from v20_fixture_recheck import compare
NOW=datetime(2026,12,15,tzinfo=timezone.utc)
def sample():
    return dict(checked_at=NOW.isoformat(),leagues=[dict(league='eng.1',status='REVIEW_REQUIRED',fixtures=[dict(league='eng.1',event_id='1',home='A',away='B',kickoff=(NOW+timedelta(days=1)).isoformat(),publish=False)])])
class Recheck(unittest.TestCase):
    def test_same(self):
        r=compare(sample(),sample(),NOW); self.assertEqual(r['counts']['unchanged'],1); self.assertTrue(r['publication_blocked'])
    def test_changed(self):
        a=sample(); a['leagues'][0]['fixtures'][0]['home']='C'; self.assertEqual(compare(sample(),a,NOW)['counts']['changed'],1)
    def test_missing(self):
        a=sample(); a['leagues'][0]['fixtures']=[]; self.assertEqual(compare(sample(),a,NOW)['counts']['missing'],1)
    def test_stale(self):
        with self.assertRaises(ValueError): compare(sample(),sample(),NOW+timedelta(minutes=16))
    def test_failed(self):
        a=sample(); a['leagues'][0]['status']='FAILED'
        with self.assertRaises(ValueError): compare(sample(),a,NOW)
    def test_duplicate(self):
        a=sample(); a['leagues'][0]['fixtures']*=2
        with self.assertRaises(ValueError): compare(sample(),a,NOW)
