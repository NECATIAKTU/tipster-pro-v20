"""Isolated Pusula identity repair; raw archive and locked predictions untouched."""
from collections import defaultdict, Counter
from datetime import timedelta
from v20_kabul import utc, read, write, OUT
from v20_motor_inputs import MotorInputs
from v20_pusula_data_recovery import sample_reason
from v20_pusula_v3 import predict
ALIASES={'Arsenal FC':'Arsenal','Coventry City FC':'Coventry City','Manchester United FC':'Man United','Manchester United':'Man United','Ipswich Town FC':'Ipswich Town','Sunderland AFC':'Sunderland','Brentford FC':'Brentford','Brighton & Hove Albion FC':'Brighton & Hove Albion','Manchester City FC':'Manchester City','Newcastle United FC':'Newcastle United','Chelsea FC':'Chelsea','Hull City AFC':'Hull City','Everton FC':'Everton','Crystal Palace FC':'Crystal Palace','Nottingham Forest FC':'Nottm Forest','Nottingham Forest':'Nottm Forest','Leeds United FC':'Leeds United','Aston Villa FC':'Aston Villa','Liverpool FC':'Liverpool','Fulham FC':'Fulham','Tottenham Hotspur FC':'Tottenham Hotspur'}
def canonical_row(r):
    x=dict(r)
    if x['lig']=='eng.1':
        for k in ('ev','dep'): x[k]=ALIASES.get(x[k],x[k])
    return x

def clean(rows):
    groups=defaultdict(list); other=[]
    for r in rows:
        if r['lig']!='eng.1': other.append(dict(r)); continue
        x=canonical_row(r); groups[(utc(x['tarih']).date(),x['ev'],x['dep'])].append(x)
    conflicts=[]; duplicates=0
    for k,rs in groups.items():
        if k[1]==k[2] or len({(utc(r['tarih']),r['ev_gol'],r['dep_gol']) for r in rs})!=1:
            conflicts.append([str(k),rs]); continue
        x=dict(rs[0]); x['kaynaklar']=sorted({s for r in rs for s in r.get('kaynaklar',[]) }); other.append(x); duplicates+=len(rs)-1
    return other,duplicates,conflicts

def audit(gate):
    history,duplicates,conflicts=clean([r for rs in gate.history.values() for r in rs]); by=defaultdict(list)
    for r in history: by[r['lig']].append(r)
    results={}; counts=Counter()
    for ident,f in gate.fixtures.items():
        f=canonical_row(f); t=utc(f['tarih']); result={'window':None,'publish':False,'locked':False}
        for days in (180,270,365):
            rows=[r for r in by[f['lig']] if t-timedelta(days=days)<=utc(r['tarih'])<min(t,gate.now)]
            if sample_reason(f,rows)=='sufficient':
                p=predict(f,rows,days,.2)
                if p is not None: result.update(window=days,prediction=p); break
        counts[str(result['window'])]+=1; results[ident]=result
    return dict(n=len(results),counts=dict(counts),duplicates=duplicates,conflicts=conflicts,rows=results,production=False)
if __name__=='__main__':
    g=MotorInputs(*(read('v20_data/'+n) for n in ('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))
    r=audit(g); write(OUT/'stage7_pusula_identity.json',r); print(r['counts'],r['duplicates'],len(r['conflicts']))
