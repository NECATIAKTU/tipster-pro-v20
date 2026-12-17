import unittest
from v20_snapshot_reader import _strict_json

class StrictSnapshotTests(unittest.TestCase):
    def test_duplicate(self):
        for raw in ('{"production":true,"production":false}', '{"nested":{"x":1,"x":2}}'):
            with self.assertRaises(ValueError): _strict_json(raw)
    def test_nonfinite(self):
        for raw in ('[NaN]', '[Infinity]', '[-Infinity]'):
            with self.assertRaises(ValueError): _strict_json(raw)
    def test_valid(self):
        self.assertEqual(_strict_json('{"a":[1,2.5,null]}'), {'a':[1,2.5,None]})

    def test_exponent_overflow(self):
        for raw in ("[1e999]", "[-1e999]", '{"nested":[1e309]}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                _strict_json(raw)

    def test_finite_exponents(self):
        self.assertEqual(_strict_json("[1e2,-2e-2,1e308]"), [100.0,-0.02,1e308])
