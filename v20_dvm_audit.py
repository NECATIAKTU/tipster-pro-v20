"""Read-only DVM snapshot validation; never promotes stale fixtures to predictions."""
from collections import Counter
from datetime import datetime, timezone, timedelta
from v20_kabul import snapshot_now, utc, norm, normalize, key, read, write, OUT

from v20_dvm_gate import blocked_keys, is_blocked, eligible_fixtures

def inspect(bank, now):
    for field in ('gecmis','fikstur','karantina'):
        if not isinstance(bank.get(field),dict): raise ValueError(field)
    if bank.get('ana_sistem_baglantisi') is not False: raise ValueError('legacy bank isolation')
    blocked=blocked_keys(bank)
    accepted=eligible_fixtures(bank,now)
    counts=Counter(); leagues={}; seen={}; conflicts=set(); future={}; fixture_conflicts=set()
    for section in ('gecmis','fikstur'):
        for ident,r in bank[section].items():
            counts[section+'_total']+=1
            try:
                if is_blocked(ident,r,blocked): raise ValueError('quarantined')
                league=r['lig_kodu']; home=r['ev_sahibi']; away=r['deplasman']
                if not all(isinstance(x,str) and x.strip() for x in (league,home,away)) or norm(home)==norm(away): raise ValueError('identity')
                if section=='gecmis':
                    if r['durum']!='FINISHED': raise ValueError('status')
                    if any(type(r.get(x)) is not int or not 0<=r[x]<=30 for x in ('ev_gol','dep_gol')): raise ValueError('score')
                    if len(r['tarih'])==10:
                        d=datetime.fromisoformat(r['tarih']).date()
                        if d>=now.date(): raise ValueError('future_history')
                        counts['date_only_history']+=1; continue
                    n=normalize(r,'DVM'); d=utc(n['tarih']); k=key(n)
                    if d>=now: raise ValueError('future_history')
                    score=(n['ev_gol'],n['dep_gol'])
                    if k in seen and seen[k]!=score: conflicts.add(k)
                    seen[k]=score; counts['exact_history_rows']+=1
                else:
                    if r['durum']!='SCHEDULED' or r.get('ev_gol') is not None or r.get('dep_gol') is not None: raise ValueError('status_or_score')
                    d=utc(r['tarih']); k=(league,d.isoformat(),norm(home),norm(away))
                    if d<=now: counts['expired_fixture']+=1; continue
                    if k in future: counts['duplicate_fixture']+=1
                    future[k]=r; counts['future_fixture_rows']+=1
            except (ValueError,TypeError,KeyError,AttributeError) as e: counts['rejected_'+str(e)]+=1
    for k in seen.keys()-conflicts:
        leagues.setdefault(k[0],{'exact_history':0,'future_snapshot':0})['exact_history']+=1
    future={ (r['lig_kodu'],utc(r['tarih']).isoformat(),norm(r['ev_sahibi']),norm(r['deplasman'])):r for r in accepted.values()}
    for k in future.keys()-seen.keys():
        leagues.setdefault(k[0],{'exact_history':0,'future_snapshot':0})['future_snapshot']+=1
    counts['history_conflict_keys']=len(conflicts); counts['exact_history_unique']=len(seen.keys()-conflicts); counts['future_fixture_unique']=len(future.keys()-seen.keys())
    updated=utc(bank['guncelleme']) if bank.get('guncelleme') else None
    return {'as_of':now.isoformat(),'snapshot_updated':bank.get('guncelleme'),'snapshot_stale':updated is None or updated>now or now-updated>timedelta(hours=24),'live_verified':False,'production_eligible':False,'counts':dict(counts),'leagues':leagues,'eligible_fixture_ids':sorted(accepted)}

def main():
    report=inspect(read('dunya_veri_merkezi/veri_bankasi.json'),snapshot_now()); write(OUT/'dvm_stage3.json',report); print(report['counts'])
if __name__=='__main__': main()
