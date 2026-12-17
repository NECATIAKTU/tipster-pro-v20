"""Research only: discounted two-season league prior; keep team window fixed."""
import json
from pathlib import Path
from collections import Counter, defaultdict
from datetime import timedelta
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
    before,br=evaluate(rows,targets,relaxed=True,league_days=365,team_days=365)
    after,ar=evaluate(rows,targets,relaxed=True,league_days=730,team_days=365)
    report=dict(research_only=True,production=False,targets=len(targets),before=br,after=ar,gained=len(after-before),lost=len(before-after),remaining=len(targets-after),gained_leagues=dict(Counter(r[1] for r in after-before)))
    league_dates=defaultdict(list); team_dates=defaultdict(list)
    for d,l,h,a,*_ in rows:
        league_dates[l].append(d)
        team_dates[l,h].append(d); team_dates[l,a].append(d)
    gaps={}
    for d,l,h,a,*_ in sorted(targets-after):
        def n(ds,days): return sum(d-timedelta(days=days)<=t<d for t in ds)
        nl=n(league_dates[l],730); nh=n(team_dates[l,h],365); na=n(team_dates[l,a],365)
        reason='league_history' if nl<30 else 'team_history'
        g=gaps.setdefault(l,{'total':0,'league_history':0,'team_history':0,'zero_league_history':0})
        g['total']+=1; g[reason]+=1; g['zero_league_history']+=nl==0
    report['remaining_by_league']=gaps
    write(root/'V20_PLAN_10_LONG_LEAGUE_REPORT.json',report)
    return report
if __name__=='__main__':
    r=run(); print({k:v for k,v in r.items() if k not in ('before','after')}); print(r['after']['metrics'].get('reused_holdout_extended_team'))
