import unittest,tempfile,json,hashlib
from pathlib import Path
from v20_openplay_audit import audit
class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        (self.p/'matches.csv').write_text('match_id\na\nb\nc\n');(self.p/'shots.csv').write_text('match_id,xg\na,0\na,\nb,0.4\n');self.report={'research_only':True,'season':'2024/25','competition':'eng','matches':3,'shots':3,'shots_with_xg':2,'matches_with_xg':2};self.save()
    def save(self):
        self.report['sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in self.p.glob('*.csv')};(self.p/'report.json').write_text(json.dumps(self.report))
    def test_missing_not_zero(self):
        r=audit(self.p);self.assertEqual((r['missing_xg_shots'],r['matches_without_xg'],r['matches_with_complete_shot_xg']),(1,1,1))
    def test_tamper(self):
        (self.p/'shots.csv').write_text('bad');self.assertRaises(ValueError,audit,self.p)
    def test_unknown(self):
        (self.p/'shots.csv').write_text('match_id,xg\nz,0\na,\nb,0.4\n');self.save();self.assertRaises(ValueError,audit,self.p)
    def test_nan(self):
        (self.p/'shots.csv').write_text('match_id,xg\na,nan\na,\nb,0.4\n');self.save();self.assertRaises(ValueError,audit,self.p)
    def test_count(self):
        self.report['shots_with_xg']=3;self.save();self.assertRaises(ValueError,audit,self.p)
    def test_duplicate(self):
        (self.p/'matches.csv').write_text('match_id\na\na\nc\n');self.save();self.assertRaises(ValueError,audit,self.p)
    def test_duplicate_header(self):
        (self.p/'shots.csv').write_text('match_id,xg,xg\na,0,0\na,,\nb,0.4,0.4\n');self.save();self.assertRaises(ValueError,audit,self.p)
    def test_short_row(self):
        (self.p/'shots.csv').write_text('match_id,xg\na,0\na\nb,0.4\n');self.save();self.assertRaises(ValueError,audit,self.p)
    def test_extra_column(self):
        (self.p/'shots.csv').write_text('match_id,xg\na,0,extra\na,\nb,0.4\n');self.save();self.assertRaises(ValueError,audit,self.p)
    def test_whitespace_id(self):
        (self.p/'matches.csv').write_text('match_id\na\nb\n \n');self.save();self.assertRaises(ValueError,audit,self.p)

    def test_noninteger_counts(self):
        for key in ('matches','shots','shots_with_xg','matches_with_xg'):
            original=self.report[key]
            for invalid in (float(original), True, str(original), -1):
                with self.subTest(key=key,invalid=invalid):
                    self.report[key]=invalid;self.save();self.assertRaises(ValueError,audit,self.p)
            self.report[key]=original
    def test_no_xg(self):
        (self.p/'shots.csv').write_text('match_id,xg\na,\na,\nb,\n')
        self.report['shots_with_xg']=0;self.report['matches_with_xg']=0;self.save()
        self.assertRaises(ValueError,audit,self.p)

    def test_invalid_checksum_manifest(self):
        for invalid in (None, [], {}, {'matches.csv':'x'*64}, {'matches.csv':True,'shots.csv':'0'*64}, {'matches.csv':'0'*64,'shots.csv':'0'*64,'extra.csv':'0'*64}):
            with self.subTest(invalid=invalid):
                self.report['sha256']=invalid
                (self.p/'report.json').write_text(json.dumps(self.report))
                self.assertRaises(ValueError,audit,self.p)
    def test_duplicate_manifest_keys(self):
        raw=(self.p/'report.json').read_text()
        for modified in (raw.replace('"matches": 3','"matches": 99, "matches": 3'),raw.replace('"matches.csv":','"matches.csv": "ignored", "matches.csv":')):
            (self.p/'report.json').write_text(modified)
            self.assertRaises(ValueError,audit,self.p)
    def test_nonobject_report(self):
        for invalid in ([], None, 42):
            (self.p/'report.json').write_text(json.dumps(invalid))
            self.assertRaises(ValueError,audit,self.p)

    def test_nonstandard_json_constants(self):
        for value in (float('nan'), float('inf'), -float('inf')):
            self.report['extra']=value;self.save()
            self.assertRaises(ValueError,audit,self.p)
    def test_control_character_match_id(self):
        (self.p/'matches.csv').write_text('match_id\na\nb\nc\x00d\n');self.save()
        self.assertRaises(ValueError,audit,self.p)
    def test_invalid_header_whitespace(self):
        (self.p/'matches.csv').write_text('match_id, extra\na,1\nb,2\nc,3\n');self.save()
        self.assertRaises(ValueError,audit,self.p)
    def test_xg_control_character(self):
        (self.p/'shots.csv').write_text('match_id,xg\na,0\na,\nb,0.4\t\n');self.save()
        self.assertRaises(ValueError,audit,self.p)

    def test_json_overflow(self):
        raw=(self.p/'report.json').read_text()
        (self.p/'report.json').write_text(raw[:-1]+', "extra": 1e999}')
        self.assertRaises(ValueError,audit,self.p)
    def test_nonstandard_xg_digits(self):
        for invalid in ('0.4_0','０.４','0.4\u200b'):
            with self.subTest(invalid=invalid):
                (self.p/'shots.csv').write_text('match_id,xg\na,0\na,\nb,'+invalid+'\n');self.save()
                self.assertRaises(ValueError,audit,self.p)
    def test_scientific_xg(self):
        (self.p/'shots.csv').write_text('match_id,xg\na,0\na,\nb,4e-1\n');self.save()
        self.assertEqual(audit(self.p)['shots_with_xg'],2)
    def test_invisible_unicode_id(self):
        (self.p/'matches.csv').write_text('match_id\na\nb\nc\u200b\n');self.save()
        self.assertRaises(ValueError,audit,self.p)

    def test_exact_xg_bounds(self):
        for invalid in ('-1e-400', '1.00000000000000000000001', '1e-400', '1e999999999999999999999999'):
            with self.subTest(invalid=invalid):
                (self.p/'shots.csv').write_text('match_id,xg\na,0\na,\nb,'+invalid+'\n');self.save()
                self.assertRaises(ValueError,audit,self.p)
    def test_exact_xg_valid_boundaries(self):
        for valid in ('0', '-0', '1', '0.99999999999999999999999', '1e-300'):
            with self.subTest(valid=valid):
                (self.p/'shots.csv').write_text('match_id,xg\na,0\na,\nb,'+valid+'\n');self.save()
                self.assertEqual(audit(self.p)['shots_with_xg'],2)

    def test_duplicate_shot_id(self):
        (self.p/'shots.csv').write_text('match_id,shot_id,xg\na,s1,0\na,s1,\nb,s1,0.4\n');self.save()
        self.assertRaisesRegex(ValueError,'duplicate shot ID',audit,self.p)
    def test_shot_ids_across_matches(self):
        (self.p/'shots.csv').write_text('match_id,shot_id,xg\na,s1,0\na,s2,\nb,s1,0.4\n');self.save()
        self.assertEqual(audit(self.p)['shots_with_xg'],2)
    def test_invalid_shot_id(self):
        for invalid in ('',' s2','s2\u200b'):
            with self.subTest(invalid=invalid):
                (self.p/'shots.csv').write_text('match_id,shot_id,xg\na,s1,0\na,'+invalid+',\nb,s1,0.4\n');self.save()
                self.assertRaisesRegex(ValueError,'invalid shot ID',audit,self.p)
