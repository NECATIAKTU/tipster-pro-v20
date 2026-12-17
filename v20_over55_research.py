"""Line-specific calibration challenger, never used by production."""
from pathlib import Path
from math import isfinite
from v20_calibration_research import CUTOFF,validate
from v20_alternative_distribution_research import FILES,load,prepare,merge,evaluate,align_archive,cached_archives,write
import json

def fit(cases):
    counts=[0]*10; hits=[0]*10
    for day,_,_,ps,g in cases:
        if day>=CUTOFF: continue
        validate(ps); b=min(9,int(ps[4]*10)); counts[b]+=1; hits[b]+=g>=6
    if not sum(counts): raise ValueError('no training data')
    blocks=[]
    for b,(n,h) in enumerate(zip(counts,hits)):
        blocks.append([b,b,n+50,h+50*(b+.5)/10])
        while len(blocks)>1 and blocks[-2][3]/blocks[-2][2]>blocks[-1][3]/blocks[-1][2]:
            a,z=blocks[-2:];blocks[-2:]=[[a[0],z[1],a[2]+z[2],a[3]+z[3]]]
    values=[0.]*10
    for a,b,n,h in blocks:
        for i in range(a,b+1):values[i]=h/n
    return values

def predict(ps,values):
    validate(ps)
    if len(values)!=10 or any(not isfinite(v) or not 0<=v<=1 for v in values) or list(values)!=sorted(values):raise ValueError('invalid mapping')
    p=ps[4];x=max(0.,min(9.,p*10-.5));i=int(x);q=values[i]+(x-i)*(values[min(i+1,9)]-values[i])
    out=list(ps);out[4]=max(ps[5],min(ps[3],.5*p+.5*q));validate(out);return out

def metrics(cases,values=None):
    if not cases:raise ValueError('empty evaluation')
    n=h=0;err=0.
    for _,_,_,ps,g in cases:
        validate(ps);p=(predict(ps,values) if values is not None else ps)[4];y=g>=6;err+=(p-y)**2
        if p>=.65:n+=1;h+=y
    return dict(n=len(cases),qualified=n,correct=h,wrong=n-h,brier=err/len(cases))

def run(root=Path('.')):
    def read(p):return json.loads((root/p).read_text(encoding='utf8'))
    bank=read('dunya_veri_merkezi/veri_bankasi.json');base,rows,_=prepare(read('v20_data/history.json'),bank)
    rows,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    for archive in cached_archives(root):rows,_=merge(rows,[align_archive(archive)],bank)
    cases=[]
    evaluate(rows,set(base),relaxed=True,league_days=730,team_days=365,venue_normalized=True,disjoint_prior=True,opponent_adjusted=True,league_distribution=True,recency_half_life=60,prediction_sink=lambda *r:cases.append(r))
    values=fit(cases);hold=[r for r in cases if r[0]>=CUTOFF]
    result=dict(research_only=True,production=False,reused_evaluation_period=True,combined_history=len(rows),development=len(cases)-len(hold),evaluation_count=len(hold),cutoff=CUTOFF.isoformat(),mapping=values,raw=metrics(hold),challenger=metrics(hold,values))
    write(root/'V20_PLAN_27_OVER55_REPORT.json',result);return result
if __name__=='__main__':print(run())
