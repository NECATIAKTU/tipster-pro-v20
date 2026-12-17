"""Research only: cap positive deviations in team rates, never actual outcomes."""
from pathlib import Path
import json
from v20_archive_goal_recovery import FILES,load,prepare,merge,evaluate
from v20_gap_open_json import align_archive,cached_archives
from v20_form_selection_research import aggregate,LINES
from v20_kabul import write

def run(root=Path('.')):
    def read(p): return json.loads((root/p).read_text(encoding='utf8'))
    bank=read('dunya_veri_merkezi/veri_bankasi.json'); base,rows,_=prepare(read('v20_data/history.json'),bank)
    rows,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    for archive in cached_archives(root): rows,_=merge(rows,[align_archive(archive)],bank)
    opts=dict(relaxed=True,league_days=730,team_days=365,venue_normalized=True,disjoint_prior=True,opponent_adjusted=True,league_distribution=True,recency_half_life=60)
    reports={}; coverage=None
    for name,cap in [('baseline',None),('cap_2_5',2.5)]:
        c,r=evaluate(rows,set(base),robust_excess=cap,**opts)
        if coverage is not None and c!=coverage: raise ValueError('coverage changed')
        coverage=c; reports[name]={l:aggregate(r,'reused_holdout',l) for l in LINES}
    result=dict(research_only=True,production=False,reused_evaluation_period=True,combined_history=len(rows),coverage=len(coverage),models=reports)
    write(root/'V20_PLAN_17_OUTLIER_REPORT.json',result); return result
if __name__=='__main__': print(run())
