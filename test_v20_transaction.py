import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from v20_transaction import verify_receipt
from v20_kabul import write
from v20_acceptance_runner import run

class TransactionTests(unittest.TestCase):
    def test_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); steps=(('example',),); contracts={'example':{'a.json':dict}}
            write(p/'a.json',{})
            receipt={'status':'PASSED_OFFLINE','production':False,'finished':'now','run_id':'test','steps':[{'step':'example','outputs':{'a.json':hashlib.sha256((p/'a.json').read_bytes()).hexdigest()}}]}
            write(p/'joint_receipt.json',receipt)
            self.assertEqual(verify_receipt(p,steps,contracts),receipt)
            for status in ('RUNNING','FAILED'):
                write(p/'joint_receipt.json',dict(receipt,status=status))
                with self.assertRaises(RuntimeError): verify_receipt(p,steps,contracts)
            write(p/'joint_receipt.json',receipt)
            write(p/'a.json',{'changed':True})
            with self.assertRaises(RuntimeError): verify_receipt(p,steps,contracts)
    def test_failed_initial_guard_invalidates_old_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); write(p/'joint_receipt.json',{'status':'PASSED_OFFLINE'})
            with self.assertRaises(ValueError): run(check=Mock(side_effect=ValueError()),execute=Mock(),output_dir=p)
            import json
            self.assertEqual(json.loads((p/'joint_receipt.json').read_text())['status'],'FAILED')
    def test_failed_json_write_preserves_previous_data(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); write(p/'a.json',{'ok':True}); old=(p/'a.json').read_bytes()
            with self.assertRaises(ValueError): write(p/'a.json',float('nan'))
            self.assertEqual((p/'a.json').read_bytes(),old)
            self.assertEqual(len(list(p.iterdir())),1)
