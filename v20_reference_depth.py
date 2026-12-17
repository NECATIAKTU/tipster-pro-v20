"""Read-only inventory of eligible-age reference groups; never promote data."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from v20_kabul import read, write, OUT, snapshot_now
from v20_reference_gate import audit
from v20_date_reference import inspect
from v20_team_identity import canonical
from v20_kabul import norm
WINDOWS=(90,180,365,730,1095)

def depth(rows, history, held, now):
    # Canonicalize history too: the older exact index assumes canonical names.
    def canon(r):
        return dict(r, ev=canonical(r['lig'],r['ev']), dep=canonical(r['lig'],r['dep']))
    history=[canon(r) for r in history]; held=[canon(r) for r in held]
    gate=audit(rows,history,held,now)
    groups=inspect(rows,history,now)['groups']
    overrides={tuple(r['identity']):r['status'] for r in gate['review']}
    provenance=defaultdict(set)
    for r in rows:
        try:
            l=r['lig_kodu']; d=r['tarih']; h=norm(canonical(l,r['ev_sahibi'])); a=norm(canonical(l,r['deplasman']))
            provenance[(l,d,h,a)].add(r.get('kaynak') or 'UNKNOWN')
        except (KeyError,TypeError,ValueError,AttributeError): continue
    counts=Counter(); sources=defaultdict(Counter); leagues=defaultdict(Counter)
    for g in groups:
        k=tuple(g['identity']); l,d,_,_=k
        if overrides.get(k,g['status'])!='REFERENCE_ONLY': continue
        age=(now.date()-date.fromisoformat(d)).days
        for w in WINDOWS:
            if 2<=age<=w:
                counts[str(w)]+=1; leagues[l][str(w)]+=1
                for s in provenance[k]: sources[s][str(w)]+=1
    return dict(as_of=now.isoformat(),raw_count=len(rows),outcomes=gate['outcomes'],invalid_count=gate['invalid_count'],windows={str(w):counts[str(w)] for w in WINDOWS},sources={s:dict(c) for s,c in sources.items()},leagues={l:dict(c) for l,c in leagues.items()},promoted=0,production=False,note='Inventory only; no kickoff, rights clearance or motor input changes. Source totals may overlap.')

def main():
    held=[r for group in read('v20_data/time_variants_stage6.json')+read('v20_data/quarantine.json') for r in group]
    report=depth(read('v20_data/date_only_reference.json'),read('v20_data/history.json'),held,snapshot_now())
    write(OUT/'reference_depth_stage7.json',report)
    print(report)
if __name__=='__main__': main()
