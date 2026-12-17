"""Read-only StatsBomb research, no production publication. Source attribution: StatsBomb."""
import json, sys
from pathlib import Path
from datetime import date
from collections import defaultdict
from statistics import mean
from math import isfinite
from v20_xg_distribution import tails

WEIGHTS=(0.,.25,.5,.75,1.)
LINES=('2.5','3.5','4.5','5.5','6.5')

def parse_match(m, events):
    h=m['home_team']['home_team_id']; a=m['away_team']['away_team_id']
    if h==a or m.get('match_status')!='available': raise ValueError('match status')
    if not any(e.get('type',{}).get('name')=='Half End' and e.get('period')==2 for e in events): raise ValueError('incomplete match')
    if any(e.get('period',0)>2 for e in events): raise ValueError('extra time')
    sums={h:0.,a:0.}; counts={h:0,a:0}; seen=set()
    for e in events:
        if e.get('type',{}).get('name')!='Shot': continue
        t=e['team']['id']; x=e['shot']['statsbomb_xg']; eid=e['id']
        if t not in sums or eid in seen or isinstance(x,bool) or not isinstance(x,(int,float)) or not isfinite(x) or not 0<=x<=1: raise ValueError('shot')
        seen.add(eid); sums[t]+=x; counts[t]+=1
    if not all(counts.values()): raise ValueError('missing shot coverage')
    g=m['home_score']+m['away_score']
    if type(g) is not int or g<0: raise ValueError('score')
    return dict(id=m['match_id'],day=date.fromisoformat(m['match_date']),h=h,a=a,hx=sums[h],ax=sums[a],goals=g)

def evaluate(matches):
    history=defaultdict(list); samples=[]; seen=set()
    for m in sorted(matches,key=lambda m:(m['day'],m['id'])):
        if m['id'] in seen: raise ValueError('duplicate match')
        seen.add(m['id']); profiles=[]
        for t in (m['h'],m['a']):
            r=[v for v in history[t] if 0<(m['day']-v[0]).days<=365][-15:]
            if len(r)>=5: profiles.append((mean(v[1] for v in r),mean(v[2] for v in r)))
        if len(profiles)==2:
            attack=sum(p[0] for p in profiles); defence=sum(p[1] for p in profiles)
            samples.append((m['day'],{w:mean((tails(w*attack+(1-w)*defence)[k]-(m['goals']>float(k)))**2 for k in LINES) for w in WEIGHTS}))
        history[m['h']].append((m['day'],m['hx'],m['ax'])); history[m['a']].append((m['day'],m['ax'],m['hx']))
    out=dict(research_only=True,promotion_allowed=False,source='StatsBomb Open Data',matches=len(matches),eligible=len(samples))
    if len(samples)<60: return dict(out,status='insufficient_samples')
    cutoff=samples[len(samples)*2//3][0]; train=[s for d,s in samples if d<cutoff]; test=[s for d,s in samples if d>=cutoff]
    if len(train)<40 or len(test)<20: return dict(out,status='insufficient_split')
    score=lambda rows,w:mean(s[w] for s in rows)
    best=min(WEIGHTS,key=lambda w:(score(train,w),abs(w-.5)))
    return dict(out,status='evaluated',cutoff=str(cutoff),train=len(train),test=len(test),weight=best,baseline_brier=score(test,.5),selected_brier=score(test,best))

def main(root):
    root=Path(root); matches=[]; rejected=0
    # One competition/season, provider-native IDs, no cross-provider merge.
    for m in json.loads((root/'matches/11/90.json').read_text()):
        try: matches.append(parse_match(m,json.loads((root/'events'/f"{m['match_id']}.json").read_text())))
        except (ValueError,KeyError,TypeError,OSError): rejected+=1
    result=evaluate(matches); result['rejected']=rejected; print(json.dumps(result,indent=2))
    if result['status']!='evaluated': sys.exit(2)
if __name__=='__main__': main(sys.argv[1])
