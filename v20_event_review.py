"""Trace quarantined kickoff variants to exact provider IDs, without guessing dates."""
from collections import defaultdict
from v20_kabul import read, write, OUT, normalize, key, snapshot_now

def review(groups, mersin, v18):
    index=defaultdict(set)
    for source, rows in [('MERSIN',mersin),('V18_ESPN',v18)]:
        for raw in rows:
            try:
                r=normalize(raw,source); ident=str(raw['id'])
                if source=='V18_ESPN':
                    league,ident=ident.split('|',1)
                    if league!=r['lig']: continue
                if not ident.isascii() or not ident.isdecimal(): continue
                index[(source,key(r),r['ev_gol'],r['dep_gol'])].add(ident)
            except (ValueError,KeyError,TypeError,AttributeError): continue
    result=[]
    for group in groups:
        evidence=[]
        for r in group:
            for source in r['kaynaklar']:
                ids=sorted(index[(source,key(r),r['ev_gol'],r['dep_gol'])])
                evidence.append({'source':source,'kickoff':r['tarih'],'ids':ids})
        ids={i for e in evidence for i in e['ids']}
        consistent=(len(ids)==1 and all(len(e['ids'])==1 for e in evidence)
                    and {e['source'] for e in evidence}=={'MERSIN','V18_ESPN'}
                    and len({(r['lig'],r['ev'],r['dep'],r['ev_gol'],r['dep_gol']) for r in group})==1)
        result.append({'league':group[0]['lig'],'home':group[0]['ev'],'away':group[0]['dep'],
                       'score':[group[0]['ev_gol'],group[0]['dep_gol']],
                       'event_id':next(iter(ids)) if consistent else None,'evidence':evidence,
                       'status':'PROVIDER_REVIEW_REQUIRED' if consistent else 'IDENTITY_UNRESOLVED',
                       'promoted':False})
    return result

if __name__=='__main__':
    rows=review(read('v20_data/time_variants_stage6.json'),read('mersin_lab/mersin_kalici_arsiv.json')['maclar'],read('gol_veri_bankasi_v2.json')['maclar'])
    write(OUT/'event_review_stage6.json',{'production':False,'live_verified':False,'as_of':snapshot_now().isoformat(),'groups':rows,'identified':sum(r['event_id'] is not None for r in rows)})
    print('Event review:',len(rows),'identified:',sum(r['event_id'] is not None for r in rows))
