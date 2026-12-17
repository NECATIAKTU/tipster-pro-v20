import tempfile, unittest, json
from pathlib import Path
from datetime import datetime, timezone
from v20_lock_store import commit_local_locks
from v20_kabul import LINES

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name); self.p=self.d/'locks.json'; self.p.write_text('{}')
        self.now=datetime(2026,12,15,tzinfo=timezone.utc)
        self.r=dict(engine='A',id='1',kickoff='2026-12-16T00:00:00Z',probabilities=dict(zip(LINES,[90,80,70,40,20,10])))
    def test_retry(self):
        self.assertEqual(commit_local_locks(self.d,[self.r],self.now),1)
        old=self.p.read_bytes()
        self.assertEqual(commit_local_locks(self.d,[dict(self.r,probabilities={})],self.now),0)
        self.assertEqual(old,self.p.read_bytes())
    def test_batch_rollback(self):
        with self.assertRaises(ValueError): commit_local_locks(self.d,[self.r,dict(self.r,id='2',kickoff=self.now.isoformat())],self.now)
        self.assertEqual(self.p.read_text(),'{}')
    def test_missing(self):
        self.p.unlink()
        with self.assertRaises(ValueError): commit_local_locks(self.d,[self.r],self.now)
        self.assertFalse(self.p.exists())
    def test_corruption(self):
        commit_local_locks(self.d,[self.r],self.now)
        data=json.loads(self.p.read_text()); data['A|1']['choice']='1.5 UST'; self.p.write_text(json.dumps(data))
        with self.assertRaises(ValueError): commit_local_locks(self.d,[],self.now)
    def test_symlink(self):
        self.p.unlink(); target=self.d/'other'; target.write_text('{}'); self.p.symlink_to(target)
        with self.assertRaises(ValueError): commit_local_locks(self.d,[self.r],self.now)
        self.assertEqual(target.read_text(),'{}')

    def test_duplicate_json(self):
        self.p.write_text('{"A|1":{},"A|1":{}}')
        with self.assertRaisesRegex(ValueError,'duplicate JSON'):
            commit_local_locks(self.d,[],self.now)
    def test_hardlink(self):
        import os
        other=self.d/'other.json'
        os.link(self.p,other)
        with self.assertRaisesRegex(ValueError,'unsafe ledger'):
            commit_local_locks(self.d,[self.r],self.now)
        self.assertEqual(other.read_text(),'{}')

    def test_post_write_verification(self):
        from unittest.mock import patch
        with patch('v20_lock_store.write', return_value=None):
            with self.assertRaisesRegex(ValueError, 'post-write'):
                commit_local_locks(self.d,[self.r],self.now)
        self.assertEqual(self.p.read_text(),'{}')

    def test_unsafe_workspace_lock(self):
        import os
        other=self.d/'other.lock'
        other.write_text('')
        os.link(other,self.d/'.v20-run.lock')
        with self.assertRaisesRegex(ValueError,'unsafe workspace lock'):
            commit_local_locks(self.d,[self.r],self.now)
        self.assertEqual(self.p.read_text(),'{}')
