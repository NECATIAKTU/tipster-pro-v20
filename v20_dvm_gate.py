"""Shared offline DVM quarantine and fixture eligibility gate."""
from datetime import datetime
from collections import defaultdict
from dunya_veri_merkezi.dogrulama import mac_anahtari
from v20_kabul import utc, norm
from v20_team_identity import canonical

def identity(r):
    league=r.get('lig_kodu') or r.get('lig')
    return mac_anahtari(dict(lig_kodu=league,ev_sahibi=canonical(league,r.get('ev_sahibi') or r.get('ev')),deplasman=canonical(league,r.get('deplasman') or r.get('dep')),tarih=r.get('tarih')))

def blocked_keys(bank):
    blocked=set(bank['karantina'])
    for section in ('gecmis','fikstur'):
        for ident,r in bank[section].items():
            if ident in blocked: blocked.add(identity(r))
    scores=defaultdict(set)
    for r in bank['gecmis'].values():
        if r.get('durum')=='FINISHED':
            h,a=r.get('ev_gol'),r.get('dep_gol')
            if type(h) is int and type(a) is int and 0<=h<=30 and 0<=a<=30:
                scores[identity(r)].add((h,a))
    blocked.update(k for k,v in scores.items() if len(v)>1)
    return blocked

def is_blocked(ident,r,blocked):
    return ident in blocked or identity(r) in blocked

def eligible_fixtures(bank,now):
    blocked=blocked_keys(bank); finished={identity(r) for r in bank['gecmis'].values() if r.get('durum')=='FINISHED'}
    result={}; seen=set()
    for ident,r in sorted(bank['fikstur'].items()):
        try:
            if is_blocked(ident,r,blocked) or identity(r) in finished: continue
            if r['durum']!='SCHEDULED' or r.get('ev_gol') is not None or r.get('dep_gol') is not None: continue
            l,h,a=(r[k] for k in ('lig_kodu','ev_sahibi','deplasman'))
            if not all(isinstance(x,str) and x.strip() for x in (l,h,a)) or norm(h)==norm(a): continue
            h,a=canonical(l,h),canonical(l,a)
            if norm(h)==norm(a): continue
            t=utc(r['tarih']); k=(l,t.isoformat(),norm(h),norm(a))
            if t<=now or k in seen: continue
            seen.add(k); result[ident]=dict(r,ev_sahibi=h,deplasman=a)
        except (ValueError,TypeError,KeyError,AttributeError): continue
    return result
