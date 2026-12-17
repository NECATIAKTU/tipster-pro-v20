"""Read-only source review: no automatic approvals or production writes."""
import json
from pathlib import Path
from v20_hub_pipeline import run
from v20_global_data_hub import bank

def review(base,gaps,cutoff,fetch=None):
    result=run(base,gaps,cutoff,{},fetch)
    known={}
    for r in base:
        known.setdefault(r['league'],set()).update((r['home'].casefold(),r['away'].casefold()))
    sources=[]
    for s in result['source_results']:
        names=sorted({r[k] for r in s['records'] for k in ('home','away')})
        sources.append(dict(league=s['league'],url=s['url'],status=s['status'],matches=len(s['records']),teams=[dict(source=n,exact_existing=n.casefold() in known.get(s['league'],set())) for n in names],error=s.get('error')))
    return dict(sources=sources,approval_template=[dict(league=s['league'],url=s['url'],aliases={}) for s in sources if s['status']=='downloaded'],audit=result['audit'],production=False,research_only=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--cutoff',required=True); a=p.parse_args()
    base,_=bank(); gaps=json.loads((Path(__file__).parent/'v20_data/stage155_motor_league_gaps.json').read_text())
    print(json.dumps(review(base,gaps,a.cutoff),ensure_ascii=False,indent=2))
