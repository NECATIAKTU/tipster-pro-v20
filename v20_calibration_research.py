"""Frozen chronological calibration; research only. Shared bins preserve nested tails."""
from pathlib import Path
from datetime import date
from math import isfinite
from v20_alternative_distribution_research import FILES,load,prepare,merge,evaluate,align_archive,cached_archives,LINES,write
import json

CUTOFF=date(2026,9,6)

def validate(ps):
    if len(ps)!=6 or any(not isfinite(p) or not 0<=p<=1 for p in ps) or any(a<b for a,b in zip(ps,ps[1:])): raise ValueError('invalid tails')

def fit(cases,cutoff=CUTOFF):
    # One monotone mapping shared across all lines, fitted only on earlier matches.
    counts=[0]*10; hits=[0]*10
    for day,_,_,ps,g in cases:
        if day>=cutoff: continue
        validate(ps)
        for i,p in enumerate(ps):
            b=min(9,int(p*10)); counts[b]+=1; hits[b]+=g>=i+2
    if not sum(counts): raise ValueError('no development cases')
    blocks=[]
    for b,(n,h) in enumerate(zip(counts,hits)):
        # 100 pseudo observations centered on raw bin midpoint.
        blocks.append([b,b,n+100,h+100*(b+.5)/10])
        while len(blocks)>1 and blocks[-2][3]/blocks[-2][2]>blocks[-1][3]/blocks[-1][2]:
            a,z=blocks[-2:];blocks[-2:]=[[a[0],z[1],a[2]+z[2],a[3]+z[3]]]
    values=[0.]*10
    for a,b,n,h in blocks:
        for i in range(a,b+1): values[i]=h/n
    return values

def transform(ps,values):
    validate(ps)
    if len(values)!=10 or any(not isfinite(v) or not 0<=v<=1 for v in values) or values!=sorted(values): raise ValueError('invalid calibration')
    out=[]
    for p in ps:
        x=max(0.,min(9.,p*10-.5)); i=int(x); q=values[i]+(x-i)*(values[min(9,i+1)]-values[i]); out.append(.5*p+.5*q)
    validate(out);return out

def metrics(cases,values=None):
    if not cases: raise ValueError('empty evaluation')
    accum=[[0.,0,0] for _ in LINES]
    for _,_,_,ps,g in cases:
        validate(ps); pp=transform(ps,values) if values is not None else ps
        for i,p in enumerate(pp):
            y=g>=i+2; a=accum[i];a[0]+=(p-y)**2
            if p>=(.75 if i==0 else .65):a[1]+=1;a[2]+=y
    return {l:dict(n=len(cases),brier=a[0]/len(cases),qualified=a[1],correct=a[2]) for l,a in zip(LINES,accum)}

def run(root=Path('.')):
    def read(p): return json.loads((root/p).read_text(encoding='utf8'))
    bank=read('dunya_veri_merkezi/veri_bankasi.json');base,rows,_=prepare(read('v20_data/history.json'),bank)
    rows,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    for archive in cached_archives(root):rows,_=merge(rows,[align_archive(archive)],bank)
    cases=[]
    evaluate(rows,set(base),relaxed=True,league_days=730,team_days=365,venue_normalized=True,disjoint_prior=True,opponent_adjusted=True,league_distribution=True,recency_half_life=60,prediction_sink=lambda *r:cases.append(r))
    values=fit(cases);hold=[r for r in cases if r[0]>=CUTOFF]
    result=dict(research_only=True,production=False,reused_evaluation_period=True,combined_history=len(rows),development=len(cases)-len(hold),evaluation_count=len(hold),cutoff=CUTOFF.isoformat(),mapping=values,raw=metrics(hold),calibrated=metrics(hold,values))
    write(root/'V20_PLAN_22_CALIBRATION_REPORT.json',result);return result
if __name__=='__main__':print(run())
