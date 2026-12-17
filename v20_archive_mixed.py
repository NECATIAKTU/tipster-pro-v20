"""Mixed archive research intake. Explicit path/league/season mapping only."""
import io, zipfile, hashlib
from v20_open_archive import inspect
from v20_archive_matches import parse_json
from v20_football_txt import parse

def intake_mixed(data, mapping, min_date, max_date):
    if min_date > max_date: raise ValueError('invalid date range')
    found=inspect(data); rows={}; conflicts=set(); reports=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if len(z.namelist()) != len(set(z.namelist())): raise ValueError('duplicate archive paths')
        for f in found:
            path=f['path']; spec=mapping.get(path)
            if not isinstance(spec,dict) or not isinstance(spec.get('league'),str) or not spec['league'].strip():
                reports.append(dict(path=path,status='unmapped')); continue
            league=spec['league']; raw=z.read(path)
            if hashlib.sha256(raw).hexdigest()!=f['sha256']: raise ValueError('hash mismatch')
            try:
                if path.lower().endswith('.json'):
                    result=parse_json(raw,league,path,min_date,max_date)
                else:
                    years=spec.get('season_years')
                    if not isinstance(years,list) or not 1<=len(years)<=2 or any(type(y)!=int or not 1900<=y<=2100 for y in years) or (len(years)==2 and years[1]!=years[0]+1): raise ValueError('explicit season required')
                    result=parse(raw.decode('utf-8-sig'),league,years,path)
                if result['conflicts']:
                    # Fail closed: no partial publication of a conflicted file or batch.
                    return dict(records=[],files=reports+[dict(path=path,status='internal_conflict')],cross_file_conflicts=0,blocked=True,production=False)
            except (ValueError,TypeError,KeyError,AttributeError):
                reports.append(dict(path=path,status='invalid')); continue
            count=0
            for r in result['records']:
                if not min_date.isoformat()<=r['match_date']<=max_date.isoformat(): continue
                ht=r['half_time']; ft=[r['home_goals'],r['away_goals']]
                r['second_half']=None if ht is None else [ft[0]-ht[0],ft[1]-ht[1]]
                k=(league,r['match_date'],r['home'].strip().casefold(),r['away'].strip().casefold())
                if k in rows:
                    old=rows[k]; oldft=[old['home_goals'],old['away_goals']]
                    if oldft!=ft or (old['half_time'] is not None and ht is not None and old['half_time']!=ht): conflicts.add(k)
                    elif old['half_time'] is None and ht is not None: rows[k]=r
                else: rows[k]=r
                count+=1
            reports.append(dict(path=path,status='parsed',records=count,rejected=result.get('rejected',len(result.get('rejected_lines',[]))),unscored=result['unscored']))
    return dict(records=[r for k,r in rows.items() if k not in conflicts],files=reports,cross_file_conflicts=len(conflicts),blocked=False,archive_sha256=hashlib.sha256(data).hexdigest(),production=False)
