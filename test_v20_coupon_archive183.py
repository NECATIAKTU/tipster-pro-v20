import copy,json,tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from v20_kabul import lock
from v20_coupon_archive183 import initial,advance,update,validate_state,FILE
from v20_security import verify_workflows, ROOT

T=datetime(2026,12,14,8,tzinfo=timezone.utc)
def add(ledger,engine,mid,delta=5,confidence=75,t=T):
    return lock(ledger,engine,mid,(t+timedelta(hours=delta)).isoformat(),
                {'1.5':90,'2.5':confidence,'3.5':55,'4.5':32,'5.5':13,'6.5':5},t)

def save(p,data):p.write_text(json.dumps(data))
def prepare(p):
    save(p/FILE,initial())
    for n in ('banko171','power172','foryou173','locks'):save(p/(n+'.json'),{})

class CouponArchive183(unittest.TestCase):
    def test_empty_never_freezes(self):
        a,r=advance(initial(),{},T)
        self.assertEqual(a,initial())
        self.assertTrue(all(v['status']=='no_eligible_locks' for v in r.values()))
    def test_rank_and_frozen_coupon(self):
        l={};add(l,'PUSULA X','a',confidence=71);add(l,'PUSULA X','b',confidence=88);add(l,'PUSULA X','c',confidence=82)
        a,_=advance(initial(),l,T)
        self.assertEqual([r['id'] for r in a['archives']['banko']['2026-12-14']['rows']],['b','c'])
        self.assertEqual([r['id'] for r in a['archives']['power']['2026-12-14']['rows']],['b'])
        add(l,'PUSULA X','d',confidence=89,t=T+timedelta(minutes=10))
        b,r=advance(a,l,T+timedelta(minutes=10))
        self.assertEqual(a,b);self.assertTrue(all(x['status']=='already_saved' for x in r.values()))
        self.assertNotIn('d',[r['id'] for r in a['archives']['power']['2026-12-14']['rows']])
    def test_power_avoids_duplicate_match_and_fills_alternative(self):
        l={};add(l,'PUSULA X','a',confidence=80);add(l,'ATLAS X','a',confidence=83);add(l,'PUSULA X','b',confidence=71)
        a,_=advance(initial(),l,T);r=a['archives']['power']['2026-12-14']['rows']
        self.assertEqual({x['id'] for x in r},{'a','b'});self.assertEqual(len({x['engine'] for x in r}),2)
    def test_same_id_different_kickoff_quarantined(self):
        l={};add(l,'PUSULA X','a',delta=4);add(l,'ATLAS X','a',delta=5)
        a,_=advance(initial(),l,T);self.assertEqual(a,initial())
    def test_different_day_and_week_period(self):
        l={};add(l,'PUSULA X','a');add(l,'PUSULA X','b',delta=29)
        a,_=advance(initial(),l,T);n=T+timedelta(days=1)
        b,_=advance(a,l,n);self.assertIn('2026-12-15',b['archives']['power'])
        self.assertEqual(a['archives']['foryou'],b['archives']['foryou'])
    def test_no_risky_or_unknown_motor_picks(self):
        l={};add(l,'PUSULA X','a',confidence=64);add(l,'unknown','b')
        a,_=advance(initial(),l,T);self.assertEqual(a,initial())
    def test_frozen_conflicting_lock_fails_without_mutation(self):
        l={};add(l,'PUSULA X','a');a,_=advance(initial(),l,T)
        l2={};add(l2,'PUSULA X','a',confidence=78);prior=copy.deepcopy(a)
        with self.assertRaises(ValueError):advance(a,l2,T)
        self.assertEqual(a,prior)
    def test_tampered_coupon_rejected(self):
        l={};add(l,'PUSULA X','a');a,_=advance(initial(),l,T)
        a['archives']['power']['2026-12-14']['rows'][0]['choice']='6.5 UST'
        with self.assertRaises(ValueError):validate_state(a,T)
    def test_dry_run_and_atomic_commit_only_canonical_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);prepare(p);l={};add(l,'PUSULA X','a');save(p/'locks.json',l)
            original={f.name:f.read_bytes() for f in p.glob('*.json')}
            result=update(p,T,False);self.assertTrue(result['would_change']);self.assertFalse(result['committed'])
            self.assertEqual(original,{f.name:f.read_bytes() for f in p.glob('*.json')})
            self.assertTrue(update(p,T,True)['committed']);first=(p/FILE).read_bytes()
            self.assertFalse(update(p,T+timedelta(minutes=2),True)['committed'])
            self.assertEqual(first,(p/FILE).read_bytes())
            self.assertTrue(all((p/k).read_bytes()==v for k,v in original.items() if k!=FILE))
    def test_legacy_coupon_not_shadowed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);prepare(p);l={};r=add(l,'PUSULA X','a');save(p/'locks.json',l)
            save(p/'power172.json',{'2026-12-14':{'rows':[r]}})
            old=(p/'power172.json').read_bytes();result=update(p,T,True)
            self.assertEqual(result['groups']['power']['status'],'legacy_group_preserved')
            self.assertEqual(json.loads((p/FILE).read_bytes())['archives']['power'],{})
            self.assertEqual((p/'power172.json').read_bytes(),old)
    def test_unsafe_or_missing_canonical_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);prepare(p);(p/FILE).unlink()
            with self.assertRaises(ValueError):update(p,T,True)
    def test_new_workflow_pinned(self):
        import shutil
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);shutil.copytree(ROOT/'.github/workflows',p/'.github/workflows');verify_workflows(p)
            wf=p/'.github/workflows/v20-daily-coupon-archive.yml';wf.write_text(wf.read_text()+'\n# tamper')
            with self.assertRaises(RuntimeError):verify_workflows(p)
