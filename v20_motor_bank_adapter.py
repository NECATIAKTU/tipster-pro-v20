"""Owner-scoped date-precision research adapter; no live publication."""
from datetime import date,timedelta
from collections import Counter
from motor_ulke_filtresi import DAGILIM,sahip
from v20_global_data_hub import build
from v20_owner_bank_feed import OwnerFeed
from v20_global_bank_support import inventory
import json
from pathlib import Path

class MotorBankAdapter:
    def __init__(self, rows):
        self.feed=OwnerFeed(rows)
    def get(self,motor,league,cutoff,days=365):
        rows=self.feed.get(motor,league,cutoff,days)
        return [dict(r,precision='date',research_only=True) for r in rows]
    def dispatch(self,motor,league,cutoff,consumer,days=365):
        return consumer(self.get(motor,league,cutoff,days))

def compare(cutoff):
    root=Path(__file__).parent/'v20_data'
    history=json.loads((root/'history.json').read_text())
    base,_=inventory(history,[],{})
    hub=build(cutoff)['records']
    old,new=MotorBankAdapter(base),MotorBankAdapter(hub)
    result={}
    for m in DAGILIM:
        leagues={l for owner,l in set(old.feed.index)|set(new.feed.index) if owner==m}
        result[m]={str(d):dict(before=sum(len(old.get(m,l,cutoff,d)) for l in leagues),after=sum(len(new.get(m,l,cutoff,d)) for l in leagues)) for d in (90,150,180,365)}
    return dict(cutoff=cutoff,motors=result,production=False,precision='date',note='Research consumer comparison, not production runner or prediction test')
if __name__=='__main__':
    print(json.dumps(compare('2026-12-14'),indent=2))
