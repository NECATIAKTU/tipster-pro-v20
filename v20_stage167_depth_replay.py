"""Offline sensitivity audit; no production changes or publication."""
import json
from collections import Counter
from datetime import date,timedelta
from motor_ulke_filtresi import sahip
from pathlib import Path
from v20_global_data_hub import build
from v20_stage165_name_repair import repair,pairs
from v20_motor_bank_adapter import MotorBankAdapter
from v20_all_owner_bridge import deliver
ROOT=Path(__file__).parent/'v20_data'
class ResearchBank(MotorBankAdapter):
    def get(self,motor,league,cutoff,days=365):
        if days<=365: return super().get(motor,league,cutoff,days)
        if sahip(league)!=motor or days not in (540,730,1095): raise ValueError('scope')
        end=date.fromisoformat(cutoff); start=end-timedelta(days=days)
        return [dict(lig=league,match_date=str(d),ev=h,dep=a,ev_gol=x,dep_gol=y,precision='date',research_only=True) for (d,h,a),(x,y) in sorted(self.feed.index.get((motor,league),{}).items()) if start<=d<end]
def main():
    bank=ResearchBank(repair(build('2026-12-14')['records'])[0]); details=[]; counts={str(w):Counter() for w in (365,540,730,1095)}
    for r in json.loads((ROOT/'stage167_time_audit.json').read_text())['details']:
        if r['status365']=='CALCULATED': continue
        l,h,a,d=(r[k] for k in ('league','home','away','date'))
        f=dict(lig=l,ev=pairs.get(h,h) if l=='por.1' else h,dep=pairs.get(a,a) if l=='por.1' else a,tarih=d+'T00:00:00+00:00')
        results={}
        for w in counts:
            x=deliver(bank,r['motor'],f,d,int(w)); counts[w][x['status']]+=1; results[w]=dict(status=x['status'],history=x['history'])
        assert results['365']['status']=='INSUFFICIENT'
        details.append(dict(r,windows=results))
    report=dict(production=False,publish=False,counts=counts,details=details)
    (ROOT/'stage167_depth_replay.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)); print(counts)
if __name__=='__main__': main()
