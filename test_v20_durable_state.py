import copy,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import test_v20_current_execution as fixture_tests
from v20_current_execution import make_receipt
from v20_durable_state import make_state,validate_state,restore_state,check_review_continuity
from v20_ingest_commit import NAME,payload_hash

class StateTests(unittest.TestCase):
    def setUp(self):
        f=fixture_tests.CurrentExecutionTests(); f.setUp()
        d,m,r=f.receipt_inputs(); self.review=f.f.review(); self.receipt=make_receipt(d,m,r)
    def test_roundtrip_restore(self):
        s=make_state(self.review,self.receipt)
        with TemporaryDirectory() as tmp:
            p=Path(tmp); src=p/'state.json'; src.write_text(json.dumps(s))
            self.assertEqual(restore_state(src,p),1)
            self.assertEqual(json.loads((p/NAME).read_text()),self.review)
    def test_mixed_state(self):
        r=copy.deepcopy(self.review); r['records']=[];r['sha256']=payload_hash([])
        with self.assertRaises(ValueError):make_state(r,self.receipt)
    def test_tamper(self):
        s=make_state(self.review,self.receipt);s['review']['checked_at']='2026-12-13T00:00:00+00:00'
        with self.assertRaises(ValueError):validate_state(s)
    def test_loss(self):
        r=copy.deepcopy(self.review);r['records']=[];r['sha256']=payload_hash([])
        with self.assertRaises(ValueError):check_review_continuity(self.review,r)

    def test_legacy_migration(self):
        from v20_durable_state import migrate_legacy,load_state
        with TemporaryDirectory() as tmp:
            p=Path(tmp); a=p/'review.json'; b=p/'receipt.json'; d=p/'state.json'
            a.write_text(json.dumps(self.review)); b.write_text(json.dumps(self.receipt))
            self.assertEqual(migrate_legacy(a,b,d),load_state(d))
            before=d.read_bytes()
            with self.assertRaises(ValueError): migrate_legacy(a,b,d)
            self.assertEqual(d.read_bytes(),before)
    def test_migration_rejects_mixed(self):
        from v20_durable_state import migrate_legacy
        with TemporaryDirectory() as tmp:
            p=Path(tmp); a=p/'review.json'; b=p/'receipt.json'; d=p/'state.json'
            r=copy.deepcopy(self.review);r['records']=[];r['sha256']=payload_hash([])
            a.write_text(json.dumps(r)); b.write_text(json.dumps(self.receipt))
            with self.assertRaises(ValueError): migrate_legacy(a,b,d)
            self.assertFalse(d.exists())

    def test_checkpoint_idempotent_and_rejects_unsafe_destination(self):
        from v20_durable_state import commit_checkpoint
        state=make_state(self.review,self.receipt)
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'checkpoint.json'
            self.assertTrue(commit_checkpoint(p,state))
            before=p.read_bytes()
            self.assertFalse(commit_checkpoint(p,state))
            self.assertEqual(p.read_bytes(),before)
            link=p.with_name('link.json'); link.symlink_to(p)
            with self.assertRaises(ValueError): commit_checkpoint(link,state)
            self.assertEqual(p.read_bytes(),before)

    def test_checkpoint_rejects_changed_same_time(self):
        from v20_durable_state import commit_checkpoint
        state=make_state(self.review,self.receipt)
        receipt=copy.deepcopy(self.receipt)
        receipt['output']['window']=90
        receipt['sha256']=payload_hash({k:v for k,v in receipt.items() if k!='sha256'})
        changed=make_state(self.review,receipt)
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'checkpoint.json'; commit_checkpoint(p,state)
            before=p.read_bytes()
            with self.assertRaises(ValueError):commit_checkpoint(p,changed)
            self.assertEqual(p.read_bytes(),before)
