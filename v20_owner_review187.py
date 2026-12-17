"""Explicit review-only scope for previously uncovered owners.

Codes are drawn from existing V20 fixture registry or packaged history.
A code is a candidate route, not proof of source availability.
"""
from motor_ulke_filtresi import sahip

GROUPS = {
    'matrix': ('ita.1','ita.2','bel.1','swe.1','ind.1'),
    'zeus': ('fra.1','fra.2','ned.1','ned.2','sco.1','sco.2','sco.3','aus.1','aus.w.1'),
    'athena': ('bra.1','arg.1','arg.2','arg.3','crc.1','bol.1','uru.1'),
}
OWNERS = {'matrix':'MATRIX X','zeus':'ZEUS X','athena':'ATHENA X'}
CANDIDATES = tuple(code for group in GROUPS.values() for code in group)
OPTIONS = (*GROUPS,'all',*CANDIDATES)

def review_scope(group):
    if group not in OPTIONS: raise ValueError('Invalid owner review scope')
    if len(set(CANDIDATES)) != len(CANDIDATES) or any(sahip(c)!=OWNERS[g] for g,codes in GROUPS.items() for c in codes):
        raise ValueError('Owner review route conflicts with country assignment')
    return CANDIDATES if group=='all' else (group,) if group in CANDIDATES else GROUPS[group]
