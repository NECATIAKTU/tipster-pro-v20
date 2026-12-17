"""Offline special-list candidate adapter. No locks, publication or legacy writes."""
from collections import Counter
import math
from datetime import timedelta
from v20_kabul import OUT, LINES, read, write, utc
from v20_motor_inputs import MotorInputs
from v20_legacy_adapter import team_stats, checked
from gol_modeli import mac_analizi
from top_elit_motoru import rank, calibration


def candidates(gate, ident, days, stats, line_errors=None):
    x=gate.get(ident,days); f=x['fixture']; rows=x['history']; teams=team_stats(rows)
    if len(rows)<30 or any(teams[n]['mac']<5 for n in (f['ev'],f['dep'])): return []
    p=checked(mac_analizi(f['ev'],f['dep'],teams))
    m=dict(id=ident,lig_kodu=f['lig'],lig=f['lig'],ev_sahibi=f['ev'],deplasman=f['dep'],tarih=f['tarih'],olasiliklar={k+'_ust':v for k,v in p.items()},gol_gecmisi={'ev':teams[f['ev']]['son_maclar'],'dep':teams[f['dep']]['son_maclar']})
    out=[]
    for k in LINES[1:]:
        try:
            r=rank(m,float(k),stats)
            if r is None: continue
            if r['id'] != ident or r['cizgi'] != float(k) or r['tarih'] != f['tarih']:
                raise ValueError('Candidate identity mismatch')
            vals=[r[n] for n in ('model_yuzdesi','kalibrasyon_tahmini','elit_puani')]
            if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=100 for v in vals):
                raise ValueError('Invalid candidate values')
            if min(vals[:2])>=65:
                out.append(dict(r,production=False,publish=False,score=None,locked=False))
        except Exception as exc:
            if line_errors is None: raise
            line_errors[k]=type(exc).__name__
    return out


def groups(rows,now,row_errors=None):
    pool=[]
    for index,r in enumerate(rows):
        try:
            if not isinstance(r,dict) or not isinstance(r.get('id'),str) or not r['id'].strip():
                raise ValueError('Invalid candidate identity')
            t=utc(r['tarih'])
            line=r['cizgi']
            vals=[r[n] for n in ('model_yuzdesi','kalibrasyon_tahmini','elit_puani')]
            if isinstance(line,bool) or not isinstance(line,(int,float)) or line not in tuple(map(float,LINES)):
                raise ValueError('Invalid goal line')
            if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=100 for v in vals):
                raise ValueError('Invalid candidate values')
            if now<t<=now+timedelta(days=7) and line>=2.5 and min(vals[:2])>=65:
                pool.append(r)
        except Exception as exc:
            if row_errors is not None: row_errors[str(index)]=type(exc).__name__

    def select(pool,n,excluded=()):
        seen=set(excluded); out=[]
        for r in sorted(pool,key=lambda r:(-r['cizgi'],-r['elit_puani'],r['tarih'],r['id'])):
            if r['id'] not in seen and len(out)<n: out.append(r); seen.add(r['id'])
        return out
    stars={k:select([r for r in pool if r['cizgi']==float(k)],20) for k in LINES[1:]}
    return {'TOP_ELIT':select(pool,20),'YILDIZ':stars,'FIRSAT':select(pool,20,{r['id'] for a in stars.values() for r in a}),'GOL_KESIF':select([r for r in pool if r['cizgi']>=3.5],20)}


def scan(gate, days, stats):
    rows=[]; errors={}; line_errors={}
    for i in sorted(gate.fixtures):
        try:
            issues={}
            rows.extend(candidates(gate,i,days,stats,issues))
            if issues: line_errors[i]=issues
        except Exception as exc:
            errors[i]=f'{type(exc).__name__}: {exc}'
    row_errors={}
    lists=groups(rows,gate.now,row_errors)
    valid=[r for index,r in enumerate(rows) if str(index) not in row_errors]
    return dict(candidate_matches=len({r['id'] for r in valid}),candidate_lines=len(valid),groups=lists,fixture_errors=errors,line_errors=line_errors,row_errors=row_errors)


def main():
    gate=MotorInputs(*[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]); archive=read('v18_dogrulanan_sonuclar.json')
    records=archive if isinstance(archive,list) else next((v for v in archive.values() if isinstance(v,list) and v and isinstance(v[0],dict) and 'mac' in v[0]),[])
    stats=calibration(records,gate.now); windows={}
    for days in (90,150,180):
        windows[str(days)]=scan(gate,days,stats)
    write(OUT/'special_adapter_stage6.json',dict(production=False,live_verified=False,as_of=gate.now.isoformat(),calibration_records=len(records),calibration_buckets=len(stats),windows=windows,note='V18 goal model + original TOP ELIT rank; Gol Kesif is high-line candidate filter, not original live pilot. No score, locks or publication.'))
if __name__=='__main__': main()
