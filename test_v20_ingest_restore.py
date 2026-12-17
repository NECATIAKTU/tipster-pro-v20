import unittest,json
from pathlib import Path
from tempfile import TemporaryDirectory
from v20_ingest_restore import restore
from v20_ingest_commit import NAME,payload_hash,commit
import test_v20_ingest_preview as fixtures
class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); self.out=self.root/'out'; self.out.mkdir()
        t=fixtures.TransferTests(); t.setUp()
        self.data=commit(self.root,t.report('fixtures',[t.f]),t.report('matches',[t.r]),[],t.bank,t.now); self.source=self.root/NAME
    def test_restore(self):
        self.assertEqual(restore(self.source,self.out),2); self.assertEqual(json.loads((self.out/NAME).read_text()),self.data)
    def test_tamper(self):
        self.data['records'][0]['ev']='Other'; self.source.write_text(json.dumps(self.data)); self.assertRaises(ValueError,restore,self.source,self.out)
    def test_production(self):
        self.data['production']=True; self.source.write_text(json.dumps(self.data)); self.assertRaises(ValueError,restore,self.source,self.out)
    def test_no_loss(self):
        restore(self.source,self.out); old=(self.out/NAME).read_bytes(); self.data['records'].pop(); self.data['sha256']=payload_hash(self.data['records']); self.source.write_text(json.dumps(self.data)); self.assertRaises(ValueError,restore,self.source,self.out); self.assertEqual((self.out/NAME).read_bytes(),old)
    def test_invalid_score_range(self):
        r=next(r for r in self.data['records'] if r['kind']=='matches'); r['ev_gol']=31
        self.data['sha256']=payload_hash(self.data['records']); self.source.write_text(json.dumps(self.data))
        self.assertRaises(ValueError,restore,self.source,self.out)
    def test_commit_rejects_invalid_existing_bank(self):
        t=fixtures.TransferTests(); t.setUp()
        self.data['live_verified']=True; self.source.write_text(json.dumps(self.data)); before=self.source.read_bytes()
        self.assertRaises(ValueError,commit,self.root,t.report('fixtures',[t.f]),t.report('matches',[t.r]),[],t.bank,t.now)
        self.assertEqual(self.source.read_bytes(),before)
