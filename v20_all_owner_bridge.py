"""Offline owner-scoped bridge; no changes to original engines or publication."""
from collections import Counter
from unittest.mock import patch
from v20_motor_bank_adapter import MotorBankAdapter
from v20_global_data_hub import build
from v20_kabul import utc, norm, OUT, write
from v20_replay import adapter as olympus_adapter
from v20_motor_execution import vector
from motor_ulke_filtresi import DAGILIM, sahip
from mersin_lab import motorlar as mm
from olympus_lab import engine_manager as om
from olympus_lab.features import build_features
from olympus_lab.health import check_prediction
from v20_aslan import predict as aslan


def deliver(bank, motor, fixture, cutoff, days=180):
    if sahip(fixture['lig']) != motor or motor not in DAGILIM:
        raise ValueError('owner mismatch')
    if cutoff > utc(fixture['tarih']).date().isoformat():
        raise ValueError('future cutoff')
    rows=bank.get(motor,fixture['lig'],cutoff,days)
    h=[r for r in rows if norm(r['ev'])==norm(fixture['ev'])]
    a=[r for r in rows if norm(r['dep'])==norm(fixture['dep'])]
    result=dict(history=len(rows),status='INSUFFICIENT',production=False,publish=False)
    if motor in ('PUSULA X','ATLAS X','TEMPO X','MATRIX X'):
        if motor=='PUSULA X': p=mm.pusula(rows)
        elif motor=='ATLAS X': p=mm.atlas(rows,h,a)
        elif motor=='TEMPO X': p=mm.tempo(rows)
        else: p=mm.matrix([mm.pusula(rows),mm.atlas(rows,h,a),mm.tempo(rows)])
        if p is not None: result.update(status='CALCULATED',probabilities=vector(p))
    else:
        # Date-only records use end-of-day UTC as a conservative bound, not a real kickoff.
        dated=[dict(r,tarih=r['match_date']+'T23:59:59+00:00') for r in rows]
        if motor=='ASLAN':
            p=aslan(fixture,dated)
            if p['status']=='OK': result.update(status='CALCULATED',probabilities=p['probabilities'])
        elif motor in om.BASE_MODELS:
            if len(rows)<30 or min(sum(norm(n) in (norm(r['ev']),norm(r['dep'])) for r in rows) for n in (fixture['ev'],fixture['dep']))<5: return result
            history=[dict(olympus_adapter(r),date_only=True,kickoff=None) for r in dated]
            with patch('olympus_lab.features.deep_context',side_effect=ValueError('OFFLINE_EXTERNAL_DISABLED')):
                features=build_features(history,olympus_adapter(fixture,False))
            p=om.BASE_MODELS[motor].calculate(features,None)
            if p['engine']!=motor or not check_prediction(p): raise ValueError('invalid prediction')
            result.update(status='CALCULATED',probabilities={k:100*v for k,v in p['probabilities'].items()})
    return result


def main():
    cutoff='2026-12-14'; bank=MotorBankAdapter(build(cutoff)['records']); counts={m:Counter() for m in DAGILIM}
    # Historical targets, not live fixtures. Strict prior-day history only.
    for (motor,league), group in bank.feed.index.items():
        targets=sorted(group)[-10:]
        for d,h,a in targets:
            if str(d)>=cutoff: continue
            f=dict(lig=league,ev=h,dep=a,tarih=str(d)+'T00:00:00+00:00')
            c=counts[motor]; c['targets']+=1
            try: c[deliver(bank,motor,f,str(d))['status']]+=1
            except Exception as exc: c['ERROR:'+type(exc).__name__]+=1
    report=dict(production=False,publish=False,mode='historical_smoke_test',motors={m:dict(c) for m,c in counts.items()})
    write(OUT/'stage165_all_owner_bridge.json',report); print(report)
if __name__=='__main__': main()
