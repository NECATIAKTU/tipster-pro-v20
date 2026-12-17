"""Per-match xG coverage, research only; never infer missing shots as zero."""
import argparse,csv,json,math,os,tempfile
from pathlib import Path
from v20_openplay_audit import audited_tables

def coverage(folder):
    folder=Path(folder)
    summary,tables=audited_tables(folder)
    stats={r['match_id']:[0,0,[]] for r in tables['matches']}
    for r in tables['shots']:
        a=stats[r['match_id']];a[0]+=1
        if r['xg'].strip():
            a[1]+=1;a[2].append(float(r['xg']))
    rows=[]
    for key,(n,v,values) in stats.items():
        status='NO_SHOTS' if n==0 else 'NO_XG' if v==0 else 'PARTIAL' if v<n else 'OBSERVED_COMPLETE'
        rows.append({'match_id':key,'observed_shots':n,'shots_with_xg':v,'status':status,'observed_total_xg':math.fsum(values) if status=='OBSERVED_COMPLETE' else None})
    return {'research_only':True,'warning':'Completeness refers to supplied shot rows, not proof of full match coverage. Not a pre-match feature.','summary':summary,'matches':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder');a=p.parse_args();result=coverage(a.folder)
    target=Path(a.folder)/'coverage.json'
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=target.parent,delete=False) as f:
        json.dump(result,f,indent=2,allow_nan=False);tmp=f.name
    os.replace(tmp,target)
