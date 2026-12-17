"""Research-only high-goal coverage audit, no picks or threshold changes."""
from pathlib import Path
from v20_calibration_research import CUTOFF, validate
from v20_alternative_distribution_research import FILES,load,prepare,merge,evaluate,align_archive,cached_archives,write
import json

# Fixed bins, chosen before evaluation. No retrospective threshold optimization.
BINS=(0.,.10,.20,.30,.40,.50,.60,.65,1.)

def audit(cases):
    report={}
    for i in range(2,6):
        buckets=[dict(n=0,hits=0,expected=0.) for _ in range(len(BINS)-1)]
        for _,_,_,ps,g in cases:
            validate(ps)
            p=ps[i]; b=next(j for j in range(len(BINS)-1) if p<BINS[j+1] or j==len(BINS)-2)
            a=buckets[b];a['n']+=1;a['hits']+=int(g>=i+2);a['expected']+=p
        total=sum(a['hits'] for a in buckets)
        for j,a in enumerate(buckets):
            a.update(lower=BINS[j],upper=BINS[j+1],hit_rate=a['hits']/a['n'] if a['n'] else None,recall=a['hits']/total if total else None)
        report[str(i+1.5)]=dict(realized=total,buckets=buckets,below_threshold_hits=sum(a['hits'] for a in buckets[:-1]))
    return report

def run(root=Path('.')):
    def read(p):return json.loads((root/p).read_text(encoding='utf8'))
    bank=read('dunya_veri_merkezi/veri_bankasi.json');base,rows,_=prepare(read('v20_data/history.json'),bank)
    rows,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    for archive in cached_archives(root):rows,_=merge(rows,[align_archive(archive)],bank)
    cases=[]
    evaluate(rows,set(base),relaxed=True,league_days=730,team_days=365,venue_normalized=True,disjoint_prior=True,opponent_adjusted=True,league_distribution=True,recency_half_life=60,prediction_sink=lambda *r:cases.append(r))
    hold=[r for r in cases if r[0]>=CUTOFF]
    result=dict(research_only=True,production=False,reused_evaluation_period=True,combined_history=len(rows),evaluation_count=len(hold),cutoff=CUTOFF.isoformat(),lines=audit(hold))
    write(root/'V20_PLAN_29_DISCOVERY_REPORT.json',result);return result
if __name__=='__main__':run()
