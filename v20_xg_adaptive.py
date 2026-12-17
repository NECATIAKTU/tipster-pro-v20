"""Optional research calibration; never changes production candidates or locks."""
from math import isfinite, fsum
from datetime import date
from v20_xg_consensus import LINES


def calibrate(records, split, minimum=30, prior=60):
    if type(split) is not date or type(minimum) is not int or minimum<1 or type(prior) is not int or prior<1:
        raise ValueError('invalid settings')
    records=list(records); seen=set(); train=[]; test=[]
    for r in records:
        key=(r['match_id'],r['line']); p=r['p']; y=r['y']
        if key in seen or r['line'] not in LINES[1:] or type(r['date']) is not date or type(y) is not int or y not in (0,1) or type(p) not in (int,float) or not isfinite(p) or not 0<=p<=1:
            raise ValueError('invalid record')
        seen.add(key); (train if r['date']<split else test).append(r)
    out=[]
    for r in test:
        p=r['p']; b=min(9,int(p*10))
        pool=[t for t in train if t['line']==r['line'] and min(9,int(t['p']*10))==b]
        local=[t for t in pool if t['league']==r['league']]; other=[t for t in pool if t['league']!=r['league']]
        def adequate(v): return len(v)>=minimum and len({t['y'] for t in v})==2
        base=fsum(t['y']-t['p'] for t in other)/len(other) if adequate(other) else 0
        if adequate(local):
            delta=(fsum(t['y']-t['p'] for t in local)+prior*base)/(len(local)+prior); mode='local_shrunk'
        elif adequate(other): delta=base*len(other)/(len(other)+prior); mode='pooled'
        else: delta=0; mode='unchanged'
        out.append(dict(match_id=r['match_id'],line=r['line'],raw=p,adjusted=max(0,min(1,p+delta)),y=r['y'],mode=mode,local_n=len(local),other_n=len(other)))
    n=len(out)
    return dict(research_only=True,promotion_allowed=False,records=out,n=n,raw_brier=fsum((r['raw']-r['y'])**2 for r in out)/n if n else None,adjusted_brier=fsum((r['adjusted']-r['y'])**2 for r in out)/n if n else None)
