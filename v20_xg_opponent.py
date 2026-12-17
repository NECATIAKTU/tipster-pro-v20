"""Shadow-only opponent adjustment, using strictly earlier verified history."""
from datetime import date
from math import fsum
from v20_xg_features import HistoryIndex, valid_id


def opponent_adjusted(rows, team_id, cutoff, window=10, minimum=5, max_age_days=180):
    if not valid_id(team_id) or type(cutoff) is not date:
        raise ValueError('invalid target')
    if any(type(v) is not int for v in (window, minimum, max_age_days)) or not 1 <= minimum <= window or max_age_days < 1:
        raise ValueError('invalid window')
    index = HistoryIndex(rows)
    recent = [r for r in index.by_team.get((team_id, None), []) if 0 < (cutoff-r['date']).days <= max_age_days][-window:]
    adjusted = []
    for r in recent:
        pair = index.by_match[r['match_id']]
        if len(pair) != 2:
            continue
        opponent = next(x for x in pair if x['team_id'] != team_id)
        d = r['date']
        prior = index.features(opponent['team_id'], d, window, minimum, opponent['venue'], max_age_days)
        # Reference is the same venue, strictly before the historical match.
        pool = [x for group in index.by_match.values() if len(group)==2 for x in group if x['venue']==opponent['venue'] and 0 < (d-x['date']).days <= max_age_days]
        if len(pool)<minimum or prior['xg'] is None:
            continue
        bx = fsum(x['xg'] for x in pool)/len(pool)
        ba = fsum(x['xga'] for x in pool)/len(pool)
        if min(bx, ba, prior['xg'], prior['xga']) <= 0:
            continue
        # Conservative fixed shrinkage and caps; not calibrated.
        attack = max(.75, min(1.25, .5 + .5*ba/prior['xga']))
        defence = max(.75, min(1.25, .5 + .5*bx/prior['xg']))
        adjusted.append((r['xg']*attack, r['xga']*defence))
    n=len(adjusted)
    return dict(research_only=True, promotion_allowed=False, matches=n, candidate_matches=len(recent), xg=fsum(x[0] for x in adjusted)/n if n>=minimum else None, xga=fsum(x[1] for x in adjusted)/n if n>=minimum else None)
