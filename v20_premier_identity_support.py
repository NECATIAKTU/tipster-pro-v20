"""Offline, league-scoped explicit identity reconciliation; no production writes."""
from collections import defaultdict
from v20_motor_window_support import ExtendedMotorInputs, coverage
from v20_kabul import utc
ALIASES = {'Arsenal':'Arsenal FC','Man United':'Manchester United FC','Nottm Forest':'Nottingham Forest FC','Hull City':'Hull City AFC','Sunderland':'Sunderland AFC'}
ALIASES.update({n:n+' FC' for n in ('Crystal Palace','Manchester City','Liverpool','Everton','Newcastle United','Chelsea','Brighton & Hove Albion','Leeds United','Brentford','Fulham','Ipswich Town','Aston Villa','Coventry City','Tottenham Hotspur')})
def reconcile(history):
    groups=defaultdict(list); other=[]
    for row in history:
        r=dict(row)
        if r['lig']!='eng.1': other.append(r); continue
        for k in ('ev','dep'): r[k]=ALIASES.get(r[k],r[k])
        groups[(utc(r['tarih']).date(),r['ev'],r['dep'])].append(r)
    conflicts=[]; merged=0
    for key,rows in groups.items():
        if len({(utc(r['tarih']),r['ev_gol'],r['dep_gol']) for r in rows})!=1:
            conflicts.append(str(key)); continue
        r=dict(rows[0]); r['kaynaklar']=sorted({s for x in rows for s in x['kaynaklar']}); other.append(r); merged+=len(rows)-1
    return other,dict(merged=merged,conflicts=conflicts)
def audit(history,teams,dvm,leagues):
    before=coverage(ExtendedMotorInputs(history,teams,dvm,leagues))
    rows,report=reconcile(history)
    after=coverage(ExtendedMotorInputs(rows,teams,dvm,leagues))
    return dict(research_only=True,production=False,before=before,after=after,**report)
