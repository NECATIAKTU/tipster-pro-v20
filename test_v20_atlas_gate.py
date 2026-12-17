import unittest
from unittest.mock import Mock, patch
from v20_motor_execution import execute

class AtlasGateTests(unittest.TestCase):
    def gate(self,n,home=5,away=5):
        rows=[dict(ev='A' if i<home else 'C',dep='B' if i<away else 'D',ev_gol=2,dep_gol=1) for i in range(n)]
        g=Mock();g.get.return_value=dict(fixture=dict(ev='A',dep='B'),history=rows)
        return g
    def test_twenty_matches(self):
        with patch('v20_motor_execution.run_match') as olympus:
            r=execute(self.gate(20),'a',180)
        olympus.assert_not_called()
        self.assertEqual(set(r['predictions']),{'ATLAS X'})
        self.assertFalse(r['predictions']['ATLAS X']['publish'])
        self.assertIsNone(r['predictions']['ATLAS X']['score'])
    def test_below_minimum(self):
        for g in (self.gate(19),self.gate(20,4),self.gate(20,5,4)):
            self.assertFalse(execute(g,'a',180)['predictions'])
    def test_fault_isolated(self):
        with patch('v20_motor_execution.mm.atlas',side_effect=ValueError):
            r=execute(self.gate(20),'a',180)
        self.assertEqual(r['unavailable']['ATLAS X'],'ENGINE_ERROR:ValueError')
        self.assertFalse(r['predictions'])
    def test_bad_vector(self):
        with patch('v20_motor_execution.mm.atlas',return_value=[float('nan')]*6):
            r=execute(self.gate(29),'a',180)
        self.assertFalse(r['predictions'])

if __name__=='__main__': unittest.main()
