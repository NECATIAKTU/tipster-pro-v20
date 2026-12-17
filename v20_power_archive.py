"""Offline POWER X coupon archive; verified results must be supplied by caller."""
from copy import deepcopy
from v20_lists import settle, performance, utc

def archive_coupon(archive, coupon, locks, results, now):
    key=coupon['coupon_id']; created=utc(coupon['created_at'])
    if key != 'POWER_X:'+created.date().isoformat() or created>now:
        raise ValueError('invalid coupon date')
    frozen=deepcopy(archive.get(key, {}).get('coupon', coupon))
    selected={}
    engines=set(); matches=set()
    for row in frozen['items']:
        e,m=row['engine'],row['id']; k=e+'|'+m
        if e in engines or m in matches or e not in frozen['expected_engines'] or locks.get(k)!=row or not utc(row['locked_at'])<=created<utc(row['kickoff']) or utc(row['kickoff']).date()!=created.date() or row['choice'] not in [f'{n}.5 UST' for n in range(2,7)]:
            raise ValueError('invalid locked pick')
        engines.add(e); matches.add(m); selected[k]=row
    rows=settle(selected,results,now)
    record=dict(coupon=frozen,results=rows,performance=performance(rows,now))
    archive[key]=deepcopy(record)
    return deepcopy(record)
