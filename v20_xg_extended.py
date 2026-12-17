"""Additive research: verified-source recovery and venue fallback, never production."""
from datetime import date
from statistics import mean, median
from v20_xg_features import HistoryIndex, valid_id
from v20_xg_distribution import tails
from v20_xg_consensus import consensus, LINES
from v20_xg_pipeline import research_pipeline


def recover(primary, alternatives):
    """Alternatives must be caller-verified complete match pairs; never mix providers."""
    idx = HistoryIndex(primary)
    groups = {k:list(v) for k,v in idx.by_match.items()}
    recovered=[]; conflicts=[]
    for source in alternatives:
        for k, pair in HistoryIndex(source).by_match.items():
            if len(pair)!=2: continue
            old=groups.get(k, [])
            if any(r not in pair for r in old):
                conflicts.append(k); continue
            if len(old)<2:
                groups[k]=pair; recovered.append(k)
    return [r for g in groups.values() for r in g], recovered, conflicts


def extended(rows, fixtures, *, verified_alternatives=(), league_by_match=None, attack_weight=.5):
    if type(attack_weight) not in (float,int) or not 0<=attack_weight<=1: raise ValueError('weight')
    rows, recovered, conflicts = recover(rows, verified_alternatives)
    idx=HistoryIndex(rows); fixtures=list(fixtures); league_by_match=league_by_match or {}
    base=research_pipeline(rows,fixtures)
    for f, out in zip(fixtures,base['results']):
        try:
            cutoff=f['date']; h=f['home_id']; a=f['away_id']
            if type(cutoff) is not date or not valid_id(h) or not valid_id(a) or h==a: raise ValueError('fixture')
            def recent(team,venue):
                return [r for r in idx.by_team.get((team,venue),()) if 0<(cutoff-r['date']).days<=180 and len(idx.by_match[r['match_id']])==2][-15:]
            def profile(team,venue):
                r=recent(team,venue); mode='venue'
                if len(r)<5: r=recent(team,None); mode='all_venues'
                if len(r)<5: return None
                x=[v['xg'] for v in r]; y=[v['xga'] for v in r]
                return dict(n=len(r),mode=mode,attack=mean(x),defence=mean(y),attack_median=median(x),defence_median=median(y),continuity=sum(v>=1.5 for v in x)/len(x),burst={k:sum(v['xg']+v['xga']>float(k) for v in r)/len(r) for k in LINES[1:]})
            hp,ap=profile(h,'home'),profile(a,'away')
            league=f.get('league'); league_totals=[g[0]['xg']+g[0]['xga'] for k,g in idx.by_match.items() if league is not None and league_by_match.get(k)==league and len(g)==2 and 0<(cutoff-g[0]['date']).days<=180]
            out['extended']=dict(home=hp,away=ap,league_n=len(league_totals),league_mean=mean(league_totals) if league_totals else None)
            if hp is None or ap is None: continue
            def pressure(x,y,w): return w*x['attack']+(1-w)*y['defence']
            scenarios={}
            for w in sorted({.25,.5,.75,attack_weight}):
                mu=pressure(hp,ap,w)+pressure(ap,hp,w)
                c=consensus({'poisson':tails(mu),'nb_2':tails(mu,2),'nb_5':tails(mu,5),'nb_10':tails(mu,10)})
                scenarios[str(w)]={k:c['lines'][k]['median'] for k in LINES[1:]}
            out['extended'].update(home_pressure=pressure(hp,ap,attack_weight),away_pressure=pressure(ap,hp,attack_weight),weight_sensitivity=scenarios)
            if out['probabilities'] is None:
                out['probabilities']=scenarios[str(attack_weight)]; out['research_candidate']='RİSKLİ'; out['probability_source']='venue_fallback_uncalibrated'
        except (ValueError,TypeError,KeyError,ArithmeticError) as exc:
            out['errors']['extended']=type(exc).__name__
    base.update(recovered=recovered,conflicts=conflicts)
    return base
