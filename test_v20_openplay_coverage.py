import unittest,tempfile,json,hashlib
from pathlib import Path
from v20_openplay_coverage import coverage
class CoverageTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        (self.p/'matches.csv').write_text('match_id\na\nb\nc\nd\n');(self.p/'shots.csv').write_text('match_id,xg\na,0\na,\nb,0\nd,\n')
        r={'research_only':True,'season':'2024/25','competition':'eng','matches':4,'shots':4,'shots_with_xg':2,'matches_with_xg':2,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in self.p.glob('*.csv')}}
        (self.p/'report.json').write_text(json.dumps(r))
    def test_states(self):
        r=coverage(self.p);self.assertEqual([m['status'] for m in r['matches']],['PARTIAL','OBSERVED_COMPLETE','NO_SHOTS','NO_XG'])
    def test_missing_not_zero(self):
        self.assertEqual([m['observed_total_xg'] for m in coverage(self.p)['matches']],[None,0,None,None])
    def test_tampered(self):
        (self.p/'shots.csv').write_text('bad');self.assertRaises(ValueError,coverage,self.p)
