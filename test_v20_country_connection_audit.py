import unittest
from v20_country_connection_audit import audit,run
import motor_ulke_filtresi as scope
from mersin_lab import motor_ulke_filtresi as lab

class ConnectionAudit(unittest.TestCase):
    def test_actual_bank_not_stale_catalog(self):
        r=audit({'A':['eng']},{'A':['eng']},[{'kod':'eng.1','gecmis':999}], [{'lig':'eng.2'}],[])
        self.assertEqual(r['summary']['with_local_history'],1)
        self.assertEqual(r['rows'][0]['central_records'],0)
        self.assertEqual(r['rows'][1]['allowed'],['A','MERSIN','CHAOS X'])
    def test_conflict_and_unassigned(self):
        r=audit({'A':['eng'],'B':['eng','fra']},{},[],[{'lig':'eng.1'},{'lig':'xyz.1'}],[])
        self.assertFalse(r['mirror_consistent']); self.assertEqual(r['conflicts'],{'eng':['A','B']}); self.assertEqual(r['countries_without_history'],['fra']); self.assertTrue(all(not x['allowed'] for x in r['rows']))
    def test_routing(self):
        good={'lig_kodu':'eng.1','lig':'Premier League'}; conflict={'lig_kodu':'eng.1','lig':'esp.1'}; same={'lig_kodu':'eng.1','lig':' ENG.1 '}
        for m in (scope,lab):
            for e in ('PUSULA X','MERSIN','CHAOS X'):
                self.assertEqual(m.motor_maclari(e,[good,conflict,same,None]),[good,same])
    def test_real_assignments(self):
        r=run(); self.assertEqual(r['assigned_countries'],47); self.assertTrue(r['mirror_consistent']);self.assertFalse(r['conflicts']);self.assertFalse(r['live_verified'])
