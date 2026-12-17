"""Offline cross-report acceptance; never enables publication."""
import hashlib
from collections import Counter
from v20_kabul import OUT, read, write, utc
from v20_motor_inputs import MotorInputs

def validate(gate, inputs, motors, aslan, legacy, special, history_hash):
    reports=(inputs,motors,aslan,legacy,special)
    if any(r.get('production') is not False or r.get('live_verified') is not False or utc(r['as_of'])!=gate.now for r in reports):
        raise ValueError('Unsafe or inconsistent snapshot')
    n=len(gate.fixtures)
    if inputs['matched']!=n or inputs['history_sha256']!=history_hash: raise ValueError('Input history mismatch')
    windows={'90','150','180'}
    if any(set(r['windows'])!=windows for r in reports[1:]): raise ValueError('Window mismatch')
    for w in windows:
        m,a,l,s=(r['windows'][w] for r in reports[1:]); eligible=inputs['window_minimum_sample'][w]
        if not 0<=eligible<=n or m['fixtures']!=n or l['fixtures']!=n or m['unavailable'].get('DATA',0)!=n-eligible: raise ValueError('Fixture coverage mismatch')
        shared = atlas = tempo = radar = 0
        for ident in gate.fixtures:
            x = gate.get(ident, int(w))
            f = x['fixture']
            rows = x['history']
            common = len(rows) >= 30 and all(
                sum(t in (r['ev'], r['dep']) for r in rows) >= 5
                for t in (f['ev'], f['dep'])
            )
            venue = len(rows) >= 20 and sum(
                r['ev'] == f['ev'] for r in rows
            ) >= 5 and sum(
                r['dep'] == f['dep'] for r in rows
            ) >= 5
            shared += common
            atlas += venue
            tempo += len(rows) >= 30
            radar += common and venue
        if shared != eligible:
            raise ValueError('Shared eligibility mismatch')
        for name, count in m['engine_outputs'].items():
            limit = {'ATLAS X': atlas, 'TEMPO X': tempo}.get(name, shared)
            if type(count) is not int or not 0 <= count <= limit:
                raise ValueError('Motor counts mismatch: ' + name)
        if type(m['radar_outputs']) is not int or not 0 <= m['radar_outputs'] <= radar:
            raise ValueError('Radar counts mismatch')
        if l['engine_outputs'].get('V18 GOL MODELI',0)!=eligible or any(not 0<=v<=n for v in l['engine_outputs'].values()): raise ValueError('Legacy counts mismatch')
        ids=[r['id'] for r in a['rows']]
        if len(ids)!=n or set(ids)!=set(gate.fixtures) or Counter(r['status'] for r in a['rows'])!=a['counts']: raise ValueError('Aslan coverage mismatch')
        if any(r.get('publish',False) for r in a['rows']): raise ValueError('Aslan publication')
        g=s['groups']; stars=g['YILDIZ']; pools=[g['TOP_ELIT'],g['FIRSAT'],g['GOL_KESIF'],*stars.values()]
        for pool in pools:
            if len(pool)>20 or len({r['id'] for r in pool})!=len(pool): raise ValueError('Special list duplicate or capacity')
            for r in pool:
                f=gate.fixtures[r['id']]
                if r['lig']!=f['lig'] or utc(r['tarih'])!=utc(f['tarih']) or r['cizgi']<2.5 or min(r['model_yuzdesi'],r['kalibrasyon_tahmini'])<65 or any(r.get(k) is not False for k in ('production','publish','locked')): raise ValueError('Unsafe special candidate')
        if any(r['cizgi']<3.5 for r in g['GOL_KESIF']) or {r['id'] for r in g['FIRSAT']} & {r['id'] for pool in stars.values() for r in pool}: raise ValueError('Special group mismatch')
    return dict(production=False,live_verified=False,as_of=gate.now.isoformat(),history_sha256=history_hash,fixtures=n,status='PASSED_OFFLINE_CONTRACT',publication_blocked=True)

def main():
    gate=MotorInputs(*[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]); reports=[read('v20_data/'+n+'.json') for n in ('motor_inputs_stage6','motor_execution_stage6','aslan_stage6','legacy_adapter_stage6','special_adapter_stage6')]
    write(OUT/'joint_motor_stage6.json',validate(gate,*reports,hashlib.sha256((OUT/'history.json').read_bytes()).hexdigest()))
if __name__=='__main__': main()
