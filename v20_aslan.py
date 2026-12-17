"""Independent experimental ASLAN model. Offline only, no legacy writes."""
from v20_goal_attack_research import probabilities
from v20_kabul import LINES, utc, pick, OUT, read, write
from v20_motor_inputs import MotorInputs
from motor_ulke_filtresi import izin_var


def predict(f, rows, *, shadow_all=False):
    if not shadow_all and not izin_var('ASLAN',f['lig']):
        return {'status':'COUNTRY_FILTER'}
    # Shared input already excludes future records; enforce again at model boundary.
    if any(r['lig']!=f['lig'] or utc(r['tarih'])>=utc(f['tarih']) for r in rows):
        raise ValueError('Invalid ASLAN history')
    home=[r for r in rows if r['ev']==f['ev']]
    away=[r for r in rows if r['dep']==f['dep']]
    if len(rows)<30 or min(len(home),len(away))<5:
        return {'status':'INSUFFICIENT_HISTORY'}
    lh=sum(r['ev_gol'] for r in rows)/len(rows)
    la=sum(r['dep_gol'] for r in rows)/len(rows)
    def estimate(sample,key,prior):
        # Shrink venue-specific rates toward league mean; no division by zero.
        return (sum(r[key] for r in sample)+8*prior)/(len(sample)+8)
    x=(estimate(home,'ev_gol',lh)+estimate(away,'ev_gol',lh))/2
    y=(estimate(away,'dep_gol',la)+estimate(home,'dep_gol',la))/2
    total=x+y
    probs=dict(zip(LINES, (100*q for q in probabilities(total))))
    choice=pick(probs)
    return dict(status='OK',probabilities=probs,choice=choice,expected_goals=[x,y],sample={'league':len(rows),'home':len(home),'away':len(away)},publish=False)


def main():
    gate=MotorInputs(*[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]); windows={}
    from collections import Counter
    for days in (90,150,180):
        results=[]; shadow=[]
        for ident in sorted(gate.fixtures):
            x=gate.get(ident,days); p=predict(x['fixture'],x['history']); results.append(dict(id=ident,**p)); shadow.append(predict(x['fixture'],x['history'],shadow_all=True))
        counts=Counter(r['status'] for r in results)
        ranked=sorted((r for r in results if r.get('choice') not in (None,'RISKLI')),key=lambda r:(-float(r['choice'].split()[0]),-r['probabilities'][r['choice'].split()[0]],r['id']))
        windows[str(days)]=dict(counts=dict(counts),top10=ranked[:10],top15=ranked[:15],rows=results,shadow_counts=dict(Counter(r['status'] for r in shadow)),shadow_candidates=sum(r.get('choice') not in (None,'RISKLI') for r in shadow))
    write(OUT/'aslan_stage6.json',dict(production=False,live_verified=False,as_of=gate.now.isoformat(),model='ASLAN V20 experimental venue Poisson',windows=windows))
if __name__=='__main__': main()
