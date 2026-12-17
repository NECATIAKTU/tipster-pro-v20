import json, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock
from v20_acceptance_runner import run, STAGE_TIMEOUTS, STEPS

class TimeoutTests(unittest.TestCase):
    def test_all_steps_have_bounded_timeout(self):
        self.assertEqual(set(STAGE_TIMEOUTS), {s[0] for s in STEPS})
        self.assertTrue(all(0 < t <= 1800 for t in STAGE_TIMEOUTS.values()))
        executor=Mock()
        run(steps=(('v20_motor_execution.py',),),check=Mock(),execute=executor)
        self.assertEqual(executor.call_args.kwargs['timeout'],1800)
    def test_timeout_rolls_back_and_records_failure(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'history.json').write_text('old')
            def fail(*args,**kwargs):
                (p/'history.json').write_text('new')
                raise subprocess.TimeoutExpired(args[0],kwargs['timeout'])
            with self.assertRaises(subprocess.TimeoutExpired):
                run(steps=(('v20_kabul.py',),),check=Mock(),execute=fail,output_dir=p)
            self.assertEqual((p/'history.json').read_text(),'old')
            r=json.loads((p/'joint_receipt.json').read_text())
            self.assertEqual((r['status'],r['failed_step'],r['timeout_seconds']),('FAILED','v20_kabul.py',600))
