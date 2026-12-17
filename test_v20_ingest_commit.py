import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from v20_ingest_commit import commit, NAME
import test_v20_ingest_preview as fixtures

class CommitTests(unittest.TestCase):
    def setUp(self):
        self.t=fixtures.TransferTests(); self.t.setUp(); self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.out=Path(self.tmp.name)
    def save(self,fs=None,rs=None):
        t=self.t
        return commit(self.out,t.report('fixtures',[t.f] if fs is None else fs),t.report('matches',[t.r] if rs is None else rs),[],t.bank,t.now)
    def test_persist(self):
        r=self.save(); self.assertEqual(r['added'],2); self.assertEqual(r['promoted'],0); self.assertTrue((self.out/NAME).exists())
    def test_repeat(self):
        self.save(); r=self.save(); self.assertEqual((r['added'],r['unchanged'],len(r['records'])),(0,2,2))
    def test_conflict_preserves(self):
        self.save(); p=self.out/NAME; old=p.read_bytes()
        with self.assertRaises(ValueError): self.save(rs=[dict(self.t.r,ev_gol=3)])
        self.assertEqual(p.read_bytes(),old)
    def test_write_failure_preserves(self):
        self.save(); p=self.out/NAME; old=p.read_bytes()
        with patch('v20_ingest_commit.write',side_effect=OSError('disk')):
            with self.assertRaises(OSError): self.save()
        self.assertEqual(p.read_bytes(),old)
    def test_tamper(self):
        self.save(); p=self.out/NAME; p.write_text(p.read_text().replace('"ev_gol": 2','"ev_gol": 5'))
        with self.assertRaises(ValueError): self.save()
    def test_quarantine(self):
        self.t.bank['karantina']={'1':{}}; self.assertEqual(self.save()['added'],1)
