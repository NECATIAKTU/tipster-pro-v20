"""Audit missing samples using only verified pre-snapshot history. Shadow only."""
from collections import Counter
from datetime import timedelta
from v20_kabul import utc, read, write, OUT
from v20_motor_inputs import MotorInputs
from v20_pusula_v3 import predict

def sample_reason(f, rows):
    if len(rows)<30: return 'league_sample_short'
    counts=[sum(f[k] in (r['ev'],r['dep']) for r in rows) for k in ('ev','dep')]
    if min(counts)<5: return 'team_sample_short'
    return 'sufficient'

def audit_fixture(gate, ident):
    x=gate.get(ident,180); f=x['fixture']; reason=sample_reason(f,x['history'])
    result=dict(reason=reason, recovered=False, publish=False, locked=False)
    if reason=='sufficient': return result
    # Expand only from existing verified same-league records; never infer missing goals.
    for days in (270,365):
        start=utc(f['tarih'])-timedelta(days=days)
        rows=[r for r in gate.history[f['lig']] if start<=utc(r['tarih'])<gate.now and utc(r['tarih'])<utc(f['tarih'])]
        if sample_reason(f,rows)!='sufficient': continue
        p=predict(f,rows,days,.2)
        if p is not None:
            result.update(recovered=True,window=days,history_count=len(rows),shadow_prediction=p); break
    return result

def main():
    gate=MotorInputs(*(read('v20_data/'+n) for n in ('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))
    rows={i:audit_fixture(gate,i) for i in sorted(gate.fixtures)}
    counts=Counter(r['reason'] for r in rows.values()); recovered=Counter(r['window'] for r in rows.values() if r['recovered'])
    report=dict(n=len(rows),counts=dict(counts),recovered=dict(recovered),production=False,rows=rows)
    write(OUT/'stage7_pusula_data_recovery.json',report); print(counts,recovered)
if __name__=='__main__': main()
