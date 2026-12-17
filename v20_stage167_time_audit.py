"""Read-only temporal audit; alternative window is diagnostic, never published."""
import json
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from v20_global_data_hub import build
from v20_stage165_name_repair import repair,pairs
from v20_motor_bank_adapter import MotorBankAdapter
from v20_all_owner_bridge import deliver
ROOT=Path(__file__).parent/'v20_data'
def main():
    raw=json.loads((ROOT/'history.json').read_text()); times=Counter()
    for r in raw:
        s=r['tarih']
        try:
            t=datetime.fromisoformat(s)
            if len(s)==10: times['date_only']+=1
            elif t.tzinfo is None: times['naive']+=1
            else:
                times['aware']+=1
                times['utc_day_shift']+=int(t.date()!=t.astimezone(timezone.utc).date())
        except (ValueError,TypeError): times['invalid']+=1
    rows,_=repair(build('2026-12-14')['records']); bank=MotorBankAdapter(rows)
    failed=json.loads((ROOT/'stage166_format_replay.json').read_text())['details']; counts=Counter(); details=[]
    for r in failed:
        if r['status']=='CALCULATED': continue
        l,h,a,d=r['league'],r['home'],r['away'],r['date']
        f=dict(lig=l,ev=pairs.get(h,h) if l=='por.1' else h,dep=pairs.get(a,a) if l=='por.1' else a,tarih=d+'T00:00:00+00:00')
        x=deliver(bank,r['motor'],f,d,180); y=deliver(bank,r['motor'],f,d,365)
        assert x['status']=='INSUFFICIENT'
        counts[y['status']]+=1
        details.append(dict(motor=r['motor'],league=l,date=d,home=h,away=a,history180=x['history'],history365=y['history'],status365=y['status']))
    report=dict(production=False,publish=False,raw_timestamp_counts=dict(times),baseline_remaining=len(details),diagnostic_365=dict(counts),details=details)
    (ROOT/'stage167_time_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)); print({k:v for k,v in report.items() if k!='details'})
if __name__=='__main__': main()
