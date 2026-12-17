"""Chronological ASLAN evaluation; never writes prediction locks or tunes on test data."""
from collections import defaultdict
from datetime import timedelta
from v20_kabul import OUT, read, write, utc, LINES
from v20_aslan import predict
from motor_ulke_filtresi import izin_var

def evaluate(history, days):
    groups=defaultdict(list)
    for r in history:
        if izin_var('ASLAN',r['lig']): groups[r['lig']].append(r)
    metrics={k:dict(n=0,hits=0,prob_sum=0.,brier_sum=0.) for k in LINES}
    n=eligible=picks=wins=0
    for league, rows in sorted(groups.items()):
        rows=sorted(rows,key=lambda r:utc(r['tarih']))
        for r in rows:
            t=utc(r['tarih']); n+=1
            past=[p for p in rows if t-timedelta(days=days)<=utc(p['tarih'])<t]
            fixture={k:r[k] for k in ('lig','ev','dep','tarih')}
            p=predict(fixture,past)
            if p['status']!='OK': continue
            eligible+=1; goals=r['ev_gol']+r['dep_gol']
            for k,m in metrics.items():
                q=p['probabilities'][k]/100; y=goals>float(k)
                m['n']+=1; m['hits']+=y; m['prob_sum']+=q; m['brier_sum']+=(q-y)**2
            if p['choice']!='RISKLI':
                picks+=1; wins+=goals>float(p['choice'].split()[0])
    return dict(matches=n,eligible=eligible,picks=picks,wins=wins,lines={k:dict(n=m['n'],observed_rate=m['hits']/m['n'] if m['n'] else None,mean_probability=m['prob_sum']/m['n'] if m['n'] else None,brier=m['brier_sum']/m['n'] if m['n'] else None) for k,m in metrics.items()})

def main():
    history=read('v20_data/history.json')
    write(OUT/'aslan_validation.json',dict(production=False,live_verified=False,calibration_applied=False,method='chronological replay; only strictly earlier kickoff; fixed parameters; retrospective, not live performance',windows={str(d):evaluate(history,d) for d in (90,150,180)}))
if __name__=='__main__': main()
