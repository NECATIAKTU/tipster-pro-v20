"""Shadow-only xG dispersion and persistence diagnostics."""
from datetime import date
from statistics import mean, median, pstdev
from v20_xg_features import HistoryIndex, valid_id


def stability_profile(rows, team_id, cutoff, window=15, minimum=5, venue=None, max_age_days=180):
    if not valid_id(team_id) or type(cutoff) is not date or venue not in (None, 'home', 'away'):
        raise ValueError('invalid target')
    if any(type(v) is not int for v in (window, minimum, max_age_days)) or not 1 <= minimum <= window or max_age_days < 1:
        raise ValueError('invalid window')
    index = HistoryIndex(rows)
    recent = [r for r in index.by_team.get((team_id, venue), ()) if 0 < (cutoff-r['date']).days <= max_age_days and len(index.by_match[r['match_id']]) == 2][-window:]
    def describe(values):
        if len(values) < minimum:
            return None
        m = mean(values)
        med = median(values)
        return dict(mean=m, median=med, dispersion=pstdev(values),
                    median_absolute_deviation=median(abs(x-med) for x in values),
                    coefficient_of_variation=pstdev(values)/m if m else None,
                    recent_change=mean(values[-3:])-mean(values[:-3]) if len(values)>=6 else None,
                    share_at_least_1_5=sum(x>=1.5 for x in values)/len(values))
    return dict(research_only=True, promotion_allowed=False, matches=len(recent),
                attack=describe([r['xg'] for r in recent]),
                defence_conceded=describe([r['xga'] for r in recent]),
                total=describe([r['xg']+r['xga'] for r in recent]))
