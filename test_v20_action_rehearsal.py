import unittest
from pathlib import Path

class ActionRehearsalTests(unittest.TestCase):
    def test_all_current_paths_use_rehearsal(self):
        s=Path('.github/workflows/v20-offline.yml').read_text()
        self.assertIn('scope=(--lock-rehearsal --verify-calculation)',s)
        calls=[l for l in s.splitlines() if 'python v20_current_execution.py' in l]
        self.assertEqual(len(calls),2)
        self.assertTrue(all('"${scope[@]}"' in l for l in calls))
    def test_required_diagnostic_artifact(self):
        s=Path('.github/workflows/v20-offline.yml').read_text()
        self.assertIn('name: v20-lock-rehearsal\n          path: v20_data/current_lock_rehearsal.json\n          if-no-files-found: error',s)
        self.assertNotIn('schedule:',s)
