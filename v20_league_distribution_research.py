"""Research-only paired comparison; no production promotion."""
import json
from pathlib import Path
from v20_archive_goal_recovery import FILES,load,prepare,merge,evaluate
from v20_gap_open_json import align_archive,cached_archives
from v20_kabul import write

def run(root=Path('.')):
    def read(p): return json.loads((root/p).read_text(encoding='utf8'))
    bank=read('dunya_veri_merkezi/veri_bankasi.json')
    base,rows,_=prepare(read('v20_data/history.json'),bank)
    rows,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    for archive in cached_archives(root): rows,_=merge(rows,[align_archive(archive)],bank)
    opts=dict(relaxed=True,league_days=730,team_days=365,venue_normalized=True)
    a,ar=evaluate(rows,set(base),disjoint_prior=True,recency_half_life=60,opponent_adjusted=True,**opts)
    b,br=evaluate(rows,set(base),disjoint_prior=True,recency_half_life=60,opponent_adjusted=True,league_distribution=True,**opts)
    if a!=b: raise ValueError('coverage changed')
    report=dict(research_only=True,production=False,reused_evaluation_period=True,targets=len(base),combined_history=len(rows),coverage=len(a),baseline=ar,league_distribution=br,half_life_days=60)
    write(root/'V20_PLAN_15_LEAGUE_DISTRIBUTION_REPORT.json',report)
    return report
if __name__=='__main__':
    r=run()
    for name in ('baseline','league_distribution'):
        m=r[name]['metrics']; print(name, {line: [sum(v[line]['qualified'] for k,v in m.items() if k.startswith('reused_holdout')),sum(v[line]['correct'] for k,v in m.items() if k.startswith('reused_holdout'))] for line in ('1.5','2.5','3.5','4.5','5.5','6.5')})
    print(r['coverage'],r['combined_history'])
