"""Offline format replay; original records and source provenance remain untouched."""
import json
from pathlib import Path
from collections import Counter
from v20_format_adapter import normalize
from v20_global_data_hub import build
from v20_stage165_name_repair import repair,pairs
from v20_motor_bank_adapter import MotorBankAdapter
from v20_all_owner_bridge import deliver
ROOT=Path(__file__).parent/'v20_data'
CUTOFF='2026-12-14'
def main():
    rows,_=repair(build(CUTOFF)['records']); checked=[]; rejected=[]
    for r in rows:
        a,b=normalize([r],r['league'],CUTOFF)
        if b: rejected.extend(b)
        else:
            assert all(r[k]==v for k,v in a[0].items())
            checked.append(r)
    assert not rejected, 'Existing valid records must not be lost'
    old=MotorBankAdapter(rows); new=MotorBankAdapter(checked)
    failed=json.loads((ROOT/'stage165_failed_name_audit.json').read_text())['rows']; counts=Counter(); details=[]
    for r in failed:
        l,h,a,d=r['league'],r['home'],r['away'],r['date']
        f=dict(lig=l,ev=pairs.get(h,h) if l=='por.1' else h,dep=pairs.get(a,a) if l=='por.1' else a,tarih=d+'T00:00:00+00:00')
        x=deliver(old,r['motor'],f,d); y=deliver(new,r['motor'],f,d)
        assert x==y
        counts[y['status']]+=1
        details.append(dict(r,status=y['status']))
    sources={}
    for p in [ROOT/'history.json',*sorted(ROOT.glob('open*.json'))]:
        raw=json.loads(p.read_text()); raw=raw if isinstance(raw,list) else raw.get('records',[])
        c=Counter()
        for r in raw:
            if 'lig' in r:
                r=dict(league=r['lig'],home=r['ev'],away=r['dep'],home_goals=r['ev_gol'],away_goals=r['dep_gol'],match_date=r['tarih'][:10])
            a,b=normalize([r],r['league'],CUTOFF)
            c['accepted' if a else b[0]['reason']]+=1
        sources[p.name]=dict(c)
    report=dict(production=False,cutoff=CUTOFF,bank_rows=len(rows),preserved=len(checked),format_recovered=0,counts=dict(counts),sources=sources,details=details)
    (ROOT/'stage166_format_replay.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print({k:v for k,v in report.items() if k!='details'})
if __name__=='__main__': main()
