import unittest,tempfile,time,json
from pathlib import Path
from unittest.mock import Mock
from v20_acceptance_runner import validate_outputs,run
class JointContract(unittest.TestCase):
    def test_stale_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'a.json').write_text('{}')
            with self.assertRaises(RuntimeError): validate_outputs(p,{'a.json':dict},time.time_ns()+1000000)
    def test_wrong_type(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'a.json').write_text('[]')
            with self.assertRaises(RuntimeError): validate_outputs(p,{'a.json':dict},0)
    def test_false_production_claim(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'a.json').write_text('{"production":true}')
            with self.assertRaises(RuntimeError): validate_outputs(p,{'a.json':dict},0)
    def test_missing_output_stops_chain(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); executor=Mock()
            with self.assertRaises(RuntimeError): run(check=Mock(),execute=executor,output_dir=p)
            self.assertEqual(executor.call_count,1)
            self.assertEqual(json.loads((p/'joint_receipt.json').read_text())['status'],'FAILED')
    def test_valid_output_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'a.json').write_text('{}')
            self.assertEqual(len(validate_outputs(p,{'a.json':dict},0)['a.json']),64)
