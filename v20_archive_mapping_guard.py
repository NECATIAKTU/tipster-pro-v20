"""Validate explicit research mappings before intake; never write production data."""
import re
from v20_open_archive import inspect, COUNTRIES
from v20_archive_manual import run

def guarded_run(data, mapping, start, end):
    if not isinstance(mapping, dict):
        raise ValueError('mapping must be an object')
    discovered = {f['path'].split('/', 1)[1]: f for f in inspect(data)}
    for path, spec in mapping.items():
        if path not in discovered or not isinstance(spec, dict):
            raise ValueError('unknown path or invalid specification')
        f = discovered[path]
        league = spec.get('league', '')
        if not isinstance(league, str) or not re.fullmatch(re.escape(COUNTRIES[f['country']])+r'\.[1-9][0-9]*', league):
            raise ValueError('country/league mismatch: '+path)
        if path.lower().endswith('.txt'):
            years = spec.get('season_years')
            if not isinstance(years, list) or not 1 <= len(years) <= 2 or any(type(y) is not int or not 1900 <= y <= 2100 for y in years) or (len(years)==2 and years[1]!=years[0]+1):
                raise ValueError('invalid explicit season: '+path)
    result = run(data, mapping, start, end)
    if any(f['status']=='invalid' for f in result['files']):
        result['records'] = []
        result['status'] = 'blocked'
    return result
