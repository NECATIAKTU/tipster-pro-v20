"""League-scoped, explicitly approved aliases. No fuzzy matching or archive writes."""
from pathlib import Path
from functools import lru_cache
import json

@lru_cache(maxsize=1)
def aliases():
    raw = json.loads((Path(__file__).resolve().parents[1] / 'dogrulanmis_aliaslar.json').read_text(encoding='utf-8'))
    mapping = {league: {k.strip().casefold(): v.strip().casefold() for k,v in pairs.items()} for league,pairs in raw.items()}
    # Reuse only explicit, league-scoped aliases already maintained in the DVM bridge.
    # Do not infer club suffixes or fuzzy matches. Existing approved aliases win.
    extra = json.loads(Path(__file__).with_name('approved_dvm_aliases.json').read_text(encoding='utf-8'))
    for league, pairs in extra.items():
        for source, target in pairs.items():
            mapping.setdefault(league, {}).setdefault(source, target)
    return mapping

def team_key(league, name):
    key = name.strip().casefold()
    mapping = aliases().get(league, {})
    seen = set()
    while key in mapping and mapping[key] != key:
        if key in seen:
            # Keep original matching semantics if alias configuration is defective.
            return name.strip().casefold()
        seen.add(key)
        key = mapping[key]
    return key
