"""Read-only source rights audit. No download or production promotion."""
from collections import Counter
from datetime import date,timedelta

def audit(rows, as_of):
    cutoff=as_of-timedelta(days=1095)
    counts=Counter()
    invalid=0
    for row in rows:
        if row.get('kaynak')!='Football-Data': continue
        try: day=date.fromisoformat(row['tarih'])
        except (ValueError,KeyError,TypeError):
            invalid+=1; continue
        if cutoff<=day<as_of: counts[row.get('lig_kodu','unknown')]+=1
    return {'as_of':as_of.isoformat(),'window_days':1095,'leagues':dict(sorted(counts.items())), 'count':sum(counts.values()),'invalid_dates':invalid,'public_permission_verified':False,'production_promoted':0,'automated_download_enabled':False,'source_policy':'https://football-data.co.uk/contact.php','status':'HOLD_PUBLIC_USE'}

def eligible_for_public(source, permission_verified=False):
    return source=='OpenFootball' and permission_verified is True
