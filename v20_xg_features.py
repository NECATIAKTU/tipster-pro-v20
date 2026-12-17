"""Research-only team xG features from explicitly verified match/shot fields."""
from collections import defaultdict
from bisect import bisect_left
from datetime import date
from math import fsum, isfinite
from unicodedata import category


def valid_id(value):
    """Canonical opaque string identity; never coerce or silently normalize."""
    return (type(value) is str and bool(value) and value == value.strip()
            and not any(category(c) in ("Cc", "Cf", "Cs") for c in value))


def team_history(matches, shots):
    """Canonical input only: match_id, date, home_id, away_id; shots: match_id, team_id, xg.
    Caller must verify source mappings, final status and shot coverage independently.
    Missing or partial matches are excluded, never treated as zero.
    """
    by_id = {}
    for m in matches:
        mid = m['match_id']; home=m['home_id']; away=m['away_id']
        if not all(map(valid_id, (mid, home, away))) or mid in by_id or home == away:
            raise ValueError('invalid match identity')
        by_id[mid]=(date.fromisoformat(m['date']),home,away,m.get('coverage_verified') is True)
    values=defaultdict(list); incomplete=set(); seen=set()
    for s in shots:
        mid=s['match_id']; team=s['team_id']; shot=s['shot_id']
        if not all(map(valid_id, (mid, team, shot))) or mid not in by_id or team not in by_id[mid][1:3] or (mid,shot) in seen:
            raise ValueError('invalid or duplicate shot identity')
        seen.add((mid,shot)); x=s['xg']
        if x is None:
            incomplete.add(mid); continue
        if isinstance(x,bool) or not isinstance(x,(int,float)) or not isfinite(x) or not 0<=x<=1:
            raise ValueError('invalid xG')
        values[mid,team].append(x)
    rows=[]
    for mid,(d,h,a,verified) in by_id.items():
        if not verified or mid in incomplete or not values[mid,h] or not values[mid,a]: continue
        hx,ax=fsum(values[mid,h]),fsum(values[mid,a])
        rows.extend([dict(match_id=mid,date=d,team_id=h,venue='home',xg=hx,xga=ax),dict(match_id=mid,date=d,team_id=a,venue='away',xg=ax,xga=hx)])
    return sorted(rows,key=lambda r:(r['date'],r['match_id'],r['team_id']))


def features(rows, team_id, cutoff, window=10, minimum=5, venue=None, *, max_age_days=None):
    if type(minimum) is not int or type(window) is not int or not 1<=minimum<=window or venue not in (None,'home','away'): raise ValueError('invalid window')
    if max_age_days is not None and (type(max_age_days) is not int or max_age_days < 1):
        raise ValueError("invalid history age")
    cutoff=date.fromisoformat(cutoff)
    index = HistoryIndex(rows)
    return index.features(team_id, cutoff, window, minimum, venue, max_age_days)


class HistoryIndex:
    """Validated snapshot indexed by team and venue for repeated research queries."""
    def __init__(self, rows):
        rows=[dict(r) for r in rows]
        seen=set(); by_match=defaultdict(list)
        for r in rows:
            key=(r['match_id'],r['team_id'])
            if not all(map(valid_id, key)) or key in seen or type(r['date']) is not date or r['venue'] not in ('home','away'):
                raise ValueError('invalid or duplicate history row')
            seen.add(key)
            by_match[r['match_id']].append(r)
            for field in ('xg','xga'):
                v=r[field]
                if isinstance(v,bool) or not isinstance(v,(int,float)) or not isfinite(v) or v<0:
                    raise ValueError('invalid history xG')
        for group in by_match.values():
            if len(group)>2:
                raise ValueError('too many teams for history match')
            if len(group)==2:
                a,b=group
                if (a['date']!=b['date'] or a['venue']==b['venue'] or
                    a['xg']!=b['xga'] or a['xga']!=b['xg']):
                    raise ValueError('inconsistent reciprocal history')
        self.by_match = by_match
        self.by_team = defaultdict(list)
        for r in rows:
            self.by_team[r['team_id'], None].append(r)
            self.by_team[r['team_id'], r['venue']].append(r)
        self._dates = {}
        for key, group in self.by_team.items():
            group.sort(key=lambda r: (r['date'], r['match_id']))
            self._dates[key] = tuple(r['date'] for r in group)

    def features(self, team_id, cutoff, window, minimum, venue, max_age_days):
        if type(minimum) is not int or type(window) is not int or not 1 <= minimum <= window or venue not in (None, 'home', 'away'):
            raise ValueError('invalid window')
        if max_age_days is not None and (type(max_age_days) is not int or max_age_days < 1):
            raise ValueError('invalid history age')
        if not valid_id(team_id):
            raise ValueError('invalid team identity')
        if type(cutoff) is not date:
            raise ValueError('invalid cutoff')
        key = (team_id, venue)
        group = self.by_team.get(key, ())
        end = bisect_left(self._dates.get(key, ()), cutoff)
        eligible = group[max(0, end-window):end]
        if max_age_days is not None:
            eligible = [r for r in eligible if (cutoff-r['date']).days <= max_age_days]
        n = len(eligible)
        return {'research_only':True,'matches':n,'xg':fsum(r['xg'] for r in eligible)/n if n>=minimum else None,'xga':fsum(r['xga'] for r in eligible)/n if n>=minimum else None}
