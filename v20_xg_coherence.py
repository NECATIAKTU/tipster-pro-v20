"""Research-only monotone projection of calibrated OVER probabilities."""
from math import isfinite, fsum
from collections import defaultdict
LINES=('2.5','3.5','4.5','5.5','6.5')

def reconcile(records):
    groups=defaultdict(dict)
    for r in records:
        line=r['line']; p=r['adjusted']; mid=r['match_id']
        if line not in LINES or line in groups[mid] or type(p) not in (int,float) or not isfinite(p) or not 0<=p<=1:
            raise ValueError('invalid probability record')
        groups[mid][line]=dict(r)
    out=[]
    for group in groups.values():
        blocks=[]
        for line in LINES:
            if line not in group: continue
            blocks.append([group[line]])
            while len(blocks)>1 and _mean(blocks[-2]) < _mean(blocks[-1]):
                blocks[-2:]=[blocks[-2]+blocks[-1]]
        for block in blocks:
            for r in block:
                out.append(dict(r, coherent=_mean(block)))
    return dict(research_only=True,promotion_allowed=False,records=out)

def _mean(block):
    return fsum(r['adjusted'] for r in block)/len(block)
