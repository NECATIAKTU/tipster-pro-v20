"""Research-only exhaustive gap inventory; no changes to eligibility or predictions."""
import json
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path
from v20_archive_goal_recovery import FILES, load, prepare, merge, evaluate


def inventory(rows, missing, league_days=180, team_days=180):
    leagues=defaultdict(list); teams=defaultdict(list)
    for d,l,h,a,*_ in sorted(rows):
        leagues[l].append(d)
        teams[l,h].append(d); teams[l,a].append(d)
    details=[]
    for d,l,h,a,*_ in sorted(missing):
        start=d-timedelta(days=max(league_days,team_days))
        def count(days, window): return sum(d-timedelta(days=window)<=p<d for p in days)
        n=count(leagues[l],league_days); nh=count(teams[l,h],team_days); na=count(teams[l,a],team_days);
        details.append(dict(date=d.isoformat(),league=l,home=h[1],away=a[1],league_prior=n,home_prior=nh,away_prior=na,reason='league_history' if n<30 else 'team_history',from_date=start.isoformat(),through_date=(d-timedelta(days=1)).isoformat()))
    groups={}
    for item in details:
        g=groups.setdefault(item['league'],dict(total=0,league_history=0,team_history=0,from_date=item['from_date'],through_date=item['through_date']))
        g['total']+=1; g[item['reason']]+=1; g['from_date']=min(g['from_date'],item['from_date']); g['through_date']=max(g['through_date'],item['through_date'])
    return dict(remaining=len(details),league_count=len(groups),reasons=dict(Counter(r['reason'] for r in details)),leagues=groups,matches=details)


def run(root=Path('.')):
    bank=json.loads((root/'dunya_veri_merkezi/veri_bankasi.json').read_text()); central=json.loads((root/'v20_data/history.json').read_text())
    base,rows,_=prepare(central,bank)
    extended,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    covered,report=evaluate(extended,set(base),relaxed=True)
    out=inventory(extended,set(base)-covered)
    assert out['reasons']==report['reasons']
    out.update(research_only=True,production=False,covered=len(covered),targets=len(base),sources=[{'url':'https://github.com/openfootball/football.json','status':'candidate'},{'url':'https://github.com/openfootball/europe','status':'candidate'},{'url':'https://github.com/openfootball/world','status':'candidate'},{'url':'https://github.com/openfootball/south-america','status':'candidate'},{'url':'https://github.com/rhinoah/futbol-argentino-data','status':'rights_review'},{'url':'https://github.com/florentfougeres/OpenFootballBase-Data','status':'rights_review'}])
    (root/'V20_PLAN_10_GAP_INVENTORY.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8'); return out
if __name__=='__main__':
    r=run(); print({k:r[k] for k in ('remaining','league_count','reasons','covered','targets')})
