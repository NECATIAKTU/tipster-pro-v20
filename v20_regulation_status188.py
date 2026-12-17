"""Exact completed regulation-time statuses from ESPN scoreboard and summary."""
import re
FINAL_NAMES=frozenset(('STATUS_FINAL','STATUS_FULL_TIME'))
IRREGULAR=re.compile(r'\b(aet|pen|pens|extra time|penalt\w*|shootout|abandoned|cancelled|canceled|awarded|forfeit)\b')

def regulation_final(status):
    if not isinstance(status,dict) or not isinstance(status.get('type'),dict):return False
    t=status['type']
    if t.get('completed') is not True or t.get('name') not in FINAL_NAMES:return False
    if 'state' in t and t['state']!='post':return False
    if 'period' in status and (type(status['period']) is not int or status['period']!=2):return False
    details=' '.join(str(t.get(key,'')) for key in ('detail','shortDetail','description')).lower()
    return not IRREGULAR.search(details)
