import json
import zipfile
import unittest
from test_v20_snapshot_reader import SnapshotReaderTests
from v20_snapshot_reader import load_snapshot

class ContractGuardTests(unittest.TestCase):
    def setUp(self):
        helper = SnapshotReaderTests()
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        helper.build()
        self.p, self.contracts = helper.p, helper.contracts

    def test_duplicate_contract(self):
        with self.assertRaises(ValueError):
            load_snapshot(self.p, {**self.contracts, 'other': {'history.json': list}})

    def test_reserved_contract(self):
        with self.assertRaises(ValueError):
            load_snapshot(self.p, {'stage': {'snapshot_manifest.json': dict}})

    def test_invalid_run_ids(self):
        with zipfile.ZipFile(self.p) as z:
            entries = {n:z.read(n) for n in z.namelist()}
        manifest = json.loads(entries['snapshot_manifest.json'])
        for value in (True, 1, [], {}, '   '):
            with self.subTest(value=value):
                manifest['run_id'] = value
                with zipfile.ZipFile(self.p, 'w') as z:
                    for name, raw in entries.items():
                        z.writestr(name, json.dumps(manifest) if name == 'snapshot_manifest.json' else raw)
                with self.assertRaises(ValueError):
                    load_snapshot(self.p, self.contracts)

    def test_output_safety_flags(self):
        import hashlib
        for key in ('production', 'production_eligible', 'live_verified'):
            for value in (True, 1, 'true', None, [], {}):
                with self.subTest(key=key, value=value):
                    self.p.unlink(missing_ok=True)
                    helper = SnapshotReaderTests()
                    helper.setUp()
                    self.addCleanup(helper.doCleanups)
                    helper.data['team_stage5.json'][key] = value
                    helper.build()
                    with self.assertRaises(ValueError):
                        load_snapshot(helper.p, helper.contracts)

    def test_output_publication_flag(self):
        for value in (False, 0, 1, 'true', None, [], {}):
            with self.subTest(value=value):
                helper = SnapshotReaderTests()
                helper.setUp()
                self.addCleanup(helper.doCleanups)
                helper.data['team_stage5.json']['publication_blocked'] = value
                helper.build()
                with self.assertRaises(ValueError):
                    load_snapshot(helper.p, helper.contracts)
        helper = SnapshotReaderTests()
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        helper.data['team_stage5.json']['publication_blocked'] = True
        helper.build()
        load_snapshot(helper.p, helper.contracts)

    def test_nested_unsafe_flags(self):
        for key, value in (('production', True), ('production_eligible', 0), ('live_verified', 'false'), ('publication_blocked', False)):
            with self.subTest(key=key):
                helper = SnapshotReaderTests()
                helper.setUp()
                self.addCleanup(helper.doCleanups)
                helper.data['history.json'] = [{'nested': [{key: value}]}]
                helper.build()
                with self.assertRaises(ValueError):
                    load_snapshot(helper.p, helper.contracts)

    def test_nested_safe_flags(self):
        helper = SnapshotReaderTests()
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        helper.data['history.json'] = [{'nested': [{'production': False, 'publication_blocked': True}]}]
        helper.build()
        load_snapshot(helper.p, helper.contracts)

    def test_manifest_nested_unsafe_flags(self):
        with zipfile.ZipFile(self.p) as z:
            entries = {n: z.read(n) for n in z.namelist()}
        manifest = json.loads(entries['snapshot_manifest.json'])
        for extra in ({'production_eligible': True}, {'metadata': [{'live_verified': True}]}, {'metadata': {'publication_blocked': False}}):
            with self.subTest(extra=extra):
                with zipfile.ZipFile(self.p, 'w') as z:
                    for name, raw in entries.items():
                        z.writestr(name, json.dumps({**manifest, **extra}) if name == 'snapshot_manifest.json' else raw)
                with self.assertRaises(ValueError):
                    load_snapshot(self.p, self.contracts)

    def test_invalid_contract_shapes(self):
        for contracts in (None, [], {}, {'stage': []}, {'stage': {}}, {'stage': {'history.json': str}}):
            with self.subTest(contracts=contracts), self.assertRaises(ValueError):
                load_snapshot(self.p, contracts)

    def test_invalid_contract_names(self):
        for name in ('', '.', '..', 'a/b.json', 'a\\b.json', 'a:b.json', 'a\x00.json', 1):
            with self.subTest(name=name), self.assertRaises(ValueError):
                load_snapshot(self.p, {'stage': {name: list}})

    def test_special_zip_entries(self):
        import stat
        with zipfile.ZipFile(self.p) as z:
            entries = {n: z.read(n) for n in z.namelist()}
        for mode in (stat.S_IFLNK, stat.S_IFIFO, stat.S_IFDIR):
            with self.subTest(mode=mode):
                with zipfile.ZipFile(self.p, 'w') as z:
                    for name, raw in entries.items():
                        info = zipfile.ZipInfo(name)
                        info.create_system = 3
                        info.external_attr = (mode | 0o644) << 16 if name == 'history.json' else 0o644 << 16
                        z.writestr(info, raw)
                with self.assertRaisesRegex(ValueError, 'Unsafe snapshot entry'):
                    load_snapshot(self.p, self.contracts)

    def test_nul_truncated_zip_name(self):
        raw = self.p.read_bytes()
        # Replace a same-length name in both local and central headers.
        with zipfile.ZipFile(self.p) as z:
            entries = {n: z.read(n) for n in z.namelist()}
        with zipfile.ZipFile(self.p, 'w') as z:
            for name, data in entries.items():
                z.writestr(name + 'XX' if name == 'history.json' else name, data)
        self.p.write_bytes(self.p.read_bytes().replace(b'history.jsonXX', b'history.json\x00X'))
        with self.assertRaisesRegex(ValueError, 'Unsafe snapshot entry'):
            load_snapshot(self.p, self.contracts)
