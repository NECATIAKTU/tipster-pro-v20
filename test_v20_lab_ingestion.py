import unittest
from copy import deepcopy
from datetime import date
from mersin_lab.gecmis_veri import ayikla

def event(i='1'):
    status={'type':{'name':'STATUS_FINAL','completed':True}}
    t='2026-01-01T14:00:00Z'
    teams=[{'homeAway':role,'team':{'id':str(j),'displayName':name},'score':'2'} for j,role,name in [(10,'home','A'),(20,'away','B')]]
    return dict(id=i,date=t,status=status,competitions=[dict(id=i,date=t,status=deepcopy(status),competitors=teams)])
def payload(*events): return {'leagues':[{'slug':'ger.3'}],'events':list(events)}
class Ingestion(unittest.TestCase):
    def test_final(self): self.assertEqual(len(ayikla(payload(event()),'ger.3',date(2026,1,1))),1)
    def test_full_time(self):
        e=event(); e['status']['type']['name']='STATUS_FULL_TIME'; self.assertEqual(len(ayikla(payload(e),'ger.3')),1)
    def test_wrong_league(self):
        with self.assertRaises(ValueError): ayikla(payload(event()),'ger.2')
    def test_bad_event_isolation(self):
        bad=event('2'); bad['competitions'][0]['competitors'][0]['score']=-1; errors=[]
        self.assertEqual([r['id'] for r in ayikla(payload(bad,event()),'ger.3',hatalar=errors)],['1']); self.assertEqual(len(errors),1)
    def test_duplicates(self): self.assertEqual([r['id'] for r in ayikla(payload(event(),event(),event('2')),'ger.3')],['2'])
    def test_same_team(self):
        e=event(); e['competitions'][0]['competitors'][1]['team']['id']='10'; self.assertEqual(ayikla(payload(e),'ger.3'),[])
    def test_wrong_date(self): self.assertEqual(ayikla(payload(event()),'ger.3',date(2026,2,1)),[])
    def test_incomplete(self):
        e=event(); e['status']['type']['completed']=False; self.assertEqual(ayikla(payload(e),'ger.3'),[])
    def test_truncated(self):
        with self.assertRaises(ValueError): ayikla(payload(*[event(str(i)) for i in range(500)]),'ger.3')
