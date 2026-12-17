"""Unified read-only research for the three target leagues; no production writes."""
from pathlib import Path
from collections import Counter
from datetime import date
import json
from v20_open_europe_offline import load
import v20_bundesliga2_research as de
import v20_premier_extended_research as en1
import v20_championship_extended_research as en2

ROOT=Path(__file__).resolve().parent/'v20_data'
SOURCES={'eng.1':('open_premier_extended_stage7.json',en1), 'eng.2':('open_championship_extended_stage7.json',en2), 'ger.2':('open_bundesliga2_stage7.json',de)}

def audit(root=ROOT):
    root=Path(root)
    counts={str(d):Counter() for d in (365,730,1095)}
    source_keys=set(); fixture_keys=set(); rows=[]; leagues={}; half=0
    for league,(filename,adapter) in SOURCES.items():
        bank=load(root/filename)
        for r in bank['records']:
            k=(r['league'],r['match_date'],r['home'].casefold(),r['away'].casefold())
            if r['league']!=league or k in source_keys or r.get('research_eligible') is not True:
                raise ValueError('invalid or overlapping league bank')
            source_keys.add(k); half+=r['half_time'] is not None
        result=adapter.audit(root)
        leagues[league]={'records':bank['count'],'fixtures':result['fixture_count'],'counts':result['counts']}
        for row in result['rows']:
            if row['id'] in fixture_keys or row['publish'] is not False or row['locked'] is not False:
                raise ValueError('duplicate or unsafe fixture')
            fixture_keys.add(row['id']); rows.append(dict(row,league=league))
            for d,w in row['windows'].items():counts[d][w['status']]+=1
    return dict(production=False,locked=False,source_records=len(source_keys),half_time_records=half,fixture_count=len(rows),leagues=leagues,counts={d:dict(c) for d,c in counts.items()},rows=rows)

if __name__=='__main__':
    r=audit(); (ROOT/'stage7_target_league_research.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8'); print({k:v for k,v in r.items() if k!='rows'})
