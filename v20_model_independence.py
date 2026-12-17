"""Stage 7 offline model provenance and within-league diversity audit.
Different outputs do not imply independent models. No forecast is modified.
"""
from collections import defaultdict, Counter
from v20_kabul import LINES, read, write, OUT

BASE = ('ZEUS X','ATHENA X','APOLLO X','ODIN X','HADES X')
PROVENANCE = {**{n: ('fixture_model', ()) for n in BASE},
    'CHAOS X': ('ensemble', BASE),
    'PUSULA X': ('league_baseline', ()), 'TEMPO X': ('league_baseline', ()),
    'ATLAS X': ('fixture_model', ()),
    'MATRIX X': ('ensemble', ('PUSULA X','ATLAS X','TEMPO X')),
    'MERSIN': ('ensemble', ('PUSULA X','ATLAS X','TEMPO X')),
    'V18 GOL MODELI': ('fixture_model', ()), 'V19': ('fixture_model', ()),
    'ASLAN': ('fixture_model', ()), 'RADAR X': ('deviation_only', ())}

def audit(data):
    if data.get('production') is not False: raise ValueError('Offline only')
    by = defaultdict(list); seen=set()
    for row in data['rows']:
        if row['id'] in seen: raise ValueError('duplicate fixture')
        seen.add(row['id'])
        league=row['fixture']['lig']
        for name,p in row['predictions'].items():
            if name not in PROVENANCE or name=='RADAR X': raise ValueError('unknown probability engine')
            if p.get('publish') is not False: raise ValueError('publication forbidden')
            values=tuple(round(p['probabilities'][k],8) for k in LINES)
            by[name,league].append(values)
    engines={}
    for name,(role,parents) in PROVENANCE.items():
        groups={}
        for (n,league),vs in sorted(by.items()):
            if n!=name: continue
            counts=Counter(vs)
            groups[league]={'outputs':len(vs),'unique_vectors':len(counts),'largest_identical_group':max(counts.values()),'identical_pairs':sum(c*(c-1)//2 for c in counts.values()),'total_pairs':len(vs)*(len(vs)-1)//2}
        engines[name]={'role':role,'depends_on':list(parents),'outputs':sum(g['outputs'] for g in groups.values()),'leagues':groups}
    return {'production':False,'run_id':data['run_id'],'as_of':data['as_of'],'window':data['window'],'engines':engines,'note':'Repeated vectors may reflect identical input windows; diversity does not prove accuracy. Original models unchanged.'}

if __name__=='__main__':
    write(OUT/'stage7_independence.json',audit(read('v20_data/offline_motor_outputs_180.json')))
