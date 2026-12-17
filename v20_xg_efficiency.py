"""Shadow-only finishing and defensive residuals from verified final scores."""
from datetime import date
from math import fsum
from statistics import median
from v20_xg_features import HistoryIndex, valid_id


def efficiency(rows, scores, team_id, cutoff, window=10, minimum=5, venue=None, max_age_days=180):
    if not valid_id(team_id) or type(cutoff) is not date or venue not in (None,'home','away'):
        raise ValueError('invalid target')
    if any(type(v) is not int for v in (window,minimum,max_age_days)) or not 1<=minimum<=window or max_age_days<1:
        raise ValueError('invalid window')
    index=HistoryIndex(rows)
    verified={}
    for s in scores:
        mid=s['match_id']
        if not valid_id(mid) or mid in verified:
            raise ValueError('invalid or duplicate score identity')
        if s.get('verified_final') is not True:
            verified[mid]=None; continue
        if any(type(s[k]) is not int or s[k]<0 for k in ('home_goals','away_goals')):
            raise ValueError('invalid score')
        pair=index.by_match.get(mid,())
        if len(pair)!=2 or any(r['date']!=s['date'] for r in pair) or any(s[r['venue']+'_id']!=r['team_id'] for r in pair):
            raise ValueError('score identity mismatch')
        verified[mid]=s
    recent=[r for r in index.by_team.get((team_id,venue),()) if 0<(cutoff-r['date']).days<=max_age_days][-window:]
    residuals=[]
    for r in recent:
        s=verified.get(r['match_id'])
        if s is None: continue
        other='away' if r['venue']=='home' else 'home'
        residuals.append((s[r['venue']+'_goals']-r['xg'],r['xga']-s[other+'_goals']))
    n=len(residuals)
    result=dict(research_only=True,promotion_allowed=False,matches=n,candidate_matches=len(recent),finishing=None,defensive_efficiency=None,raw_finishing=None,raw_defensive_efficiency=None)
    if n>=minimum:
        for i,key in enumerate(('finishing','defensive_efficiency')):
            vals=[r[i] for r in residuals]; center=median(vals)
            result['raw_'+key]=fsum(vals)/n
            # Fixed robust clipping around median, then shrink toward zero.
            result[key]=fsum(max(center-1.5,min(center+1.5,v)) for v in vals)/(n+5)
    return result
