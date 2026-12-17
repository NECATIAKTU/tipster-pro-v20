"""Read-only offline adapters for original V18 goal model and V19 forecast."""
from collections import defaultdict, Counter
import math
from gol_modeli import bos_takim, mac_analizi
from v19_motor.v19_core.engine import sanitize, forecast
from v20_kabul import OUT, LINES, read, write, utc
from v20_motor_inputs import MotorInputs


def team_stats(rows):
    teams=defaultdict(bos_takim)
    for r in sorted(rows,key=lambda r:utc(r['tarih'])):
        for side,other,venue in [('ev','dep','ev'),('dep','ev','dep')]:
            t=teams[r[side]]; g=r[side+'_gol']; c=r[other+'_gol']
            for k,v in [('mac',1),('attigi',g),('yedigi',c),(venue+'_mac',1),(venue+'_attigi',g),(venue+'_yedigi',c)]: t[k]+=v
            t['son_maclar'].append((g,c))
    return teams


def v19_row(r):
    out=dict(tarih=r['tarih'],lig_kodu=r['lig'],ev_sahibi=r['ev'],deplasman=r['dep'])
    if 'ev_gol' in r: out.update(ev_gol=r['ev_gol'],dep_gol=r['dep_gol'])
    return out


def checked(p):
    out={k:p[k+'_ust'] for k in LINES}; vals=list(out.values())
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=100 for v in vals) or any(a<b for a,b in zip(vals,vals[1:])): raise ValueError('invalid probability vector')
    return out


def execute(gate, ident, days):
    data=gate.get(ident,days); f=data['fixture']; rows=data['history']; result={'predictions':{},'unavailable':{},'production':False}
    try:
        teams=team_stats(rows)
        if len(rows)>=30 and all(teams[n]['mac']>=5 for n in (f['ev'],f['dep'])):
            p=mac_analizi(f['ev'],f['dep'],teams)
            result['predictions']['V18 GOL MODELI']={'probabilities':checked(p),'score':None,'publish':False}
        else: result['unavailable']['V18 GOL MODELI']='Insufficient history'
    except Exception as exc:
        result['unavailable']['V18 GOL MODELI']=f"{type(exc).__name__}: {exc}"
    try:
        events,issues=sanitize([v19_row(r) for r in rows])
        if issues: raise ValueError('unexpected canonical history issue')
        p=forecast(events,v19_row(f))
        if p['durum']=='MODEL_HESAPLANDI': result['predictions']['V19']={'probabilities':checked(p['olasiliklar']),'score':None,'publish':False}
        else: result['unavailable']['V19']=p['neden']
    except Exception as exc:
        result['unavailable']['V19']=f"{type(exc).__name__}: {exc}"
    return result


def scan(gate, days):
    counts=Counter(); missing=Counter(); errors={}
    for i in sorted(gate.fixtures):
        try:
            r=execute(gate,i,days)
            counts.update(r['predictions'].keys()); missing.update(r['unavailable'].keys())
        except Exception as exc:
            errors[i]=f'{type(exc).__name__}: {exc}'
            missing.update(('V18 GOL MODELI','V19'))
    return dict(fixtures=len(gate.fixtures),engine_outputs=dict(counts),unavailable=dict(missing),fixture_errors=errors)


def main():
    gate=MotorInputs(*[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]); windows={}
    for days in (90,150,180):
        windows[str(days)]=scan(gate,days)
    write(OUT/'legacy_adapter_stage6.json',dict(production=False,live_verified=False,as_of=gate.now.isoformat(),windows=windows,not_connected=['V18 production runner','TOP ELIT','Yildiz/Firsat/Gol Kesif production','V19 production publishing'],note='Original math only; no score or locked pick fabricated.'))

if __name__=='__main__': main()
