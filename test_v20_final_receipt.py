import hashlib,tempfile,unittest
from pathlib import Path
from v20_acceptance_runner import validate_final_receipt
class FinalReceiptTests(unittest.TestCase):
    def test_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'a.json').write_bytes(b'{}')
            validate_final_receipt(p,[{'outputs':{'a.json':hashlib.sha256(b'{}').hexdigest()}}])
    def test_changed_or_removed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); f=p/'a.json'; f.write_bytes(b'[]')
            steps=[{'outputs':{'a.json':hashlib.sha256(b'{}').hexdigest()}}]
            with self.assertRaises(RuntimeError): validate_final_receipt(p,steps)
            f.unlink()
            with self.assertRaises(RuntimeError): validate_final_receipt(p,steps)
