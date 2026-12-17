import unittest
from v20_model_independence import audit
from v20_kabul import LINES

class IndependenceTests(unittest.TestCase):
    def sample(self):
        p=dict(probabilities=dict(zip(LINES,[80,60,40,20,10,5])),publish=False)
        return dict(production=False,run_id='x',as_of='x',window=180,rows=[dict(id=str(i),fixture={'lig':'L'},predictions={'PUSULA X':p,'CHAOS X':p}) for i in range(3)])
    def test_baseline_repeats(self):
        a=audit(self.sample())['engines']; self.assertEqual(a['PUSULA X']['leagues']['L']['identical_pairs'],3); self.assertEqual(a['PUSULA X']['role'],'league_baseline')
    def test_ensemble_dependencies(self):
        a=audit(self.sample())['engines']; self.assertEqual(len(a['CHAOS X']['depends_on']),5); self.assertEqual(a['MERSIN']['role'],'ensemble'); self.assertEqual(a['RADAR X']['role'],'deviation_only')
    def test_duplicate_rejected(self):
        x=self.sample(); x['rows'].append(x['rows'][0]); self.assertRaises(ValueError,audit,x)
    def test_production_rejected(self):
        x=self.sample(); x['production']=True; self.assertRaises(ValueError,audit,x)
