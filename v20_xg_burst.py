"""Shadow-only empirical high total xG frequency, not goal probabilities."""
from datetime import date
from math import fsum
from v20_xg_features import HistoryIndex, valid_id


def burst_profile(rows, team_id, cutoff, window=15, minimum=5, venue=None, max_age_days=180):
    if not valid_id(team_id) or type(cutoff) is not date or venue not in (None, 'home', 'away'):
        raise ValueError('invalid target')
    if any(type(v) is not int for v in (window, minimum, max_age_days)) or not 1 <= minimum <= window or max_age_days < 1:
        raise ValueError('invalid window')
    index = HistoryIndex(rows)
    recent = [r for r in index.by_team.get((team_id, venue), ()) if 0 < (cutoff-r['date']).days <= max_age_days and len(index.by_match[r['match_id']]) == 2][-window:]
    totals = [r['xg'] + r['xga'] for r in recent]
    n = len(totals)
    counts = {str(k): sum(t > k for t in totals) for k in (2.5,3.5,4.5,5.5,6.5)}
    return dict(research_only=True, promotion_allowed=False, matches=n,
                mean_total_xg=fsum(totals)/n if n>=minimum else None,
                exceedance_counts=counts,
                historical_xg_frequencies={k: v/n if n>=minimum else None for k,v in counts.items()},
                interpretation='Historical total xG exceedance, not actual goal probability')
