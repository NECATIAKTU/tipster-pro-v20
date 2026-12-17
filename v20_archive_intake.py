"""Explicitly mapped, research-only archive intake. Never writes production."""
import io, json, zipfile, hashlib
from datetime import date
from pathlib import Path
from v20_open_archive import inspect
from v20_archive_matches import parse_json

def intake(data, mapping, min_date, max_date):
    if min_date > max_date: raise ValueError('invalid date range')
    found=inspect(data); rows={}; conflicts=set(); reports=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for f in found:
            path=f['path']; league=mapping.get(path)
            if not league or not path.lower().endswith('.json'):
                reports.append({'path':path,'status':'unmapped_or_unsupported'}); continue
            raw=z.read(path)
            if hashlib.sha256(raw).hexdigest()!=f['sha256']: raise ValueError('hash mismatch')
            try: result=parse_json(raw,league,path,min_date,max_date)
            except (ValueError,TypeError,KeyError,AttributeError):
                reports.append({'path':path,'status':'invalid_json'}); continue
            reports.append({'path':path,'status':'parsed','records':len(result['records']),'conflicts':result['conflicts'],'rejected':result['rejected'],'unscored':result['unscored']})
            # The existing parser hides conflicted keys; quarantine the entire file if any exist.
            if result['conflicts']: continue
            for r in result['records']:
                k=(r['league'],r['match_date'],r['home'].casefold(),r['away'].casefold())
                if k in rows:
                    old=rows[k]
                    if (old['home_goals'],old['away_goals'])!=(r['home_goals'],r['away_goals']) or (old['half_time'] is not None and r['half_time'] is not None and old['half_time']!=r['half_time']): conflicts.add(k)
                    elif old['half_time'] is None and r['half_time'] is not None: rows[k]=r
                else: rows[k]=r
    return {'records':[r for k,r in rows.items() if k not in conflicts],'files':reports,'cross_file_conflicts':len(conflicts),'archive_sha256':hashlib.sha256(data).hexdigest(),'production':False}

def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('archive',type=Path); p.add_argument('mapping',type=Path); p.add_argument('--from-date',required=True); p.add_argument('--to-date',required=True); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.archive.stat().st_size>40_000_000: raise ValueError('archive too large')
    result=intake(a.archive.read_bytes(),json.loads(a.mapping.read_text()),date.fromisoformat(a.from_date),date.fromisoformat(a.to_date))
    with a.output.open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2)
if __name__=='__main__': main()
