import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from v20_run_lock import workspace_lock
from v20_acceptance_runner import run

class RunLockTests(unittest.TestCase):
    def test_competing_runner_does_not_touch_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); receipt=p/'joint_receipt.json'; receipt.write_text('original')
            executor=Mock()
            with workspace_lock(p):
                with self.assertRaisesRegex(RuntimeError,'already in use'):
                    run(check=Mock(),execute=executor,output_dir=p)
            executor.assert_not_called()
            self.assertEqual(receipt.read_text(),'original')
    def test_released_after_exception(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with self.assertRaises(ValueError):
                with workspace_lock(p): raise ValueError()
            with workspace_lock(p): pass
