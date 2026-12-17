import unittest
from v20_motor_shadow_audit import audit,MOTORS
from motor_ulke_filtresi import DAGILIM
from v20_goal_choice import LINES
class TestAudit(unittest.TestCase):
    def row(self,m,i=0,values=(90,70,50,30,20,10)):
        return dict(id=str(i),fixture={'lig':DAGILIM[m][0]+'.1'},predictions={m:{'publish':False,'probabilities':dict(zip(LINES,values))}})
    def test_each(self):
        a=audit([self.row(m,i) for i,m in enumerate(MOTORS)])
        self.assertEqual(len(a['motors']),9)
        for c in a['motors'].values(): self.assertEqual(c['2.5 UST'],1)
    def test_no_fallback(self):
        a=audit([self.row(MOTORS[0],values=(90,60,50,30,20,10))]); self.assertEqual(a['motors'][MOTORS[0]]['no_1_5_fallback'],1)
    def test_isolation(self):
        r=self.row(MOTORS[0]); r['predictions']={MOTORS[1]:r['predictions'][MOTORS[0]]}; self.assertEqual(audit([r])['motors'][MOTORS[0]]['missing'],1)
    def test_invalid(self):
        r=self.row(MOTORS[0],values=(90,70,80,30,20,10)); a=audit([r,self.row(MOTORS[1],1)]); self.assertEqual(a['motors'][MOTORS[0]]['invalid'],1); self.assertEqual(a['motors'][MOTORS[1]]['valid'],1)
    def test_duplicate(self):
        r=self.row(MOTORS[0]); self.assertEqual(audit([r,r])['issues']['invalid_fixture'],1)
    def test_publish(self):
        r=self.row(MOTORS[0]); r['predictions'][MOTORS[0]]['publish']=True; self.assertEqual(audit([r])['motors'][MOTORS[0]]['invalid'],1)
