"""Observed ESPN single-day soccer query calendar: America/New_York.

Only query dates change; actual kickoffs remain exact UTC instants.
"""
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from v20_kabul import utc
ESPN_ZONE=ZoneInfo('America/New_York')

def provider_day(value):
    stamp=value if isinstance(value,datetime) else utc(value)
    if stamp.tzinfo is None or stamp.utcoffset() is None:raise ValueError("Naive event time")
    return stamp.astimezone(ESPN_ZONE).date()

def provider_days(start,end):
    if start.tzinfo is None or end.tzinfo is None or start>end:raise ValueError('Invalid query window')
    first,last=provider_day(start),provider_day(end)
    return tuple(first+timedelta(days=i) for i in range((last-first).days+1))
