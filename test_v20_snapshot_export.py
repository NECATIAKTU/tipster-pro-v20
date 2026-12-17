import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from v20_snapshot_export import export_snapshot
from v20_run_lock import workspace_lock

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.out=Path(self.tmp.name); self.target=self.out/'offline_snapshot.zip'
        self.steps=(('example',),); self.contracts={'example':{'a.json':dict}}
        (self.out/'a.json').write_text('{}')
        self.receipt={'status':'PASSED_OFFLINE','production':False,'finished':'now','run_id':'test','steps':[{'step':'example','outputs':{'a.json':hashlib.sha256(b'{}').hexdigest()}}]}
        self.save()
    def save(self): (self.out/'joint_receipt.json').write_text(json.dumps(self.receipt))
    def export(self): return export_snapshot(self.out,self.target,self.steps,self.contracts)
    def test_export(self):
        m=self.export()
        self.assertTrue(m['publication_blocked']); self.assertFalse(m['production'])
        with zipfile.ZipFile(self.target) as z:
            self.assertEqual(z.read('a.json'),b'{}'); self.assertEqual(json.loads(z.read('snapshot_manifest.json')),m)
    def test_failure_keeps_previous_snapshot(self):
        self.export(); before=self.target.read_bytes(); (self.out/'a.json').write_text('{"changed":true}')
        with self.assertRaises(RuntimeError): self.export()
        self.assertEqual(self.target.read_bytes(),before)
    def test_concurrent_rejected(self):
        with workspace_lock(self.out):
            with self.assertRaises(RuntimeError): self.export()
        self.assertFalse(self.target.exists())
    def test_failed_receipt_rejected(self):
        self.receipt['status']='FAILED'; self.save()
        with self.assertRaises(RuntimeError): self.export()
        self.assertFalse(self.target.exists())
