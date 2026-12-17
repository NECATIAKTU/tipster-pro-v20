"""Offline MLS fixture identity reconciliation; never imports target scores."""
import json
from datetime import datetime, timezone
from pathlib import Path
from v20_global_data_hub import build
from v20_stage165_name_repair import repair
from v20_motor_bank_adapter import MotorBankAdapter
from v20_all_owner_bridge import deliver
from v20_kabul import norm
# Source schedule supplied in conversation, Eastern Standard Time.
EVENTS=[('76609958','2026-11-28T20:30:00-05:00'),('76609144','2026-11-28T22:45:00-05:00'),('77287410','2026-12-02T19:00:00-05:00'),('77285580','2026-12-02T22:00:00-05:00'),('76760648','2026-12-06T12:00:00-05:00'),('76760654','2026-12-06T15:30:00-05:00'),('76760650','2026-12-05T19:30:00-05:00'),('76760652','2026-12-06T18:30:00-05:00'),('76760658','2026-12-12T21:00:00-05:00')]
def main():
 root=Path(__file__).parent/'v20_data'; targets=[r for r in json.loads((root/'stage167_depth_replay.json').read_text())['details'] if r['league']=='usa.1']; assert len(targets)==len(EVENTS)==9
 bank=MotorBankAdapter(repair(build('2026-12-14')['records'])[0]); out=[]
 for r,(eid,stamp) in zip(targets,EVENTS):
  t=datetime.fromisoformat(stamp); u=t.astimezone(timezone.utc); d=u.date().isoformat(); assert d==r['date']
  f=dict(lig='usa.1',ev=r['home'],dep=r['away'],tarih=u.isoformat()); rows=bank.get('ODIN X','usa.1',d,365)
  counts=[sum(norm(n) in (norm(x['ev']),norm(x['dep'])) for x in rows) for n in (f['ev'],f['dep'])]
  result=deliver(bank,'ODIN X',f,d,365)
  out.append(dict(source_id=eid,source_eastern_date=t.date().isoformat(),utc=u.isoformat(),home=f['ev'],away=f['dep'],phase='playoffs',history=len(rows),team_history=counts,status=result['status']))
 assert len({r['source_id'] for r in out})==9
 report=dict(production=False,publish=False,source='schedule supplied in conversation; not independently refetched',details=out)
 (root/'stage167_odin_dates.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)); print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__': main()
