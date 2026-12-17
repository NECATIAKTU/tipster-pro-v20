"""Offline audit of research exports. No production writes."""
import csv, hashlib, json, math, argparse, io, re, unicodedata
from pathlib import Path
from decimal import Decimal, InvalidOperation

def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result

def _invalid_constant(value):
    raise ValueError('invalid JSON constant: ' + value)

def _finite_json_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError('nonfinite JSON number: ' + value)
    return result

def _control(value):
    return any(unicodedata.category(c) in ('Cc', 'Cf') for c in value)

_XG_NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')

def audited_tables(folder):
    folder=Path(folder)
    report=json.loads((folder/'report.json').read_text(encoding='utf-8'), object_pairs_hook=_unique_object, parse_constant=_invalid_constant, parse_float=_finite_json_float)
    if not isinstance(report, dict): raise ValueError('invalid report object')
    hashes=report.get('sha256')
    if not isinstance(hashes, dict) or set(hashes)!={'matches.csv','shots.csv'} or any(not isinstance(h,str) or len(h)!=64 or any(c not in '0123456789abcdef' for c in h) for h in hashes.values()):
        raise ValueError('invalid checksum manifest')
    if report.get('research_only') is not True or report.get('season') not in ('2024/25','2025/26') or report.get('competition')!='eng':
        raise ValueError('invalid research metadata')
    for key in ('matches', 'shots', 'shots_with_xg', 'matches_with_xg'):
        if type(report.get(key)) is not int or report[key] <= 0:
            raise ValueError('invalid research count: ' + key)
    tables={}
    for name in ('matches','shots'):
        p=folder/(name+'.csv')
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=hashes[p.name]: raise ValueError('checksum mismatch')
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''),strict=True)
        fields=reader.fieldnames or []
        required={'match_id'} if name=='matches' else {'match_id','xg'}
        if not required.issubset(fields) or len(fields)!=len(set(fields)) or any(not f.strip() or f != f.strip() or _control(f) for f in fields): raise ValueError('invalid CSV schema')
        tables[name]=list(reader)
        if any(None in row or any(v is None for v in row.values()) for row in tables[name]): raise ValueError('invalid CSV row width')
        if len(tables[name])!=report[name]: raise ValueError('row count mismatch')
    ids=[r['match_id'] for r in tables['matches']]
    if not ids or any(not i.strip() or i!=i.strip() or _control(i) for i in ids) or len(ids)!=len(set(ids)): raise ValueError('invalid match IDs')
    stats={i:[0,0] for i in ids}
    seen_shots=set()
    for r in tables['shots']:
        if r['match_id'] not in stats: raise ValueError('unknown match')
        if 'shot_id' in r:
            shot=r['shot_id']
            if not shot.strip() or shot != shot.strip() or _control(shot):
                raise ValueError('invalid shot ID')
            key=(r['match_id'],shot)
            if key in seen_shots: raise ValueError('duplicate shot ID within match')
            seen_shots.add(key)
        a=stats[r['match_id']]; a[0]+=1
        if _control(r['xg']): raise ValueError('invalid xG control character')
        if r['xg'].strip():
            if not _XG_NUMBER.fullmatch(r['xg'].strip()): raise ValueError('invalid xG numeric syntax')
            try:
                exact = Decimal(r['xg'].strip())
                if not exact.is_finite() or not 0 <= exact <= 1:
                    raise ValueError('invalid xG')
            except InvalidOperation as exc:
                raise ValueError('invalid xG decimal') from exc
            x = float(exact)
            if exact != 0 and x == 0:
                raise ValueError('xG underflows floating point')
            a[1]+=1
    valid=sum(a[1] for a in stats.values()); covered=sum(a[1]>0 for a in stats.values())
    if valid!=report['shots_with_xg'] or covered!=report['matches_with_xg']: raise ValueError('coverage mismatch')
    summary={'matches':len(ids),'shots':len(tables['shots']),'shots_with_xg':valid,'missing_xg_shots':len(tables['shots'])-valid,'matches_with_complete_shot_xg':sum(a[0]>0 and a[0]==a[1] for a in stats.values()),'matches_without_xg':len(ids)-covered,'research_only':True}

    return summary,tables

def audit(folder):
    return audited_tables(folder)[0]

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder');a=p.parse_args();print(json.dumps(audit(a.folder),indent=2))
