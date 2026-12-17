"""Offline retrospective evaluation, never publishes or edits production locks."""
import argparse, hashlib, json
from collections import Counter, defaultdict
from datetime import timedelta
from unittest.mock import patch
from v20_kabul import OUT, LINES, utc, norm, pick, write
from olympus_lab.engine_manager import run_match
from mersin_lab import motorlar as mm

def identity(r):
    return hashlib.sha256(json.dumps([r['lig'],utc(r['tarih']).isoformat(),norm(r['ev']),norm(r['dep'])],ensure_ascii=False).encode()).hexdigest()

def adapter(r, historical=True):
    return dict(id=identity(r),league=r['lig'],home=r['ev'],away=r['dep'],home_key=norm(r['ev']),away_key=norm(r['dep']),date=utc(r['tarih']).date().isoformat(),kickoff=r['tarih'],date_only=False,home_goals=r['ev_gol'] if historical else None,away_goals=r['dep_gol'] if historical else None,status='FINISHED' if historical else 'SCHEDULED')

def past_rows(rows,target,days):
    t=utc(target['tarih'])
    return [r for r in rows if r['lig']==target['lig'] and t-timedelta(days=days)<=utc(r['tarih'])<t-timedelta(hours=48)]

def evaluate(rows,target,days):
    past=past_rows(rows,target,days); fixture=adapter(target,False)
    h=[r for r in past if norm(target['ev']) in (norm(r['ev']),norm(r['dep']))]
    a=[r for r in past if norm(target['dep']) in (norm(r['ev']),norm(r['dep']))]
    if len(past)<30 or min(len(h),len(a))<5: return {},{'DATA':'Yetersiz örnek'},len(past)
    out={}; errors={}
    with patch('olympus_lab.features.deep_context',side_effect=ValueError('REPLAY_EXTERNAL_DISABLED')):
        result=run_match([adapter(r) for r in past],fixture)
    errors.update(result['errors'])
    for n,p in result['predictions'].items():
        probs={k:100*p['probabilities'][k] for k in LINES}; choice=pick(probs)
        out[n]=dict(probabilities=probs,choice=choice,score=None,reason=None)
    h=[r for r in past if norm(r['ev'])==norm(target['ev'])]; a=[r for r in past if norm(r['dep'])==norm(target['dep'])]
    parts={'PUSULA X':mm.pusula(past),'ATLAS X':mm.atlas(past,h,a),'TEMPO X':mm.tempo(past)}
    parts['MATRIX X']=mm.matrix(list(parts.values())); parts['MERSIN']=mm.mersin([parts[k] for k in ('PUSULA X','ATLAS X','TEMPO X')])
    for n,p in parts.items():
        if p is None: errors[n]='Yetersiz örnek'; continue
        probs=dict(zip(LINES,[100*x for x in p])); out[n]=dict(probabilities=probs,choice=pick(probs),score=None,reason=None,candidate=pick(probs))
    errors['RADAR X']='Sapma göstergesi; ÜST olasılığı değildir'
    return out,errors,len(past)

def report(rows,limit=60):
    rows=sorted(rows,key=lambda r:(utc(r['tarih']),identity(r))); end=utc(rows[-1]['tarih'])
    targets=[r for r in rows if utc(r['tarih'])>end-timedelta(days=21)]; n=min(limit,len(targets)); targets=[targets[i*len(targets)//n] for i in range(n)]
    runs={}; examples=[]
    examples_by_window={}
    for days in (90,150,180):
        window_examples=[]; counts=Counter(); errors=Counter(); stats=defaultdict(lambda:dict(n=0,brier={k:0. for k in LINES},picks=0,wins=0,score_n=0,score_wins=0,risky=0,candidate_picks=0,candidate_wins=0)); same=Counter(); pairs=Counter()
        for t in targets:
            preds,bad,hist=evaluate(rows,t,days); counts['targets']+=1; counts['eligible']+=bool(preds); errors.update(bad.keys()); g=t['ev_gol']+t['dep_gol']; actual=[t['ev_gol'],t['dep_gol']]
            for name,p in preds.items():
                s=stats[name]; s['n']+=1
                for k in LINES: s['brier'][k]+=(p['probabilities'][k]/100-int(g>float(k)))**2
                if p['choice']=='RISKLI': s['risky']+=1
                else: s['picks']+=1; s['wins']+=g>float(p['choice'].split()[0])
                if p['score'] is not None: s['score_n']+=1; s['score_wins']+=p['score']==actual
                if p.get('candidate','RISKLI')!='RISKLI': s['candidate_picks']+=1; s['candidate_wins']+=g>float(p['candidate'].split()[0])
            names=sorted(preds)
            for i,a in enumerate(names):
                for b in names[i+1:]:
                    k=a+' / '+b; pairs[k]+=1; same[k]+=all(abs(preds[a]['probabilities'][l]-preds[b]['probabilities'][l])<1e-6 for l in LINES)
            window_examples.append(dict(id=identity(t),league=t['lig'],home=t['ev'],away=t['dep'],kickoff=t['tarih'],actual=actual,history_n=hist,predictions=preds,unavailable=bad))
        examples_by_window[str(days)]=window_examples
        if days==150: examples=window_examples
        for s in stats.values(): s['brier']={k:v/s['n'] for k,v in s['brier'].items()}
        runs[str(days)]=dict(counts=dict(counts),unavailable=dict(errors),engines=dict(stats),equal_vectors={k:dict(equal=same[k],compared=v) for k,v in pairs.items()})
    return dict(mode='RETROSPECTIVE_ONLY',production=False,point_in_time_verified=False,external_data=False,embargo_hours=48,source_end=end.isoformat(),target_count=len(targets),windows=runs,examples=examples,examples_by_window=examples_by_window,notes=['CHAOS X, MATRIX X ve MERSIN birleşik modellerdir.','ÜST seçimi tam skor tahmininden bağımsızdır.','Kilit arşivi değiştirilmedi; geçmiş sonuçlar canlı başarı değildir.','48 saatlik ambargo geçmiş veri yayın zamanını kanıtlamaz.'])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--limit',type=int,default=60);a=p.parse_args()
    if a.limit<1: p.error('positive limit required')
    raw=(OUT/'history.json').read_bytes();result=report(json.loads(raw),a.limit);result['source_sha256']=hashlib.sha256(raw).hexdigest();write(OUT/'replay.json',result)
    print(json.dumps({k:v['counts'] for k,v in result['windows'].items()},ensure_ascii=False))
