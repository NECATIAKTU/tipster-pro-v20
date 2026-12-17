"""League dispersion mixture sensitivity; research only, no production promotion."""
from pathlib import Path
import json
from v20_archive_goal_recovery import FILES,load,prepare,merge,evaluate
from v20_gap_open_json import align_archive,cached_archives
from v20_form_selection_research import aggregate,LINES
from v20_kabul import write

STRENGTHS=(0.,0.25,0.5)
def choose(reports):
    def loss(r):
        vals=[aggregate(r,'development',l) for l in LINES[1:]]
        if any(not x['n'] for x in vals): raise ValueError('missing development sample')
        return sum(x['brier'] for x in vals)/len(vals)
    return min(reports,key=lambda k:(loss(reports[k]),k))

def run(root=Path('.')):
    def read(p): return json.loads((root/p).read_text(encoding='utf8'))
    bank=read('dunya_veri_merkezi/veri_bankasi.json'); base,rows,_=prepare(read('v20_data/history.json'),bank)
    rows,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    for archive in cached_archives(root): rows,_=merge(rows,[align_archive(archive)],bank)
    opts=dict(relaxed=True,league_days=730,team_days=365,venue_normalized=True,disjoint_prior=True,opponent_adjusted=True,league_distribution=True,recency_half_life=60)
    reports={}; coverage=None
    for strength in STRENGTHS:
        c,r=evaluate(rows,set(base),bayes_strength=5,distribution_mix=strength,**opts)
        if coverage is not None and c!=coverage: raise ValueError('coverage changed')
        coverage=c; reports[strength]=r
    selected=choose(reports)
    result=dict(research_only=True,production=False,reused_evaluation_period=True,selected_mix=selected,combined_history=len(rows),coverage=len(coverage),development={k:{l:aggregate(r,'development',l) for l in LINES} for k,r in reports.items()},evaluation={k:{l:aggregate(reports[k],'reused_holdout',l) for l in LINES} for k in sorted({0.,selected,0.5})})
    write(root/'V20_PLAN_21_ALTERNATIVE_REPORT.json',result); return result
if __name__=='__main__': print(run())
