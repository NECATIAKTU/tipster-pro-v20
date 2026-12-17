"""Separate date-only research bank; never used as timestamped history."""
from datetime import date,timedelta
from collections import Counter
from v20_reference_depth import depth
from v20_reference_gate import audit
from v20_date_reference import inspect
from v20_team_identity import canonical
from v20_kabul import norm,read,write,OUT,snapshot_now

def bank(rows, history, held, now):
    def canon(r): return dict(r,ev=canonical(r['lig'],r['ev']),dep=canonical(r['lig'],r['dep']))
    history=list(map(canon,history)); held=list(map(canon,held))
    groups=inspect(rows,history,now)['groups']; gate=audit(rows,history,held,now)
    overrides={tuple(r['identity']):r['status'] for r in gate['review']}
    allowed=set()
    for r in rows:
        if r.get('kaynak')!='OpenFootball' or r.get('kaynaklar')!=['OpenFootball']: continue
        try:
            if r['durum']!='FINISHED' or any(type(r[x]) is not int or not 0<=r[x]<=30 for x in ('ev_gol','dep_gol')): continue
            l=r['lig_kodu']; allowed.add((l,r['tarih'],norm(canonical(l,r['ev_sahibi'])),norm(canonical(l,r['deplasman'])),r['ev_gol'],r['dep_gol']))
        except (KeyError,TypeError,ValueError,AttributeError): continue
    out=[]
    for g in groups:
        k=tuple(g['identity']); l,d,h,a=k
        if overrides.get(k,g['status'])!='REFERENCE_ONLY' or not 2<=(now.date()-date.fromisoformat(d)).days<=1095: continue
        x,y=g['scores'][0]
        if (*k,x,y) not in allowed: continue
        out.append(dict(league=l,match_date=d,home=h,away=a,home_goals=x,away_goals=y,source='OpenFootball',precision='date',license='CC0-1.0'))
    return dict(production=False,as_of=now.isoformat(),source_license='https://github.com/openfootball/football.json/blob/master/LICENSE.md',count=len(out),leagues=dict(Counter(r['league'] for r in out)),records=out)

def prior_records(report, target_date):
    # A two-calendar-day separation, never a fabricated kickoff.
    cutoff=date.fromisoformat(target_date)-timedelta(days=2)
    return [r for r in report['records'] if date.fromisoformat(r['match_date'])<=cutoff]

if __name__=='__main__':
    held=[r for g in read('v20_data/time_variants_stage6.json')+read('v20_data/quarantine.json') for r in g]
    report=bank(read('v20_data/date_only_reference.json'),read('v20_data/history.json'),held,snapshot_now())
    write(OUT/'open_reference_stage7.json',report)
    print(report['count'],report['leagues'])
