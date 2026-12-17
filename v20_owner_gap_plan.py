"""Explicit source inventory for missing leagues; no live publication."""
from v20_motor_league_gaps import main as gaps
# Public catalogue entries, not a claim that files were downloaded.
CATALOGUE={'nor.2':('norway','2025_no2'),'pol.1':('poland','2024-25_pl1'),'pol.2':('poland','2024-25_pl2'),'por.2':('portugal','2024-25_pt2'),'rou.1':('romania','2024-25_ro1'),'hun.1':('hungary','2024-25_hu1')}
def plan(report):
    rows=[]
    for motor, leagues in report['motors'].items():
        for r in leagues:
            if r['status']=='present': continue
            entry=CATALOGUE.get(r['league'])
            rows.append(dict(motor=motor,league=r['league'],status=r['status'],catalogue=list(entry) if entry else None,downloaded=False,production=False))
    return rows
if __name__=='__main__':
    import json
    print(json.dumps(plan(gaps()),ensure_ascii=False,indent=2))
