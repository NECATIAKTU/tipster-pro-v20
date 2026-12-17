import unittest,json
from datetime import datetime,timezone,timedelta
from v20_verified_history import build
from v20_ingest_commit import payload_hash

class VerifiedHistoryTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.r=dict(lig='eng.1',event_id='123',ev='A',dep='B',tarih=(self.now-timedelta(days=1)).isoformat(),ev_gol=2,dep_gol=1,kind='matches',publish=False,kaynaklar=['ESPN'])
        self.bank=dict(gecmis={},fikstur={},karantina={})
    def review(self):
        rows=[self.r]; return dict(checked_at=self.now.isoformat(),production=False,publication_blocked=True,live_verified=False,promoted=0,records=rows,sha256=payload_hash(rows))
    def get(self,url):
        r=self.r
        return json.dumps({'header':{'id':'123','leagues':[{'slug':'eng.1'}],'competitions':[{'id':'123','date':r['tarih'],'status':{'type':{'completed':True,'name':'STATUS_FINAL'}},'competitors':[{'homeAway':'home','team':{'displayName':'A'},'score':'2'},{'homeAway':'away','team':{'displayName':'B'},'score':'1'}]}]}}).encode()
    def test_verified(self):
        h=[]; result=build(self.review(),h,self.bank,self.now,self.get); self.assertEqual(len(result['verified_additions']),1); self.assertEqual(h,[]); self.assertFalse(result['production']); self.assertTrue(result['publication_blocked'])
    def test_unavailable(self):
        def fail(url): raise OSError('DNS')
        result=build(self.review(),[],self.bank,self.now,fail); self.assertEqual(result['records'],[]); self.assertEqual(len(result['rejected']),1)
    def test_score_mismatch(self):
        self.r['ev_gol']=3; self.assertEqual(build(self.review(),[],self.bank,self.now,self.get)['records'],[])
    def test_quarantine(self):
        self.bank['karantina']={'123':{}}; self.assertEqual(build(self.review(),[],self.bank,self.now,self.get)['records'],[])
    def test_existing(self):
        from v20_kabul import normalize
        h=[normalize(self.r,'ESPN')]; result=build(self.review(),h,self.bank,self.now,self.get); self.assertEqual(result['records'],h); self.assertEqual(result['verified_additions'],[])
    def test_tampered(self):
        review=self.review(); review['sha256']='bad'
        with self.assertRaises(ValueError): build(review,[],self.bank,self.now,self.get)
if __name__=='__main__': unittest.main()
