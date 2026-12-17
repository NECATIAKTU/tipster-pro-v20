import json
import tempfile
import unittest
from pathlib import Path
from v20_xg_research_bridge import run_bundle, read_bundle

class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.b = dict(schema_version=1, research_only=True, matches=[], shots=[], targets=[])
        for i in range(1,6):
            mid = str(i)
            self.b['matches'].append(dict(match_id=mid,date=f'2025-01-0{i}',home_id='a',away_id='b',coverage_verified=True,identity_verified=True,final_verified=True))
            self.b['shots'].extend([dict(match_id=mid,team_id='a',shot_id='1',xg=.8),dict(match_id=mid,team_id='b',shot_id='2',xg=.6)])
        self.b['targets'].append(dict(match_id='t',date='2025-01-06',home_id='a',away_id='b',identity_verified=True,baseline_frozen=True,final_verified=True,total_goals=2,baseline_mean=2.))
    def test_bridge(self):
        r=run_bundle(self.b)
        self.assertEqual(r['historical_matches_usable'],5)
        self.assertEqual(r['comparison']['paired_matches'],1)
        self.assertEqual(len(r['comparison']['lines']),6)
        self.assertFalse(r['promotion_allowed'])
    def test_partial(self):
        self.b['shots'][0]['xg']=None
        r=run_bundle(self.b)
        self.assertEqual(r['historical_matches_usable'],4)
        self.assertEqual(r['comparison']['paired_matches'],0)
    def test_unverified(self):
        self.b['matches'][0]['final_verified']=False
        with self.assertRaises(ValueError): run_bundle(self.b)
    def test_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bundle.json';p.write_text(json.dumps(self.b))
            self.assertEqual(len(read_bundle(p)['input_sha256']),64)
            p.write_text('{"schema_version":1,"schema_version":1}')
            with self.assertRaises(ValueError): read_bundle(p)
    def test_no_production(self):
        self.b['research_only']=False
        with self.assertRaises(ValueError): run_bundle(self.b)
