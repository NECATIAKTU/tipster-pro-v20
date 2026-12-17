"""Audited date-only source provenance; no production promotion or invented kickoff."""
import json
from v20_open_reference import bank
from v20_kabul import read,write,OUT,snapshot_now
MANIFEST={
'ita.2':('it.2',283,928513226,1984746104,'df8043d6833f397cee0668baeee6ac36f1d46598'),
'eng.3':('en.3',261,2002403588,4118973176,'85eff2982c2154ea2ef9ded45dec1d88ac1407d5'),
'eng.4':('en.4',261,140049666,1204622278,'858a30d7661ecab0f390f71c1c3e9bf62ad77684'),
'esp.2':('es.2',115,3688393337,762323681,'ee20d4fc21d0a8df18bba74c2760579bf64a433e'),
'fra.2':('fr.2',107,1821862725,3250259983,'b110df523122f94a721bb9298524352d11a7d11e'),
'sco.1':('sco.1',58,4108235511,737144953,'df63e19c4db53474d1ecb824276f294d6010988a')}
def fingerprint(rows):
    keys=sorted(json.dumps([r[k] for k in ('tarih','ev_sahibi','deplasman','ev_gol','dep_gol')],ensure_ascii=False,separators=(',',':')) for r in rows)
    a,b=2166136261,5381
    for c in '\n'.join(keys):
        a=((a^ord(c))*16777619)&0xffffffff; b=((b*33)^ord(c))&0xffffffff
    return len(keys),a,b

def enrich(rows):
    accepted={}; result=[dict(r) for r in rows]
    for league,(path,n,a,b,sha) in MANIFEST.items():
        subset=[r for r in result if r.get('lig_kodu')==league and r.get('sezon')=='2025-26' and r.get('kaynak')=='OpenFootball']
        ok=fingerprint(subset)==(n,a,b)
        accepted[league]={'matched':ok,'count':len(subset),'blob_sha':sha,'path':f'2025-26/{path}.json','comparison':'two noncryptographic fingerprints of sorted date/team/full-time tuples'}
        if ok:
            for r in subset:
                if r.get('kaynaklar') in (None,['OpenFootball']): r['kaynaklar']=['OpenFootball']
    return result,accepted

def run():
    rows,manifest=enrich(read('v20_data/date_only_reference.json'))
    held=[r for g in read('v20_data/time_variants_stage6.json')+read('v20_data/quarantine.json') for r in g]
    report=bank(rows,read('v20_data/history.json'),held,snapshot_now())
    report['source_audit']=manifest
    write(OUT/'open_verified_stage7.json',report)
    print(report['count'],report['leagues'])
if __name__=='__main__': run()
