import unittest
from datetime import datetime,timezone,timedelta
from v20_power_archive import archive_coupon
class PowerArchive(unittest.TestCase):
    def test_freeze_and_settle(self):
        t=datetime(2026,12,15,12,tzinfo=timezone.utc)
        r=dict(engine='A',id='1',choice='2.5 UST',locked_at=t.isoformat(),kickoff=(t+timedelta(hours=1)).isoformat())
        c=dict(coupon_id='POWER_X:2026-12-15',created_at=t.isoformat(),expected_engines=['A'],items=[r]); a={}; l={'A|1':r}
        self.assertEqual(archive_coupon(a,c,l,{},t)['results'][0]['state'],'BEKLIYOR')
        end=t+timedelta(hours=3); v={'1':dict(status='FINISHED',verified_at=end.isoformat(),score=[2,1])}
        self.assertEqual(archive_coupon(a,dict(c,items=[]),l,v,end)['results'][0]['state'],'DOGRU')
        v['1']['score']=[1,0]
        self.assertEqual(archive_coupon(a,c,l,v,end)['results'][0]['state'],'YANLIS')
    def test_bad_lock(self):
        t=datetime(2026,12,15,12,tzinfo=timezone.utc); c=dict(coupon_id='POWER_X:2026-12-15',created_at=t.isoformat(),expected_engines=['A'],items=[dict(engine='A',id='1')]); a={}
        with self.assertRaises(ValueError): archive_coupon(a,c,{}, {},t)
        self.assertEqual(a,{})
