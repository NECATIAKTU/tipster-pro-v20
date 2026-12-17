"""Shadow-only opportunity audit. Never creates a locked pick or publishes."""
from collections import defaultdict, Counter
from v20_pusula_selection import select
from v20_pusula_v3 import LINES, features
from v20_kabul import utc, read, write, OUT

def classify(result):
    decision=select(result)
    if result is None:
        return {**decision,'review_lines':[]}
    score=result.get('experimental_score')
    lines=[{'line':l,'probability':p,'threshold_met':p>=.65,'score_agrees':None if score is None else sum(score)>l} for l,p in zip(LINES[1:],result['probabilities'][1:])]
    return {**decision,'review_lines':lines,'review_only':True}

def summarize(cases):
    buckets={str(l):defaultdict(lambda: {'n':0,'hits':0}) for l in LINES[1:]}
    reasons=Counter(); missed=Counter(); rows=[]
    for fixture,result in cases:
        d=classify(result); reasons[d['reason']]+=1
        goals=fixture['ev_gol']+fixture['dep_gol']
        for x in d['review_lines']:
            l=x['line']; p=x['probability']; y=goals>l
            bucket='65+' if p>=.65 else '60-65' if p>=.60 else '55-60' if p>=.55 else 'under55'
            b=buckets[str(l)][bucket]; b['n']+=1; b['hits']+=int(y)
            if d['reason']!='eligible' and y: missed[str(l)]+=1
        rows.append({'fixture':{k:fixture[k] for k in ('lig','tarih','ev','dep')},'decision':d,'observed_goals':goals})
    return {'n':len(rows),'reasons':dict(reasons),'rejected_realized_by_line':dict(missed),'buckets':{k:dict(v) for k,v in buckets.items()},'archive':rows,'production':False,'reused_archive':True}

def audit(history,days=180):
    groups=defaultdict(list); cases=[]
    for r in history: groups[r['lig']].append(r)
    for rows in groups.values():
        rows.sort(key=lambda r:utc(r['tarih']))
        for i,r in enumerate(rows):
            f=features(r,rows[:i],days)
            if f is not None:
                b,p,s,_=f; cases.append((r,{'probabilities':[.8*x+.2*y for x,y in zip(b,p)],'experimental_score':s[.2]}))
    cases.sort(key=lambda x:utc(x[0]['tarih'])); cutoff=utc(cases[int(len(cases)*.7)][0]['tarih'])
    return {**summarize([(r,p) for r,p in cases if utc(r['tarih'])>=cutoff]),'cutoff':cutoff.isoformat(),'days':days}
if __name__=='__main__':
    write(OUT/'stage7_pusula_opportunities.json',audit(read('v20_data/history.json')))
