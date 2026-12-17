import io, zipfile, unittest
from datetime import date
from test_v20_archive_mixed import A,B,J,T
from v20_archive_mapping_guard import guarded_run

class GuardTests(unittest.TestCase):
    def run_mapping(self, mapping):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            z.writestr(A,J); z.writestr(B,T)
        return guarded_run(b.getvalue(),mapping,date(2025,1,1),date(2025,12,31))
    def test_country_mismatch(self):
        with self.assertRaises(ValueError): self.run_mapping({'finland/a.json':{'league':'rus.1'}})
    def test_unknown_path(self):
        with self.assertRaises(ValueError): self.run_mapping({'finland/missing.json':{'league':'fin.1'}})
    def test_invalid_season(self):
        with self.assertRaises(ValueError): self.run_mapping({'finland/b.txt':{'league':'fin.1','season_years':[2023,2025]}})
    def test_valid(self):
        r=self.run_mapping({'finland/a.json':{'league':'fin.1'},'finland/b.txt':{'league':'fin.1','season_years':[2025]}})
        self.assertEqual(r['status'],'research_ready'); self.assertEqual(len(r['records']),1); self.assertFalse(r['production'])
    def test_discovery(self):
        self.assertEqual(self.run_mapping({})['status'],'no_records')
