"""Choose recency on earlier matches only; retrospective research, not promotion."""
from datetime import date
from pathlib import Path
import json
from v20_archive_goal_recovery import FILES,load,prepare,merge,evaluate
from v20_gap_open_json import align_archive,cached_archives
from v20_kabul import write

LINES=('1.5','2.5','3.5','4.5','5.5','6.5')
def aggregate(report,phase,line):
    rows=[v[line] for k,v in report['metrics'].items() if k.startswith(phase+'_')]
    n=sum(x['n'] for x in rows)
    return dict(n=n,brier=sum(x['n']*x['brier'] for x in rows)/n if n else None,qualified=sum(x['qualified'] for x in rows),correct=sum(x['correct'] for x in rows))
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
    opts=dict(relaxed=True,league_days=730,team_days=365,venue_normalized=True,disjoint_prior=True,opponent_adjusted=True,league_distribution=True)
    reports={}; coverage=None
    for days in (30,60,120):
        c,r=evaluate(rows,set(base),recency_half_life=days,**opts)
        if coverage is not None and c!=coverage: raise ValueError('coverage changed')
        coverage=c; reports[days]=r
    selected=choose(reports)
    result=dict(research_only=True,production=False,reused_evaluation_period=True,selection_before='2026-09-06',selected_days=selected,combined_history=len(rows),coverage=len(coverage),development={d:{l:aggregate(r,'development',l) for l in LINES} for d,r in reports.items()},evaluation={d:{l:aggregate(reports[d],'reused_holdout',l) for l in LINES} for d in sorted({60,selected})})
    write(root/'V20_PLAN_16_FORM_SELECTION_REPORT.json',result); return result
if __name__=='__main__': print(run())
