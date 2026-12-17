"""Research only: extend league prior, never team form or production eligibility."""
import json
from pathlib import Path
from collections import Counter
from v20_archive_goal_recovery import FILES,load,prepare,merge,evaluate
from v20_gap_open_json import align_archive
from v20_kabul import write

def run(root=Path('.')):
    def read(p): return json.loads((root/p).read_text(encoding='utf8'))
    bank=read('dunya_veri_merkezi/veri_bankasi.json')
    base,rows,_=prepare(read('v20_data/history.json'),bank)
    rows,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    rows,_=merge(rows,[align_archive(read('v20_data/open_brazil_partial_stage10.json'))],bank)
    targets=set(base)
    before,br=evaluate(rows,targets,relaxed=True,league_days=365)
    after,ar=evaluate(rows,targets,relaxed=True,league_days=365,team_days=365)
    report=dict(research_only=True,production=False,targets=len(targets),before=br,after=ar,gained=len(after-before),lost=len(before-after),remaining=len(targets-after),gained_leagues=dict(Counter(r[1] for r in after-before)))
    write(root/'V20_PLAN_10_EXTENDED_TEAM_REPORT.json',report)
    return report
if __name__=='__main__':
    r=run(); print({k:v for k,v in r.items() if k not in ('before','after')}); print(r['after']['metrics'].get('reused_holdout_extended_team'))
