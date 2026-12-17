"""Read-only fresh fixture identity comparison; never grants publication rights."""
from datetime import timedelta
from v20_kabul import utc


def compare(previous, fresh, now):
    if now.utcoffset() != timedelta(0):
        raise ValueError('UTC required')
    checked = utc(fresh['checked_at'])
    if not timedelta(0) <= now-checked <= timedelta(minutes=15):
        raise ValueError('Fresh report expired or future dated')
    def index(data):
        rows = {}; leagues = set()
        for group in data['leagues']:
            league = group['league']
            if league in leagues or group['status'] != 'REVIEW_REQUIRED':
                raise ValueError('Incomplete or duplicate league coverage')
            leagues.add(league)
            for row in group['fixtures']:
                key = (league, row['event_id'])
                if key in rows or row['league'] != league or row['publish'] is not False:
                    raise ValueError('Invalid fixture identity')
                rows[key] = row
        return leagues, rows
    old_scope, old = index(previous)
    new_scope, new = index(fresh)
    if old_scope != new_scope:
        raise ValueError('League coverage mismatch')
    counts = dict(unchanged=0, changed=0, missing=0, expired=0, new=0)
    for key, row in old.items():
        if utc(row['kickoff']) <= now: counts['expired'] += 1
        elif key not in new: counts['missing'] += 1
        elif row != new[key]: counts['changed'] += 1
        else: counts['unchanged'] += 1
    counts['new'] = len(new.keys()-old.keys())
    return dict(counts=counts, production=False, live_verified=False, publication_blocked=True)
