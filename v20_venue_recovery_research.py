"""Matched research-only comparison of venue-normalized sparse team priors."""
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
    for archive in cached_archives(root):
        rows,_=merge(rows,[align_archive(archive)],bank)
    targets=set(base)
    opts=dict(relaxed=True,league_days=730,team_days=365)
    a,ar=evaluate(rows,targets,**opts)
    b,br=evaluate(rows,targets,venue_normalized=True,**opts)
    if a!=b: raise ValueError('coverage changed')
    report=dict(research_only=True,production=False,targets=len(targets),combined_history=len(rows),coverage=len(a),remaining=len(targets-a),baseline=ar,venue_normalized=br)
    write(root/'V20_PLAN_11_VENUE_REPORT.json',report)
    return report
if __name__=='__main__':
    r=run(); print({k:v for k,v in r.items() if k not in ('baseline','venue_normalized')})
    for name in ('baseline','venue_normalized'):
        m=r[name]['metrics']; print(name, {k:v['2.5'] for k,v in m.items() if k.startswith('reused_holdout')})
