"""Explicit league-scoped aliases, shared by history and fixture gates."""
import json
from pathlib import Path
from functools import lru_cache

@lru_cache(maxsize=1)
def approved():
    return json.loads(Path(__file__).with_name('dogrulanmis_aliaslar.json').read_text(encoding='utf-8'))

def canonical(league, name, aliases=None):
    mapping=(approved() if aliases is None else aliases).get(league,{})
    seen=set()
    while name in mapping:
        if name in seen: raise ValueError('alias cycle')
        seen.add(name); name=mapping[name]
    return name
