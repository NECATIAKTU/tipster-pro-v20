"""Read-only coverage of actual local banks; not live availability or authorization."""
from collections import Counter
from pathlib import Path
import json
from motor_ulke_filtresi import ulke_kodu
ROOT=Path(__file__).resolve().parent
MIX=('MERSIN','CHAOS X')

def audit(assignments, mirror, registry, central, lab):
    owners={}
    for motor,countries in assignments.items():
        for country in countries:
            owners.setdefault(country,set()).add(motor)
    def counts(rows):
        return Counter(r['lig'].strip().lower() for r in rows if isinstance(r,dict) and ulke_kodu(r.get('lig')))
    c,l=counts(central),counts(lab)
    catalog={r['kod'] for r in registry}
    rows=[]
    for code in sorted(catalog|set(c)|set(l)):
        names=owners.get(ulke_kodu(code),set())
        owner=next(iter(names)) if len(names)==1 else None
        rows.append(dict(league=code,owner=owner,allowed=[owner,*MIX] if owner else [],central_records=c[code],lab_records=l[code],catalog=code in catalog,live_verified=False))
    assigned=[r for r in rows if r['owner']]
    return dict(production=False,live_verified=False,mirror_consistent=assignments==mirror,assigned_countries=len(owners),conflicts={k:sorted(v) for k,v in owners.items() if len(v)>1},countries_without_history=sorted(k for k in owners if not any(ulke_kodu(r['league'])==k and (r['central_records'] or r['lab_records']) for r in rows)),summary=dict(assigned_leagues=len(assigned),with_local_history=sum(bool(r['central_records'] or r['lab_records']) for r in assigned),without_local_history=sum(not(r['central_records'] or r['lab_records']) for r in assigned),outside_scope=len(rows)-len(assigned)),rows=rows)

def run(root=ROOT):
    def read(p): return json.loads((root/p).read_text(encoding='utf-8'))
    return audit(read('motor_ulke_dagilimi.json'),read('mersin_lab/motor_ulke_dagilimi.json'),read('v20_data/league_stage4.json')['leagues'],read('v20_data/history.json'),read('mersin_lab/mersin_kalici_arsiv.json')['maclar'])

if __name__=='__main__': print(json.dumps(run(),ensure_ascii=False,indent=2))
