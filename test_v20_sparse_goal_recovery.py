import unittest
from datetime import date,timedelta
from v20_sparse_goal_recovery import prepare,evaluate

class RecoveryTest(unittest.TestCase):
    def test_open_date_only_no_restricted_or_blocked(self):
        def row(source,home):
            return dict(lig_kodu='eng.1',ev_sahibi=home,deplasman='B',tarih='2025-01-01',ev_gol=2,dep_gol=1,durum='FINISHED',kaynak=source)
        bank=dict(gecmis={'a':row('OpenFootball','A'),'b':row('Football-Data','C'),'c':row('OpenFootball','D')},fikstur={},karantina={'c':{}})
        base,rows,counts=prepare([],bank)
        self.assertEqual(len(rows),1); self.assertEqual(counts['open_date_added'],1)
    def test_same_day_not_used_and_coverage(self):
        d=date(2025,1,1)
        rows=[(d+timedelta(days=i),'eng.1','a' if i%2==0 else 'b','b' if i%2==0 else 'a',2,1) for i in range(30)]
        target=(d+timedelta(days=30),'eng.1','a','b',4,0)
        a,_=evaluate(rows+[target],{target},relaxed=True)
        self.assertEqual(a,{target})
        same=[(d,'eng.1',str(i),str(i+1),2,1) for i in range(31)]
        a,_=evaluate(same,set(same),relaxed=True)
        self.assertFalse(a)
    def test_no_cross_league(self):
        d=date(2025,1,1); rows=[(d+timedelta(days=i),'eng.1','a','b',2,1) for i in range(40)]
        target=(d+timedelta(days=41),'eng.2','a','b',4,0)
        a,_=evaluate(rows+[target],{target},relaxed=True); self.assertFalse(a)
if __name__=='__main__': unittest.main()
