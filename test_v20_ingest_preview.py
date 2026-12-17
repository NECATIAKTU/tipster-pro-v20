import unittest
from datetime import datetime, timezone, timedelta
from v20_ingest_preview import preview
class TransferTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.bank=dict(karantina={},gecmis={},fikstur={})
        self.f=dict(league='eng.1',event_id='1',home='A',away='B',kickoff=(self.now+timedelta(days=1)).isoformat(),publish=False)
        self.r=dict(lig='eng.1',event_id='2',ev='C',dep='D',tarih=(self.now-timedelta(days=1)).isoformat(),ev_gol=2,dep_gol=1,publish=False)
    def report(self,kind,rows): return dict(checked_at=self.now.isoformat(),production=False,publication_blocked=True,leagues=[dict(league='eng.1',status='REVIEW_REQUIRED',**{kind:rows})])
    def run_preview(self,fs=None,rs=None,history=None): return preview(self.report('fixtures',[self.f] if fs is None else fs),self.report('matches',[self.r] if rs is None else rs),history or [],self.bank,self.now)
    def test_valid(self):
        x=self.run_preview(); self.assertEqual(len(x['candidates']),2); self.assertEqual(x['promoted'],0); self.assertNotIn('ev_gol',x['candidates'][0])
    def test_duplicate(self): self.assertEqual(len(self.run_preview(fs=[self.f,self.f])['candidates']),1)
    def test_already_present(self): self.assertEqual(len(self.run_preview(history=[self.r])['candidates']),1)
    def test_invalid_score(self): self.assertEqual(len(self.run_preview(rs=[dict(self.r,ev_gol=-1)])['candidates']),1)
    def test_quarantine(self):
        self.bank['karantina']={'1':{}}; self.assertEqual(len(self.run_preview()['candidates']),1)
    def test_failed_source(self):
        f=self.report('fixtures',[]); f['leagues'][0]['status']='FAILED'
        with self.assertRaises(ValueError): preview(f,self.report('matches',[]),[],self.bank,self.now)
    def test_stale(self):
        f=self.report('fixtures',[]); f['checked_at']=(self.now-timedelta(hours=3)).isoformat()
        with self.assertRaises(ValueError): preview(f,self.report('matches',[]),[],self.bank,self.now)
    def test_same_match_different_id(self): self.assertEqual(len(self.run_preview(fs=[self.f,dict(self.f,event_id='3')])['candidates']),1)
