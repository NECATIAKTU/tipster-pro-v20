"""Offline execution of original Olympus and Mersin mathematics on shared inputs."""
import math
from unittest.mock import patch
from v20_motor_inputs import MotorInputs
from v20_kabul import OUT, read, write, LINES
from olympus_lab.engine_manager import run_match
from mersin_lab import motorlar as mm


def vector(values):
    v=list(values)
    if len(v)!=6 or any(type(x) not in (int,float) or not 0<=x<=1 or not math.isfinite(x) for x in v) or any(a+1e-9<b for a,b in zip(v,v[1:])):
        raise ValueError('Invalid probability vector')
    return dict(zip(LINES,[100*x for x in v]))


def score_vector(value):
    if not isinstance(value, (list, tuple)) or len(value)!=2 or any(type(x) is not int or x<0 for x in value):
        raise ValueError("Invalid score vector")
    return list(value)

def execute(gate, ident, days):
    x=gate.get(ident,days); f=x['fixture']; rows=x['history']
    result=dict(id=ident,window=days,production=False,history_n=len(rows),predictions={},unavailable={})
    h=[r for r in rows if r['ev']==f['ev']]; a=[r for r in rows if r['dep']==f['dep']]
    if len(rows)<30 or any(sum(n in (r['ev'],r['dep']) for r in rows)<5 for n in (f['ev'],f['dep'])):
        result['unavailable']['DATA']='Insufficient history'
        # ATLAS has its own 20 league / 5 venue history contract.
        # Do not lower any other engine's existing shared gate.
        if len(rows)>=20 and len(h)>=5 and len(a)>=5:
            try:
                p=mm.atlas(rows,h,a)
                if p is not None:
                    result['predictions']['ATLAS X']=dict(probabilities=vector(p),score=None,publish=False)
                else:
                    result['unavailable']['ATLAS X']='Insufficient history'
            except Exception as exc:
                result['unavailable']['ATLAS X']='ENGINE_ERROR:' + type(exc).__name__
        # TEMPO is a league-only distribution, not a team-specific prediction.
        # Preserve its research output even when the shared team gate fails.
        if len(rows)>=30:
            try:
                p=mm.tempo(rows)
                if p is not None:
                    result['predictions']['TEMPO X']=dict(probabilities=vector(p),score=None,publish=False,scope='league_only',team_history_insufficient=True)
                else:
                    result['unavailable']['TEMPO X']='Insufficient history'
            except Exception as exc:
                result['unavailable']['TEMPO X']='ENGINE_ERROR:' + type(exc).__name__
        return result
    def failed(name, exc):
        result['unavailable'][name] = 'ENGINE_ERROR:' + type(exc).__name__

    try:
        with patch('olympus_lab.features.deep_context',side_effect=ValueError('OFFLINE_EXTERNAL_DISABLED')):
            olympus=run_match(x['olympus_history'],x['olympus_fixture'])
        result['unavailable'].update(olympus['errors'])
        for n,p in olympus['predictions'].items():
            try:
                result['predictions'][n]=dict(probabilities=vector(p['probabilities'][k] for k in LINES),score=None,publish=False)
            except Exception as exc:
                failed(n, exc)
    except Exception as exc:
        failed('OLYMPUS', exc)

    def evaluate(name, fn):
        try:
            p=fn()
            if p is None:
                result['unavailable'][name]='Insufficient history'
                return None
            p=list(p)
            result['predictions'][name]=dict(probabilities=vector(p),score=None,publish=False)
            return p
        except Exception as exc:
            failed(name, exc)
            return None

    parts={'PUSULA X':evaluate('PUSULA X',lambda: mm.pusula(rows)),
           'ATLAS X':evaluate('ATLAS X',lambda: mm.atlas(rows,h,a)),
           'TEMPO X':evaluate('TEMPO X',lambda: mm.tempo(rows))}
    parts['MATRIX X']=evaluate('MATRIX X',lambda: mm.matrix(list(parts.values())))
    evaluate('MERSIN',lambda: mm.mersin([parts[k] for k in ('PUSULA X','ATLAS X','TEMPO X')]))
    try:
        result['radar']=mm.radar(rows,h,a)
    except Exception as exc:
        failed('RADAR', exc)
        result['radar']=None
    return result


def summarize(gate):
    from collections import Counter
    windows={}
    for days in (90,150,180):
        rows=[]
        failures={}
        for ident in sorted(gate.fixtures):
            try:
                rows.append(execute(gate,ident,days))
            except Exception as exc:
                failures[ident]='INPUT_OR_EXECUTION_ERROR:' + type(exc).__name__
                rows.append(dict(predictions={},unavailable={'FIXTURE_ERROR':failures[ident]}))
        counts=Counter(n for r in rows for n in r['predictions']); missing=Counter(n for r in rows for n in r['unavailable'])
        windows[str(days)]=dict(fixtures=len(rows),engine_outputs=dict(counts),unavailable=dict(missing),radar_outputs=sum(r.get('radar') is not None for r in rows),fixture_errors=failures)
    return windows

def main():
    gate=MotorInputs(*[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')])
    windows=summarize(gate)
    write(OUT/'motor_execution_stage6.json',dict(production=False,live_verified=False,as_of=gate.now.isoformat(),windows=windows,separate_offline_report='aslan_stage6.json',not_connected=['Legacy production runners','V18 main engines','V19 engines']))
if __name__=='__main__': main()
