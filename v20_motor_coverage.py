"""Read-only per-motor league coverage; never gates production."""
from collections import Counter
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent

def audit(assignments, mirror, registry, lab_history):
    lab=Counter(r['lig'] for r in lab_history)
    leagues={r['kod']:r for r in registry}
    rows=[]
    for motor,countries in assignments.items():
        for country in countries:
            codes=sorted(c for c in set(leagues)|set(lab) if c.split('.')[0]==country)
            details=[dict(code=c,central_history=leagues.get(c,{}).get('gecmis',0),lab_history=lab[c],mapped_sources=leagues.get(c,{}).get('dvm_kaynak_sayisi',0)) for c in codes]
            central=sum(x['central_history'] for x in details); local=sum(x['lab_history'] for x in details)
            rows.append(dict(motor=motor,country=country,leagues=details,central_history=central,lab_history=local,status='CATALOG_MISSING' if not codes else 'BOTH_HISTORY_MISSING' if not central and not local else 'CENTRAL_HISTORY_MISSING' if not central else 'LAB_HISTORY_MISSING' if not local else 'HISTORY_PRESENT',live_verified=False))
    return dict(production=False,assignment_consistent=assignments==mirror,rows=rows)

def run(root=ROOT):
    def read(p): return json.loads((root/p).read_text(encoding='utf-8'))
    return audit(read('motor_ulke_dagilimi.json'),read('mersin_lab/motor_ulke_dagilimi.json'),read('v20_data/league_stage4.json')['leagues'],read('mersin_lab/mersin_kalici_arsiv.json')['maclar'])

if __name__=='__main__': print(json.dumps(run(),ensure_ascii=False,indent=2))
