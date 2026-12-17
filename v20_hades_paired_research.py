"""Read-only date-safe paired HADES comparison; no production changes."""
from collections import defaultdict, Counter
from olympus_lab import hades_x, hades_x_v2, features
from motor_ulke_filtresi import sahip
from v20_global_bank_support import main as bank
import json
from pathlib import Path

def evaluate(rows):
    groups=defaultdict(list)
    for r in rows:
        if sahip(r['league'])!='HADES X' or r['match_date']>='2026-12-14': continue
        groups[r['league']].append(dict(r,date=r['match_date'],home_key=r['home'],away_key=r['away'],id=str(len(groups[r['league']]))))
    report={}
    for league, group in groups.items():
        group.sort(key=lambda r:r['date']); counts=Counter(); sums=Counter()
        for f in group:
            past=[r for r in group if r['date']<f['date']]
            if len(past)<30 or any(sum(t in (r['home_key'],r['away_key']) for r in past)<5 for t in (f['home_key'],f['away_key'])): counts['warmup']+=1; continue
            feat=features.build_features(past,f)
            a=hades_x.calculate(feat); b=hades_x_v2.calculate(feat,history=past,fixture=f)
            counts['paired']+=1; counts['fallback']+=bool(b.get('diagnostics',{}).get('fallback_used'))
            for line in (2.5,3.5):
                y=int(f['home_goals']+f['away_goals']>line)
                for name,pred in [('v1',a),('v2',b)]:
                    p=sum(p for (h,a),p in pred['distribution'].items() if h+a>line)
                    sums[f'{name}_{line}_brier']+=(p-y)**2
                    sums[f'{name}_{line}_correct']+=int((p>=.5)==bool(y))
        report[league]={'counts':dict(counts),'metrics':{k:round(v/counts['paired'],6) for k,v in sums.items()} if counts['paired'] else {}}
    return {'research_only':True,'production':False,'cutoff':'2026-12-14','leagues':report}
if __name__=='__main__':
    rows,_=bank(); result=evaluate(rows); print(json.dumps(result,indent=2)); (Path(__file__).parent/'v20_data/stage156_hades_paired.json').write_text(json.dumps(result,indent=2))
