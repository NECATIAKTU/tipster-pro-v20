"""Conservative reference audit: no synthetic kickoff, no production promotion."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from v20_kabul import read, write, OUT, snapshot_now, utc, norm
from v20_team_identity import canonical
from v20_date_reference import inspect

def audit(rows, history, held, now):
    base=inspect(rows,history,now)
    index=defaultdict(set)
    for status, records in [('TIMED',history),('HELD',held)]:
        for r in records:
            l=r['lig']; h=norm(canonical(l,r['ev'])); a=norm(canonical(l,r['dep']))
            index[(l,h,a)].add((utc(r['tarih']).date(),status))
    sources=Counter(); outcomes=Counter(); windows=Counter(); details=[]
    group_sources=defaultdict(set); source_windows=defaultdict(Counter); source_outcomes=defaultdict(Counter)
    for r in rows:
        try:
            l=r['lig_kodu']; d=date.fromisoformat(r['tarih']).isoformat()
            k=(l,d,norm(canonical(l,r['ev_sahibi'])),norm(canonical(l,r['deplasman'])))
            if r['tarih']!=d or date.fromisoformat(d)>=now.date() or r['durum']!='FINISHED' or any(type(r[x]) is not int or not 0<=r[x]<=30 for x in ('ev_gol','dep_gol')): continue
            if not all(isinstance(x,str) and x.strip() for x in k) or k[2]==k[3]: continue
            group_sources[k].add(r.get('kaynak') or 'UNKNOWN')
        except (ValueError,TypeError,KeyError,AttributeError): continue
    for r in rows:
        source=r.get('kaynak') or 'UNKNOWN'; sources[source]+=1
    for g in base['groups']:
        l,day,h,a=g['identity']; d=date.fromisoformat(day)
        nearby={s for t,s in index[(l,h,a)] if abs((t-d).days)<=1}
        status=g['status']
        if 'HELD' in nearby: status='HELD_OVERLAP'
        elif status=='REFERENCE_ONLY' and 'TIMED' in nearby: status='NEAR_DATE_OVERLAP'
        outcomes[status]+=g['rows']
        provenance=group_sources[tuple(g['identity'])]
        for source in provenance: source_outcomes[source][status]+=1
        if status=='REFERENCE_ONLY':
            for n in (90,150,180):
                # Conservative two-day margin for date-only records, not a kickoff estimate.
                if now.date()-timedelta(days=n)<=d<=now.date()-timedelta(days=2):
                    windows[str(n)]+=1
                    for source in provenance: source_windows[source][str(n)]+=1
        if status!=g['status']: details.append({'identity':g['identity'],'status':status,'rows':g['rows']})
    return dict(production=False,live_verified=False,as_of=now.isoformat(),raw_count=len(rows),sources=dict(sources),outcomes=dict(outcomes),invalid_count=base['invalid_count'],reference_only_window_groups=dict(windows),review=details,source_reference_window_groups={s:{str(n):source_windows[s][str(n)] for n in (90,150,180)} for s in sorted(sources)},source_outcome_groups={s:dict(source_outcomes[s]) for s in sorted(sources)},source_counts_are_nonadditive=True,promoted=0,football_data_enabled=False,note='Reference inventory only; source permission and kickoff not established. No motor inputs changed.')

def main():
    held=[r for group in read('v20_data/time_variants_stage6.json')+read('v20_data/quarantine.json') for r in group]
    report=audit(read('v20_data/date_only_reference.json'),read('v20_data/history.json'),held,snapshot_now())
    write(OUT/'reference_gate_stage6.json',report)
    print('Reference gate:',report['sources'],report['outcomes'])
if __name__=='__main__': main()
