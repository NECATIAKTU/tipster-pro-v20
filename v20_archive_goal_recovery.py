"""Local CC0 archive recovery, research only; preserve existing historical identities."""
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
from v20_open_europe_offline import load
from v20_sparse_goal_recovery import prepare, evaluate
from olympus_lab.history_bridge import identity
from v20_dvm_gate import blocked_keys,is_blocked

FILES=('open_europe_offline_stage7.json','open_premier_extended_stage7.json','open_championship_extended_stage7.json','open_bundesliga2_stage7.json')

def merge(rows, archives, bank):
    existing={r[:4]:r[4:] for r in rows}; teams=defaultdict(set); candidates=defaultdict(set); counts=Counter()
    blocked=blocked_keys(bank)
    for d,l,h,a,*_ in rows:
        for t in (h,a): teams[l,t].add(d)
    for archive in archives:
        for r in archive['records']:
            if r.get('license')!='CC0-1.0' or r.get('research_eligible') is not True or r.get('source') not in ('OpenFootball','OpenFootball Europe'):
                counts['ineligible']+=1; continue
            l=r['league']; d=date.fromisoformat(r['match_date']); h=identity(l,r['home']); a=identity(l,r['away']); score=(r['home_goals'],r['away_goals']); k=(d,l,h,a)
            if h==a or not h[1] or not a[1] or is_blocked(None,dict(lig_kodu=l,ev_sahibi=r['home'],deplasman=r['away'],tarih=d.isoformat()),blocked):
                counts['blocked']+=1; continue
            if k in existing:
                counts['duplicate' if existing[k]==score else 'existing_conflict']+=1; continue
            if any(d+timedelta(days=i) in teams[l,t] for t in (h,a) for i in (-1,0,1)):
                counts['near_existing']+=1; continue
            candidates[k].add(score)
    pending=defaultdict(set)
    for k in candidates:
        d,l,h,a=k
        for t in (h,a): pending[l,t].add(k)
    added=[]
    for k,scores in sorted(candidates.items()):
        d,l,h,a=k
        if len(scores)!=1 or any(other!=k and abs((other[0]-d).days)<=1 for t in (h,a) for other in pending[l,t]):
            counts['candidate_conflict']+=1; continue
        added.append((*k,*next(iter(scores)))); counts['added']+=1
    return sorted(rows+added),dict(counts)

def run(root=Path('.')):
    bank=json.loads((root/'dunya_veri_merkezi/veri_bankasi.json').read_text()); central=json.loads((root/'v20_data/history.json').read_text())
    base,rows,_=prepare(central,bank); targets=set(base)
    archives=[load(root/'v20_data'/p) for p in FILES]
    extended,counts=merge(rows,archives,bank)
    before,br=evaluate(rows,targets,relaxed=True); after,ar=evaluate(extended,targets,relaxed=True)
    report=dict(research_only=True,production=False,archives=list(FILES),archive_records=sum(a['count'] for a in archives),counts=counts,before=br,after=ar,gained=len(after-before),lost=len(before-after),remaining=len(targets-after),gained_leagues=dict(Counter(r[1] for r in after-before)))
    (root/'V20_PLAN_10_ARCHIVE_RECOVERY_REPORT.json').write_text(json.dumps(report,indent=2),encoding='utf8'); return report
if __name__=='__main__':
    r=run(); print({k:v for k,v in r.items() if k not in ('before','after')}); print(r['before']['coverage'],r['after']['coverage'],r['after']['reasons'])
