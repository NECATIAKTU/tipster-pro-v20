"""Isolated research download; never writes production or locked predictions."""
import argparse, json, hashlib, tempfile
from pathlib import Path
from v20_openplay_audit import audit

def collect(op, season, out):
    if season not in ('2024/25','2025/26'): raise ValueError('unsupported season')
    matches=op.matches('eng',season)
    shots=op.shots('eng',season)
    if not {'match_id'}.issubset(matches.columns) or not {'match_id','xg'}.issubset(shots.columns): raise ValueError('unexpected schema')
    if matches.empty or shots.empty or matches.match_id.isna().any() or matches.match_id.duplicated().any(): raise ValueError('invalid match table')
    if shots.match_id.isna().any() or not set(shots.match_id).issubset(set(matches.match_id)): raise ValueError('unmatched shots')
    x=shots.xg.dropna()
    if x.empty or not x.between(0,1).all(): raise ValueError('invalid xG')
    out=Path(out)
    if out.exists(): raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)/'data';stage.mkdir()
        for name,frame in [('matches',matches),('shots',shots)]: frame.to_csv(stage/(name+'.csv'),index=False)
        report={'source':'openplay (Noah Bair)','license':'CC BY 4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','source_url':'https://github.com/nlbair/openplay','season':season,'competition':'eng','matches':len(matches),'shots':len(shots),'shots_with_xg':len(x),'matches_with_xg':int(shots.loc[shots.xg.notna(),'match_id'].nunique()),'research_only':True,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in stage.glob('*.csv')}}
        (stage/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        audit(stage)
        stage.rename(out)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--season',choices=['2024/25','2025/26'],required=True);a=p.parse_args()
    import openplay as op
    print(json.dumps(collect(op,a.season,Path('openplay_research')/a.season.replace('/','-')),indent=2))
