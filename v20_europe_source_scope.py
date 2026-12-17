"""Explicit European source candidates, research only; no automatic publication."""
from v20_gap_fetch import parse, download
from motor_ulke_filtresi import sahip
# Entries documented in the public European index; older seasons remain historical.
SOURCES={
 'por.1':('portugal','2025-26_pt1','2026-27_pt1'),
 'por.2':('portugal','2024-25_pt2'),
 'ned.1':('netherlands','2025-26_nl1','2026-27_nl1'),
 'ned.2':('netherlands','2024-25_nl2'),
 'gre.1':('greece','2025-26_gr1'),
 'sco.1':('scotland','2025-26_sco1'),
 'nor.1':('norway','2025_no1'),
 'nor.2':('norway','2025_no2'),
 'pol.1':('poland','2024-25_pl1'),
 'pol.2':('poland','2024-25_pl2'),
 'rou.1':('romania','2024-25_ro1'),
 'hun.1':('hungary','2024-25_hu1'),
 'fra.1':('france','2025-26_fr1','2026-27_fr1'),
 'fra.2':('france','2025-26_fr2'),
}
def plan(report):
    out=[]
    for motor, rows in report['motors'].items():
        for row in rows:
            league=row['league']
            if row['status'] not in ('missing','stale') or league not in SOURCES or sahip(league)!=motor: continue
            country,*stems=SOURCES[league]
            for stem in stems:
                out.append(dict(motor=motor,league=league,url=f'https://openfootball.github.io/europe/{country}/{stem}.json',status='candidate',production=False))
    return out

def collect(report, cutoff, fetch=download):
    out=[]
    for item in plan(report):
        try:
            rows=parse(fetch(item['url']),item['league'],cutoff)
            out.append(dict(item, status='downloaded' if rows else 'empty', records=rows))
        except Exception as exc:
            out.append(dict(item,status='failed',records=[],error=str(exc)))
    return dict(results=out,research_only=True,production=False)
