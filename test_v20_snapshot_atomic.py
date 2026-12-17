import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from v20_lists import snapshot

class SnapshotAtomic(unittest.TestCase):
    def test_failure_preserves_archive(self):
        archive={'old':{'items':[]}}
        now=datetime(2026,12,14,tzinfo=timezone.utc)
        with self.assertRaises(TypeError):
            snapshot(archive,{},now,[None,'A'])
        self.assertEqual(archive,{'old':{'items':[]}})
    def test_success_commits_all(self):
        archive={}; now=datetime(2026,12,14,tzinfo=timezone.utc)
        result=snapshot(archive,{},now,['A'])
        self.assertEqual(len(archive),4)
        self.assertEqual(result,archive['2026-12-14'])
        result['lists'].clear()
        self.assertTrue(archive['2026-12-14']['lists'])
