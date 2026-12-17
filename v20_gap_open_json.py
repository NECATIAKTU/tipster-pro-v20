"""Manual CC0 archive acquisition for known competition files. Research only."""
import hashlib,json,urllib.request
from datetime import date
from pathlib import Path
from v20_archive_goal_recovery import FILES,load,prepare,merge,evaluate
from v20_gap_inventory import inventory

LEAGUES={'at.1':'aut.1','be.1':'bel.1','de.1':'ger.1','de.2':'ger.2','en.1':'eng.1','en.2':'eng.2','en.3':'eng.3','en.4':'eng.4','es.1':'esp.1','es.2':'esp.2','fr.1':'fra.1','fr.2':'fra.2','gr.1':'gre.1','it.1':'ita.1','it.2':'ita.2','nl.1':'ned.1','pt.1':'por.1','sco.1':'sco.1','tr.1':'tur.1'}
LEAGUES['br.1']='bra.1'
SEASONS=('2023-24','2024-25','2025-26','2026-27')
CALENDAR_SEASONS=('2023','2024','2025','2026')
def seasons_for(code):
    return CALENDAR_SEASONS if code=='br.1' else SEASONS
BASE='https://raw.githubusercontent.com/openfootball/football.json/master/'
MAX_BYTES=4_000_000

def parse(raw,season,code,cutoff):
    if code not in LEAGUES or season not in seasons_for(code): raise ValueError('unknown source file')
    d=json.loads(raw); rows=[]; rejects=0; pending=0
    path=f'{season}/{code}.json'; sha=hashlib.sha256(raw).hexdigest()
    start=int(season[:4]); end=start+(1 if "-" in season else 0)
    for r in d['matches']:
        try:
            day=date.fromisoformat(r['date']); h=r['team1']; a=r['team2']; score=r.get('score'); ft=score.get('ft') if isinstance(score,dict) else score
            if day>=cutoff or ft is None: pending+=1; continue
            if not start<=day.year<=end or not all(isinstance(t,str) and t.strip() for t in (h,a)) or h.strip().casefold()==a.strip().casefold() or not isinstance(ft,list) or len(ft)!=2 or any(type(x) is not int or not 0<=x<=30 for x in ft): raise ValueError('invalid')
            rows.append(dict(league=LEAGUES[code],match_date=day.isoformat(),home=h,away=a,home_goals=ft[0],away_goals=ft[1],license='CC0-1.0',source='OpenFootball',research_eligible=True,production=False,precision='date',source_path=path,source_sha256=sha))
        except (KeyError,ValueError,TypeError,AttributeError): rejects+=1
    return dict(path=path,sha256=sha,name=d.get('name'),records=rows,rejected=rejects,pending=pending)

# Explicit source-to-central identities, restricted to Brazilian men's Série A research.
BRAZIL_NAMES=dict(zip(
    ('Botafogo FR','CA Mineiro','CA Paranaense','CR Flamengo','CR Vasco da Gama','Chapecoense AF','Clube do Remo','Coritiba FBC','Cruzeiro EC','EC Bahia','EC Vitória','Fluminense FC','Grêmio FBPA','Mirassol FC','RB Bragantino','SC Corinthians Paulista','SC Internacional','SE Palmeiras','Santos FC','São Paulo FC'),
    ('Botafogo','Atlético-MG','Athletico-PR','Flamengo','Vasco da Gama','Chapecoense','Remo','Coritiba','Cruzeiro','Bahia','Vitória','Fluminense','Grêmio','Mirassol','Red Bull Bragantino','Corinthians','Internacional','Palmeiras','Santos','São Paulo')))

GERMANY_NAMES={"1. FC Union Berlin":"Union Berlin", "TSG 1899 Hoffenheim":"TSG Hoffenheim"}
CACHE_FILES=("open_brazil_partial_stage10.json","open_bundesliga_partial_stage10.json")

def cached_archives(root):
    return [json.loads((root/"v20_data"/p).read_text(encoding="utf8")) for p in CACHE_FILES if (root/"v20_data"/p).is_file()]

def align_archive(archive):
    records=[]
    for row in archive['records']:
        r=dict(row)
        mapping={'bra.1':BRAZIL_NAMES,'ger.1':GERMANY_NAMES}.get(r['league'])
        if mapping is not None:
            for side in ('home','away'):
                r['source_'+side]=r[side]
                r[side]=mapping.get(r[side],r[side])
        records.append(r)
    return dict(archive,records=records)

def fetch(path):
    req=urllib.request.Request(BASE+path,headers={'User-Agent':'V20-research'})
    with urllib.request.urlopen(req,timeout=12) as response:
        if not response.geturl().startswith(BASE): raise ValueError('unexpected redirect')
        raw=response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError('source too large')
    return raw

def acquire(root, season, code, cutoff, downloader):
    """Persist validated raw source files; reuse only when network fails."""
    path=f'{season}/{code}.json'
    cache=root/'v20_gap_acquisition'/'raw'/season/(code+'.json')
    try:
        raw=downloader(path)
    except OSError as exc:
        if not cache.is_file(): raise
        raw=cache.read_bytes()
        digest=cache.with_suffix('.sha256').read_text().strip()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError('cache checksum mismatch') from exc
        result=parse(raw,season,code,cutoff)
        result.update(acquisition='cached',network_error=str(exc))
        return result
    if len(raw)>MAX_BYTES: raise ValueError('source too large')
    result=parse(raw,season,code,cutoff)
    # A truncated or empty upstream snapshot must not erase completed history.
    if cache.is_file():
        try:
            previous=cache.read_bytes()
            digest=cache.with_suffix('.sha256').read_text().strip()
            if hashlib.sha256(previous).hexdigest()!=digest:
                raise ValueError('cache checksum mismatch')
            prior=parse(previous,season,code,cutoff)
        except (OSError,ValueError,KeyError,TypeError):
            prior=None
        if prior is not None:
            def keys(archive):
                return {(r['match_date'],r['home'],r['away']) for r in archive['records']}
            missing=keys(prior)-keys(result)
            if missing:
                prior.update(acquisition='cached_regression', missing_from_refresh=len(missing))
                return prior
    cache.parent.mkdir(parents=True,exist_ok=True)
    tmp=cache.with_suffix('.tmp'); tmp.write_bytes(raw); tmp.replace(cache)
    checksum=cache.with_suffix('.sha256'); tmp=checksum.with_suffix('.tmp'); tmp.write_text(result['sha256']); tmp.replace(checksum)
    result['acquisition']='downloaded'
    return result

def restored_archives(root, cutoff):
    """Replay all validated raw archives, even when their league no longer has a gap."""
    raw_dir=root/'v20_gap_acquisition'/'raw'
    archives=[]; errors=[]
    for path in sorted(raw_dir.glob('*/*.json')):
        season=path.parent.name; code=path.stem
        try:
            if code not in LEAGUES or season not in seasons_for(code):
                raise ValueError('unknown source file')
            if path.stat().st_size>MAX_BYTES: raise ValueError('source too large')
            raw=path.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=path.with_suffix('.sha256').read_text().strip():
                raise ValueError('cache checksum mismatch')
            result=parse(raw,season,code,cutoff)
            result['acquisition']='restored'
            archives.append(result)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            errors.append(dict(path=f'{season}/{code}.json',error=str(exc)))
    return archives,errors

def run(root=Path('.'),downloader=fetch):
    bank=json.loads((root/'dunya_veri_merkezi/veri_bankasi.json').read_text()); central=json.loads((root/'v20_data/history.json').read_text()); base,rows,_=prepare(central,bank)
    ext,_=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    for a in cached_archives(root): ext,_=merge(ext,[align_archive(a)],bank)
    opts=dict(relaxed=True,league_days=730,team_days=365)
    cutoff=max(r[0] for r in base)
    restored,restore_errors=restored_archives(root,cutoff)
    baseline,_=evaluate(ext,set(base),**opts)
    ext,restore_counts=merge(ext,[align_archive(a) for a in restored],bank)
    covered,_=evaluate(ext,set(base),**opts); gaps=inventory(ext,set(base)-covered,730,365)
    acquisitions=[]; errors=[]
    for code,league in LEAGUES.items():
        gap=gaps['leagues'].get(league)
        if not gap: continue
        for season in seasons_for(code):
            start=int(season[:4]); end=start+(1 if "-" in season else 0)
            if end<int(gap['from_date'][:4]) or start>int(gap['through_date'][:4]): continue
            path=f'{season}/{code}.json'
            try: acquisitions.append(acquire(root,season,code,cutoff,downloader))
            except (OSError,ValueError,KeyError,TypeError) as e: errors.append(dict(path=path,error=str(e)))
    merged,counts=merge(ext,[align_archive(a) for a in acquisitions],bank); after,_=evaluate(merged,set(base),**opts)
    report=dict(restored_files=len(restored),restore_errors=restore_errors,restore_counts=restore_counts,restored_gain=len(covered-baseline),restored_loss=len(baseline-covered),initial_before=len(baseline),research_only=True,production=False,source=BASE,cutoff=cutoff.isoformat(),files=acquisitions,errors=errors,merge_counts=counts,before=len(covered),after=len(after),gained=len(after-covered),lost=len(covered-after),remaining=inventory(merged,set(base)-after,730,365),baseline_windows=opts,unmapped_leagues=sorted(set(gaps['leagues'])-set(LEAGUES.values())))
    out=root/'v20_gap_acquisition'; out.mkdir(exist_ok=True); tmp=out/'report.tmp'; tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8'); tmp.replace(out/'report.json'); return report
if __name__=='__main__':
    r=run(); print({k:r[k] for k in ('before','after','gained','lost','merge_counts')}); print('files',len(r['files']),'errors',len(r['errors']))
