"""Offline source lineage and readiness report. No downloads or activation."""
from collections import Counter, defaultdict
from datetime import timedelta
from v20_kabul import ROOT, OUT, read, write, utc, snapshot_now, normalize, key
from v20_dvm_gate import blocked_keys, is_blocked
import hashlib

FILES={'DVM':'dunya_veri_merkezi/veri_bankasi.json','MERSIN':'mersin_lab/mersin_kalici_arsiv.json','V18_ESPN':'gol_veri_bankasi_v2.json'}

def inventory(inputs, history, now, blocked):
    accepted={key(r):r for r in history}
    groups=defaultdict(set); reports={}; provenance=defaultdict(set)
    for name, records, updated in inputs:
        counts=Counter(); latest=None
        for raw in records:
            counts['raw']+=1
            try:
                if is_blocked(None,raw,blocked): counts['blocked']+=1; continue
                if len(raw.get('tarih',''))==10: counts['date_only']+=1; continue
                r=normalize(raw,name); t=utc(r['tarih'])
                if t>=now: counts['future']+=1; continue
                latest=max(latest,t) if latest else t
                k=key(r); target=accepted.get(k)
                if target and (target['ev_gol'],target['dep_gol'])==(r['ev_gol'],r['dep_gol']):
                    counts['accepted_rows']+=1; provenance[k].add(name)
                else: counts['excluded_or_conflict']+=1
                groups[(r['lig'],t.date().isoformat(),k[2],k[3])].add((t.isoformat(),r['ev_gol'],r['dep_gol']))
            except (ValueError,TypeError,KeyError,AttributeError): counts['invalid']+=1
        try:
            stamp=utc(updated); age=(now-stamp).total_seconds()/3600
            freshness='FUTURE_TIMESTAMP' if age<0 else 'STALE' if age>48 else 'RECENT_LOCAL_TIMESTAMP'
        except (ValueError,TypeError,AttributeError): age=None; freshness='UNKNOWN'
        reports[name]={'counts':dict(counts),'latest_match':latest.isoformat() if latest else None,'source_updated':updated,'age_hours':round(age,2) if age is not None else None,'freshness':freshness,'live_verified':False}
    if len(accepted)!=len(history): raise RuntimeError('Duplicate common history key')
    for k,r in accepted.items():
        if set(r['kaynaklar'])!=provenance[k]: raise RuntimeError('History source provenance mismatch')
    ambiguous=[{'league':k[0],'date':k[1],'home':k[2],'away':k[3],'variants':sorted(v)} for k,v in sorted(groups.items()) if len(v)>1]
    return {'production':False,'live_verified':False,'as_of':now.isoformat(),'history_count':len(history),'sources':reports,'multi_input_matches':sum(len(v)>1 for v in provenance.values()),'same_day_variants':ambiguous,'same_day_variant_count':len(ambiguous),'note':'Multiple archives do not establish independent provider confirmation; same-day variants require review, not automatic merge.'}

def main():
    now=snapshot_now(); bank=read(FILES['DVM']); mersin=read(FILES['MERSIN']); espn=read(FILES['V18_ESPN'])
    inputs=[('DVM',[r for r in bank['gecmis'].values() if r.get('durum')=='FINISHED'],bank.get('guncelleme')),('MERSIN',mersin['maclar'],mersin.get('guncelleme')),('V18_ESPN',espn['maclar'],espn.get('guncelleme'))]
    report=inventory(inputs,read('v20_data/history.json'),now,blocked_keys(bank))
    report['input_sha256']={name:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for name,path in FILES.items()}
    report['history_sha256']=hashlib.sha256((OUT/'history.json').read_bytes()).hexdigest()
    report['provider_policy']={'OpenFootball':'LIVE_UNVERIFIED','OpenLigaDB':'LIVE_UNVERIFIED','ESPN':'LIVE_UNVERIFIED','Football-Data':'DOWNLOAD_DISABLED_EXISTING_POLICY'}
    write(OUT/'source_stage6.json',report)
    print('Source lineage verified:',report['history_count'],'same-day variants:',report['same_day_variant_count'])
if __name__=='__main__': main()
