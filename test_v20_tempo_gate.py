import unittest
from unittest.mock import Mock, patch
from v20_motor_execution import execute
from mersin_lab.motorlar import tempo

class TempoGateTests(unittest.TestCase):
    def gate(self,n):
        rows=[dict(ev='C',dep='D',ev_gol=i%4,dep_gol=1) for i in range(n)]
        g=Mock(); g.get.return_value=dict(fixture=dict(ev='A',dep='B'),history=rows)
        return g,rows
    def test_league_only_output(self):
        g,rows=self.gate(30)
        with patch('v20_motor_execution.run_match') as olympus:
            r=execute(g,'a',180)
        olympus.assert_not_called()
        self.assertEqual(set(r['predictions']),{'TEMPO X'})
        p=r['predictions']['TEMPO X']
        self.assertEqual(list(p['probabilities'].values()),[100*x for x in tempo(rows)])
        self.assertEqual(p['scope'],'league_only')
        self.assertTrue(p['team_history_insufficient'])
        self.assertFalse(p['publish'])
        self.assertIn('DATA',r['unavailable'])
    def test_below_minimum(self):
        g,_=self.gate(29)
        self.assertFalse(execute(g,'a',180)['predictions'])
    def test_invalid_output(self):
        g,_=self.gate(30)
        with patch('v20_motor_execution.mm.tempo',return_value=[float('nan')]*6):
            r=execute(g,'a',180)
        self.assertFalse(r['predictions'])
        self.assertEqual(r['unavailable']['TEMPO X'],'ENGINE_ERROR:ValueError')
    def test_fault(self):
        g,_=self.gate(30)
        with patch('v20_motor_execution.mm.tempo',side_effect=RuntimeError):
            r=execute(g,'a',180)
        self.assertFalse(r['predictions'])
        self.assertEqual(r['unavailable']['TEMPO X'],'ENGINE_ERROR:RuntimeError')

if __name__=='__main__': unittest.main()
