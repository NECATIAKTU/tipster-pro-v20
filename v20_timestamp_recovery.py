"""Recover already-held CC0 timestamped records, in research only."""
import json
from pathlib import Path
from datetime import datetime
from collections import Counter
from v20_archive_goal_recovery import FILES,load,prepare,merge,evaluate
from v20_gap_open_json import cached_archives,align_archive
from v20_dvm_gate import blocked_keys,is_blocked

def archive(bank):
    out=[]; blocked=blocked_keys(bank)
    for key,r in bank['gecmis'].items():
        if r.get('kaynak')!='OpenFootball' or r.get('durum')!='FINISHED': continue
        try:
            raw=r['tarih']; dt=datetime.fromisoformat(raw)
            if len(raw)<=10 or dt.tzinfo is None or is_blocked(key,r,blocked): continue
            h,a=r['ev_gol'],r['dep_gol']
            if any(type(x) is not int or not 0<=x<=30 for x in (h,a)): continue
            out.append(dict(league=r['lig_kodu'],match_date=dt.date().isoformat(),home=r['ev_sahibi'],away=r['deplasman'],home_goals=h,away_goals=a,license='CC0-1.0',source='OpenFootball',research_eligible=True))
        except (KeyError,TypeError,ValueError): continue
    return {'records':out}

def run(root=Path('.')):
    def read(p):return json.loads((root/p).read_text())
    bank=read('dunya_veri_merkezi/veri_bankasi.json');base,rows,_=prepare(read('v20_data/history.json'),bank)
    rows,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    for a in cached_archives(root):rows,_=merge(rows,[align_archive(a)],bank)
    targets=set(base); opts=dict(relaxed=True,league_days=730,team_days=365)
    before,br=evaluate(rows,targets,**opts)
    a=archive(bank); extended,counts=merge(rows,[a],bank); after,ar=evaluate(extended,targets,**opts)
    report=dict(research_only=True,production=False,source_records=len(a['records']),merge_counts=counts,before=len(before),after=len(after),gained=len(after-before),lost=len(before-after),remaining=len(targets-after),gained_leagues=dict(Counter(r[1] for r in after-before)),before_reasons=br['reasons'],after_reasons=ar['reasons'])
    (root/'V20_PLAN_10_TIMESTAMP_RECOVERY_REPORT.json').write_text(json.dumps(report,indent=2));return report
if __name__=='__main__':print(run())
