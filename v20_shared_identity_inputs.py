"""Opt-in shared identity view. Original archives, fixture IDs and production remain unchanged."""
from collections import defaultdict, Counter
from copy import deepcopy
from datetime import timedelta
from v20_kabul import utc, read, write, OUT
from v20_team_identity import canonical, approved
from v20_team_registry import team_id
from v20_motor_inputs import MotorInputs
from v20_pusula_identity import ALIASES
from v20_pusula_data_recovery import sample_reason
from v20_replay import adapter


def aliases():
    a=deepcopy(approved()); a.setdefault('eng.1',{}).update(ALIASES); return a


def normalize_history(history, mapping):
    groups=defaultdict(list)
    for r in history:
        x=deepcopy(r); l=x['lig']
        for k in ('ev','dep'): x[k]=canonical(l,x[k],mapping)
        groups[l,utc(x['tarih']).date(),x['ev'],x['dep']].append(x)
    rows=[]; conflicts=[]; duplicates=0
    for k, rs in groups.items():
        if k[2]==k[3] or len({(utc(r['tarih']),r['ev_gol'],r['dep_gol']) for r in rs})!=1:
            conflicts.append(dict(key=list(map(str,k)),rows=rs)); continue
        x=rs[0]; x['kaynaklar']=sorted({s for r in rs for s in r.get('kaynaklar',[])})
        rows.append(x); duplicates+=len(rs)-1
    return rows,duplicates,conflicts


class SharedIdentityInputs(MotorInputs):
    def __init__(self, history, teams, dvm, leagues):
        # Validate original snapshot contract before creating the derived view.
        super().__init__(history,teams,dvm,leagues)
        mapping=aliases(); rows,self.duplicates,self.conflicts=normalize_history(history,mapping)
        t=deepcopy(teams); self.identity_unavailable={}
        roster={(r['lig'],r[k]) for r in rows for k in ('ev','dep')}
        for r in t['rows']:
            if r['status']!='matched': continue
            l=r['league']; names={s:canonical(l,r['match'][s]['team'],mapping) for s in ('home','away')}
            if names['home']==names['away'] or any((l,n) not in roster for n in names.values()):
                r['status']='identity_unavailable'; self.identity_unavailable[r['id']]='canonical roster missing or self match'; continue
            for s,n in names.items(): r['match'][s]['team']=n
            r['team_ids']={s:team_id(l,n) for s,n in names.items()}
        super().__init__(rows,t,dvm,leagues)

    def get(self, ident, days):
        if days in (90,150,180): return super().get(ident,days)
        if days not in (270,365): raise ValueError('unsupported window')
        f=self.fixtures[ident]; start=utc(f['tarih'])-timedelta(days=days)
        rows=[deepcopy(r) for r in self.history[f['lig']] if start<=utc(r['tarih'])<self.now]
        return dict(fixture=dict(f),history=rows,olympus_fixture=adapter(f,False),olympus_history=[adapter(r) for r in rows],production=False)


def audit(original, shared):
    counts=defaultdict(Counter); windows=Counter()
    for i,f in original.fixtures.items():
        c=counts[f['lig']]; c['fixtures']+=1
        x=original.get(i,180); c['before_180']+=sample_reason(x['fixture'],x['history'])=='sufficient'
        if i not in shared.fixtures: c['unavailable']+=1; continue
        for d in (180,270,365):
            x=shared.get(i,d)
            if sample_reason(x['fixture'],x['history'])=='sufficient':
                c['after_'+str(d)]+=1; windows[str(d)]+=1; break
        else: c['unavailable']+=1
    return dict(production=False,live_verified=False,fixtures=len(original.fixtures),windows=dict(windows),leagues={k:dict(v) for k,v in counts.items()},duplicates=shared.duplicates,conflicts=shared.conflicts,identity_unavailable=shared.identity_unavailable)

if __name__=='__main__':
    args=[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]
    r=audit(MotorInputs(*args),SharedIdentityInputs(*args)); write(OUT/'stage7_shared_identity.json',r); print(r['windows'],r['duplicates'],len(r['conflicts']),r['leagues'])
