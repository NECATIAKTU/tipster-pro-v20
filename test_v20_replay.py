import unittest,json
from datetime import datetime,timezone,timedelta
from v20_replay import past_rows,adapter,report,OUT
from v20_kabul import lock,LINES
from v20_lists import snapshot,settle,performance
class V20Integration(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,12,tzinfo=timezone.utc); self.prob=dict(zip(LINES,[98,85,70,40,20,10])); self.a={}
    def entry(self,engine,mid,h=1):
        return lock(self.a,engine,mid,(self.now+timedelta(hours=h)).isoformat(),self.prob,self.now,[3,1])
    def test_embargo(self):
        t=dict(lig='x',ev='A',dep='B',tarih=self.now.isoformat(),ev_gol=3,dep_gol=2)
        rows=[dict(t,tarih=(self.now-timedelta(hours=h)).isoformat()) for h in (0,1,48,49,24*91)]
        self.assertEqual(len(past_rows(rows,t,90)),1); self.assertIsNone(adapter(t,False)['home_goals'])
    def test_lists_shortage_and_freeze(self):
        self.entry('A','1'); self.entry('B','1'); self.entry('B','2'); archive={}; s=snapshot(archive,self.a,self.now)
        self.assertEqual(len(s['lists']['TOP5']['items']),2); self.assertFalse(s['lists']['TOP5']['complete']); self.assertEqual(len(s['lists']['POWER_X']['items']),2)
        self.entry('C','3'); self.assertEqual(snapshot(archive,self.a,self.now),s); self.assertEqual(len(s['lists']['TOP5']['items']),2)
    def test_power_missing(self):
        self.entry('A','1'); self.entry('B','1'); s=snapshot({},self.a,self.now); self.assertFalse(s['lists']['POWER_X']['complete']); self.assertEqual(s['lists']['POWER_X']['missing_engines'],['B'])
    def test_settlement(self):
        self.entry('A','1'); end=self.now+timedelta(hours=4); v={'1':dict(status='FINISHED',verified_at=end.isoformat(),score=[3,1])}
        self.assertEqual(settle(self.a,v,self.now)[0]['state'],'BEKLIYOR'); r=settle(self.a,v,end); self.assertEqual(r[0]['state'],'DOGRU'); self.assertEqual(performance(r,end)['GUN']['A']['DOGRU'],1)
    def test_bad_result_does_not_stop_other_matches(self):
        self.entry('A','1'); self.entry('B','2'); end=self.now+timedelta(hours=4)
        good=dict(status='FINISHED',verified_at=end.isoformat(),score=[3,1])
        for bad in (True, [], dict(good,verified_at=[]), dict(good,verified_at='invalid'), dict(good,score=None), dict(good,score=[3]), dict(good,score=[True,3]), dict(good,score=[-1,3]), dict(good,score=[3,1,0])):
            with self.subTest(bad=bad):
                rows=settle(self.a,{'1':bad,'2':good},end)
                self.assertEqual([r['state'] for r in rows],['BEKLIYOR','DOGRU'])
                self.assertIsNone(rows[0]['actual'])
                self.assertEqual(performance(rows,end)['GUN']['B']['DOGRU'],1)
    def test_replay_real_data(self):
        rows=json.loads((OUT/'history.json').read_text()); r=report(rows,3); self.assertFalse(r['production']); self.assertEqual(set(r['windows']),{'90','150','180'}); self.assertEqual(r['target_count'],3)
        self.assertEqual(json.loads((OUT/'locks.json').read_text()),{})
if __name__=='__main__': unittest.main()
