import unittest, json
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import timedelta
from v20_ingest_commit import commit, NAME, payload_hash
from v20_ingest_restore import restore
from test_v20_ingest_preview import TransferTests

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.out=Path(self.tmp.name); self.t=TransferTests(); self.t.setUp()
        self.first=self.save([self.t.f],[]); self.old=self.first['records'][0]
        self.t.now+=timedelta(days=2)
        self.final=dict(lig='eng.1',event_id='1',ev='A',dep='B',tarih=self.t.f['kickoff'],ev_gol=2,dep_gol=1,publish=False)
    def save(self,fs,rs):
        t=self.t
        return commit(self.out,t.report('fixtures',fs),t.report('matches',rs),[],t.bank,t.now)
    def test_complete(self):
        r=self.save([],[self.final]); self.assertEqual((r['completed'],len(r['records']),r['promoted']),(1,1,0)); self.assertEqual(r['records'][0]['previous_fixture'],self.old)
    def test_repeat(self):
        self.save([],[self.final]); r=self.save([],[self.final]); self.assertEqual((r['completed'],r['unchanged']),(0,1))
    def test_changed_kickoff(self):
        old=(self.out/NAME).read_bytes()
        with self.assertRaises(ValueError): self.save([],[dict(self.final,tarih=(self.t.now-timedelta(hours=2)).isoformat())])
        self.assertEqual((self.out/NAME).read_bytes(),old)
    def test_changed_team(self):
        with self.assertRaises(ValueError): self.save([],[dict(self.final,ev='Other')])
    def test_score_change(self):
        self.save([],[self.final]); old=(self.out/NAME).read_bytes()
        with self.assertRaises(ValueError): self.save([],[dict(self.final,ev_gol=4)])
        self.assertEqual((self.out/NAME).read_bytes(),old)
    def test_restore_transition(self):
        dest=self.out/'restored'; dest.mkdir(); restore(self.out/NAME,dest)
        self.save([],[self.final]); self.assertEqual(restore(self.out/NAME,dest),1)
    def test_restore_invalid_transition(self):
        r=self.save([],[self.final]); r['records'][0]['previous_fixture']['ev']='Other'; r['sha256']=payload_hash(r['records']); (self.out/NAME).write_text(json.dumps(r)); dest=self.out/'restored'; dest.mkdir()
        with self.assertRaises(ValueError): restore(self.out/NAME,dest)
    def test_quarantine_blocks_transition(self):
        self.t.bank['karantina']={'1':{}}; r=self.save([],[self.final]); self.assertEqual(r['completed'],0); self.assertEqual(r['records'][0],self.old)
if __name__=='__main__': unittest.main()
