import tempfile, unittest, json
from pathlib import Path
from unittest.mock import Mock
from v20_rollback import begin,recover,discard,JOURNAL
from v20_acceptance_runner import run
from v20_transaction import verify_receipt
class RollbackTests(unittest.TestCase):
    def test_restore_remove(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'a.json').write_bytes(b'old'); begin(p,['a.json','b.json']); (p/'a.json').write_bytes(b'new'); (p/'b.json').write_bytes(b'new')
            self.assertTrue(recover(p)); self.assertEqual((p/'a.json').read_bytes(),b'old'); self.assertFalse((p/'b.json').exists()); self.assertFalse(recover(p))
    def test_failed_runner(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'history.json').write_text('old')
            def fail(*a,**k):
                (p/'history.json').write_text('new'); (p/'audit.json').write_text('{}'); raise ValueError('fail')
            with self.assertRaises(ValueError): run(steps=(('v20_kabul.py',),),check=Mock(),execute=fail,output_dir=p)
            self.assertEqual((p/'history.json').read_text(),'old'); self.assertFalse((p/'audit.json').exists()); self.assertEqual(json.loads((p/'joint_receipt.json').read_text())['status'],'FAILED')
    def test_pending_blocks_read(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); begin(p,[])
            with self.assertRaisesRegex(RuntimeError,'Pending rollback'): verify_receipt(p,[],{})
            discard(p)
    def test_restart_recovers(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'history.json').write_text('old'); begin(p,['history.json']); (p/'history.json').write_text('partial')
            with self.assertRaises(ValueError): run(check=Mock(side_effect=ValueError()),execute=Mock(),output_dir=p)
            self.assertEqual((p/'history.json').read_text(),'old'); self.assertFalse((p/JOURNAL).exists())
