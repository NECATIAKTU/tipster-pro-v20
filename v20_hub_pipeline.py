"""Research-only orchestration; explicit approvals, no production writes."""
import json
from pathlib import Path
from v20_global_data_hub import bank
from v20_europe_source_scope import collect
from v20_hub_verified_import import integrate
from motor_ulke_filtresi import DAGILIM

def run(base, gaps, cutoff, approvals, fetch=None):
    result=collect(gaps,cutoff,**({'fetch':fetch} if fetch is not None else {}))
    rows,feed,audit=integrate(base,result['results'],gaps,approvals,cutoff)
    return dict(records=rows,audit=audit,source_results=result['results'],owner_counts={m:sum(len(feed.get(m,l,cutoff)) for owner,l in feed.index if owner==m) for m in DAGILIM},production=False,research_only=True)

def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--cutoff',required=True); p.add_argument('--approvals',required=True); a=p.parse_args()
    raw=json.loads(Path(a.approvals).read_text()); approvals={}
    for r in raw:
        k=(r['league'],r['url'])
        if k in approvals: raise ValueError('duplicate approval')
        approvals[k]=r['aliases']
    base,_=bank(); gaps=json.loads((Path(__file__).parent/'v20_data/stage155_motor_league_gaps.json').read_text())
    print(json.dumps(run(base,gaps,a.cutoff,approvals),ensure_ascii=False))
if __name__=='__main__': main()
