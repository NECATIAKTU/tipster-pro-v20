"""V20 local acceptance tools. No network, no legacy writes."""
import json, math, os, tempfile, unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from functools import lru_cache
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'v20_data'
from v20_goal_choice import LINES, choose
def read(p): return json.loads((ROOT/p).read_text(encoding='utf-8'))
@lru_cache(maxsize=32768)
def utc(s):
    d=datetime.fromisoformat(s.replace('Z','+00:00'))
    if d.tzinfo is None: raise ValueError('UTC offset required')
    return d.astimezone(timezone.utc)
def snapshot_now():
    value=os.environ.get("V20_SNAPSHOT_UTC")
    return utc(value) if value else datetime.now(timezone.utc)
@lru_cache(maxsize=32768)
def norm(s): return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
            temp=f.name
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False); f.flush(); os.fsync(f.fileno())
        os.replace(temp,path)
        fd=os.open(path.parent,os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    finally:
        if temp is not None and os.path.exists(temp): os.unlink(temp)
def normalize(r,source):
    league=r.get('lig_kodu') or r.get('lig'); home=r.get('ev_sahibi') or r.get('ev'); away=r.get('deplasman') or r.get('dep')
    if not all(isinstance(x,str) and x.strip() for x in (league,home,away)) or norm(home)==norm(away): raise ValueError('teams')
    from v20_team_identity import canonical
    home,away=canonical(league,home),canonical(league,away)
    if norm(home)==norm(away): raise ValueError('same canonical team')
    date=utc(r['tarih']); h,a=r['ev_gol'],r['dep_gol']
    if any(type(x) is not int or not 0<=x<=30 for x in (h,a)): raise ValueError('score')
    return dict(lig=league,ev=home,dep=away,tarih=date.isoformat(),ev_gol=h,dep_gol=a,kaynaklar=[source])
def key(r): return (r['lig'],r['tarih'],norm(r['ev']),norm(r['dep']))
def merge(inputs,now):
    rows={}; quarantine={}; rejected=Counter()
    for source,records in inputs:
        for raw in records:
            try:
                r=normalize(raw,source)
                if utc(r['tarih'])>=now: raise ValueError('future')
                k=key(r)
                if k in quarantine: continue
                if k in rows:
                    old=rows[k]
                    if (old['ev_gol'],old['dep_gol'])!=(r['ev_gol'],r['dep_gol']):
                        quarantine[k]=[rows.pop(k),r]; continue
                    old['kaynaklar']=sorted(set(old['kaynaklar']+r['kaynaklar']))
                else: rows[k]=r
            except (ValueError,TypeError,KeyError,AttributeError) as e: rejected[str(e)]+=1
    return sorted(rows.values(),key=key),list(quarantine.values()),dict(rejected)
def isolate_time_variants(rows):
    """Do not double count same-day fixtures with conflicting kickoff times.
    Preserve every variant for later provider verification; never guess a time.
    """
    groups=defaultdict(list)
    for r in rows:
        k=key(r)
        groups[(k[0],utc(k[1]).date().isoformat(),k[2],k[3])].append(r)
    held=[v for v in groups.values() if len({utc(r['tarih']) for r in v})>1]
    blocked={key(r) for v in held for r in v}
    return [r for r in rows if key(r) not in blocked],held

def pick(prob):
    return choose(prob)
def lock(archive,engine,match_id,kickoff,prob,now,score=None):
    if any(not isinstance(v,str) or not v.strip() or '|' in v for v in (engine,match_id)):
        raise ValueError('invalid lock identity')
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('aware lock time required')
    kickoff_utc=utc(kickoff)
    k=engine+'|'+match_id
    if k in archive:
        prior=archive[k]
        if prior['engine']!=engine or prior['id']!=match_id or utc(prior['kickoff'])!=kickoff_utc:
            raise ValueError('lock identity or kickoff conflict')
        return prior
    if kickoff_utc<=now: raise ValueError('late lock')
    choice=pick(prob)
    archive[k]=dict(engine=engine,id=match_id,kickoff=kickoff_utc.isoformat(),locked_at=now.astimezone(timezone.utc).isoformat(),choice=choice,probabilities=dict(prob),score=None)
    return archive[k]

def audit():
    now=snapshot_now()
    dvm=read('dunya_veri_merkezi/veri_bankasi.json'); mapping=read('dunya_veri_merkezi/lig_haritasi.json'); catalog=read('dvm_world_catalog_v1.json')
    from v20_dvm_gate import blocked_keys, is_blocked
    blocked=blocked_keys(dvm)
    safe_history=[r for ident,r in dvm['gecmis'].items() if not is_blocked(ident,r,blocked) and r.get('durum')=='FINISHED']
    date_only=[r for r in safe_history if isinstance(r.get('tarih'),str) and len(r['tarih'])==10]
    write(OUT/'date_only_reference.json',date_only)
    rows,conflicts,rejected=merge([('DVM',[r for r in safe_history if len(r.get('tarih',''))!=10]),('MERSIN',read('mersin_lab/mersin_kalici_arsiv.json')['maclar']),('V18_ESPN',read('gol_veri_bankasi_v2.json')['maclar'])],now)
    rows=[r for r in rows if not is_blocked(None,r,blocked)]
    rows,time_variants=isolate_time_variants(rows)
    write(OUT/'time_variants_stage6.json',time_variants)
    counts=Counter(r['lig'] for r in rows)
    from fikstur_yeni import LIGLER
    codes=set(LIGLER)|{x['kod'] for x in mapping['ligler']}|{x['kod'] for x in catalog['adaylar']}|set(counts)
    leagues=[dict(kod=k,gecmis=counts[k],dvm_eslesme=k in mapping['kaynak_eslestirmeleri'],espn_tanim=k in LIGLER,canli='DOGRULANMADI') for k in sorted(codes)]
    # Historical window coverage only; not a model accuracy backtest.
    windows={str(n):dict(Counter(r['lig'] for r in rows if utc(r['tarih'])>=now-timedelta(days=n))) for n in (90,150,180)}
    report=dict(version='V20-LOCAL',generated=now.isoformat(),production=False,dvm_blocked_keys=len(blocked),history=len(rows),date_only_reference=len(date_only),conflicts=len(conflicts),time_variant_groups=len(time_variants),time_variant_rows=sum(map(len,time_variants)),rejected=rejected,leagues=leagues,window_coverage=windows,live_verified=False)
    write(OUT/'history.json',rows); write(OUT/'quarantine.json',conflicts); write(OUT/'audit.json',report)
    if not (OUT/'locks.json').exists(): write(OUT/'locks.json',{})
    return report
if __name__=='__main__':
    r=audit(); print(json.dumps({k:v for k,v in r.items() if k not in ('leagues','window_coverage')},ensure_ascii=False))
