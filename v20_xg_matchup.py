"""Shadow-only venue-specific matchup diagnostics, not goal probabilities."""
from datetime import date
from statistics import mean
from v20_xg_features import HistoryIndex, valid_id

def matchup(rows, home, away, cutoff, window=15, minimum=5, max_age_days=180):
    if not valid_id(home) or not valid_id(away) or home == away or type(cutoff) is not date:
        raise ValueError('invalid matchup')
    if any(type(v) is not int for v in (window, minimum, max_age_days)) or not 1 <= minimum <= window or max_age_days < 1:
        raise ValueError('invalid window')
    index = HistoryIndex(rows)
    def profile(team, venue):
        recent = [r for r in index.by_team.get((team, venue), ()) if 0 < (cutoff-r['date']).days <= max_age_days and len(index.by_match[r['match_id']]) == 2][-window:]
        return dict(matches=len(recent), attack=mean(r['xg'] for r in recent) if len(recent)>=minimum else None, conceded=mean(r['xga'] for r in recent) if len(recent)>=minimum else None)
    h,a=profile(home,'home'),profile(away,'away')
    out=dict(research_only=True,promotion_allowed=False,home=h,away=a,diagnostics=None)
    if min(h['matches'],a['matches'])>=minimum:
        hx=h['attack']/2+a['conceded']/2
        ax=a['attack']/2+h['conceded']/2
        out['diagnostics']=dict(home_pressure=hx,away_pressure=ax,total_pressure=hx+ax,mutual_pressure=min(hx,ax),one_sided_pressure=max(hx,ax),pressure_gap=abs(hx-ax),attack_gap=h['attack']-a['attack'],defence_gap=h['conceded']-a['conceded'])
    return out
