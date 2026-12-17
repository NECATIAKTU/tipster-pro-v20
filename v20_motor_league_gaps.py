"""Offline league coverage diagnosis, not a production gate."""
from collections import Counter
from datetime import date
from pathlib import Path
import json
from motor_ulke_filtresi import DAGILIM, sahip
from v20_global_bank_support import main as bank

def diagnose(rows, registry, cutoff):
    end=date.fromisoformat(cutoff); total=Counter(); recent=Counter(); seen=set()
    for r in rows:
        d=date.fromisoformat(r['match_date']); l=r['league']; key=(l,d,r['home'],r['away'])
        if d>=end or key in seen or r['home']==r['away'] or not sahip(l): continue
        seen.add(key); total[l]+=1
        if (end-d).days<=365: recent[l]+=1
    result={m:[] for m in DAGILIM}
    codes={r['kod'] for r in registry if not r.get('pasif_arsiv')} | set(total)
    for l in sorted(codes):
        m=sahip(l)
        if m: result[m].append(dict(league=l,history=total[l],recent=recent[l],status='missing' if not total[l] else 'stale' if not recent[l] else 'present'))
    return dict(research_only=True,production=False,cutoff=cutoff,motors=result)

def main():
    rows,_=bank(); registry=json.loads((Path(__file__).parent/'v20_data/league_stage4.json').read_text())['leagues']; return diagnose(rows,registry,'2026-12-14')
if __name__=='__main__': print(json.dumps(main(),ensure_ascii=False,indent=2))
