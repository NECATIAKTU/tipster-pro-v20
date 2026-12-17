import unittest
from datetime import timedelta
from test_v20_current_execution import CurrentExecutionTests
from v20_current_execution import make_receipt
from v20_lock_preview import preview
from v20_kabul import LINES, utc

class PreviewTests(unittest.TestCase):
    def receipt(self):
        f=CurrentExecutionTests(); f.setUp(); d,m,r=f.receipt_inputs()
        p=dict(probabilities=dict(zip(LINES,[90,80,70,40,20,10])),publish=False)
        r['rows'][0]['predictions']={'A':p,'B':dict(p,scope='league_only'),'C':dict(p,probabilities={})}
        return make_receipt(d,m,r)
    def test_preview(self):
        r=self.receipt(); result=preview(r,utc(r['output']['as_of']))
        self.assertEqual(result['counts'],{'A':1}); self.assertFalse(result['locked'])
        self.assertEqual(result['skipped'],{'insufficient_team_history':1,'invalid_prediction':1})
    def test_expired(self):
        r=self.receipt(); result=preview(r,utc(r['output']['rows'][0]['fixture']['tarih']))
        self.assertEqual(result['candidate_count'],0); self.assertEqual(result['skipped'],{'expired':3})
    def test_tampered(self):
        r=self.receipt(); r['output']['production']=True
        with self.assertRaises(ValueError): preview(r,utc(r['output']['as_of']))
    def test_early(self):
        r=self.receipt()
        with self.assertRaises(ValueError): preview(r,utc(r['output']['as_of'])-timedelta(seconds=1))
