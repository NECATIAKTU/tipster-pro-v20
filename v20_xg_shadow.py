"""Independent, paired research backtest. Never writes production selections.
Canonical inputs must be independently verified; no automatic source matching.
"""
from math import exp, fsum, isfinite, log, log1p
from datetime import date
from collections import Counter, defaultdict
from v20_xg_features import HistoryIndex, valid_id

LINES = (1.5, 2.5, 3.5, 4.5, 5.5, 6.5)

def over(mean, line):
    if isinstance(mean, bool) or not isinstance(mean, (int,float)) or not isfinite(mean) or not 0 <= mean <= 30:
        raise ValueError('invalid goal mean')
    if line not in LINES: raise ValueError('unsupported goal line')
    # Direct upper tail avoids cancellation when the probability is tiny.
    if mean == 0:
        return 0.0
    if mean <= int(line)+1:
        k = int(line)+1
        term = exp(-mean)
        for j in range(1,k+1):
            term *= mean/j
        terms = [term]
        while term > 0:
            k += 1
            term *= mean/k
            if term <= 1e-16 * terms[0]:
                break
            terms.append(term)
        return min(1.0, fsum(terms))
    term = exp(-mean); terms = [term]
    for k in range(1, int(line)+1):
        term *= mean/k; terms.append(term)
    return max(0., min(1., 1-fsum(terms)))

def reliability(pairs):
    """Fixed five probability bins; exploratory ECE, not a promotion criterion."""
    buckets = [[] for _ in range(5)]
    for probability, outcome in pairs:
        if not isfinite(probability) or not 0 <= probability <= 1 or outcome not in (0, 1):
            raise ValueError('invalid calibration pair')
        buckets[min(4, int(probability * 5))].append((probability, outcome))
    total = sum(map(len, buckets))
    bins = []
    for i, bucket in enumerate(buckets):
        n = len(bucket)
        predicted = fsum(p for p, _ in bucket)/n if n else None
        observed = sum(y for _, y in bucket)/n if n else None
        bins.append({'lower': i/5, 'upper': (i+1)/5, 'count': n,
                     'mean_probability': predicted, 'observed_rate': observed,
                     'bias': predicted-observed if n else None})
    return {'bins': bins, 'sample_count': total,
            'ece': fsum(b['count']*abs(b['bias']) for b in bins if b['count'])/total if total else None}


def paired_brier_detail(pairs):
    """Descriptive paired loss differences, not a significance test."""
    differences=[]
    for baseline, shadow, outcome in pairs:
        if any(isinstance(p,bool) or not isinstance(p,(int,float)) or not isfinite(p) or not 0<=p<=1 for p in (baseline,shadow)) or outcome not in (0,1):
            raise ValueError('invalid paired probability')
        differences.append((shadow-outcome)**2-(baseline-outcome)**2)
    n=len(differences)
    mean=fsum(differences)/n if n else None
    return {'sample_count':n, 'improved':sum(d<0 for d in differences),
            'worsened':sum(d>0 for d in differences), 'unchanged':sum(d==0 for d in differences),
            'mean_delta':mean,
            'sample_sd':(fsum((d-mean)**2 for d in differences)/(n-1))**.5 if n>1 else None,
            'min_delta':min(differences) if n else None, 'max_delta':max(differences) if n else None}


def compare(rows, matches, *, weight=.25, window=10, minimum=5, max_age_days=180):
    """Frozen baseline means, final scores, verified identities; strict earlier-date xG.
    Baseline provenance must be audited separately. Identical matches for both arms.
    """
    if isinstance(weight,bool) or not isinstance(weight,(int,float)) or not isfinite(weight) or not 0 <= weight <= 1:
        raise ValueError('invalid weight')
    if type(window) is not int or type(minimum) is not int or not 1 <= minimum <= window:
        raise ValueError("invalid window")
    if max_age_days is not None and (type(max_age_days) is not int or max_age_days < 1):
        raise ValueError("invalid history age")
    index = HistoryIndex(rows)
    history_by_match = index.by_match
    seen=set(); results=[]; paired_ids=[]; skipped=0; reasons=Counter()
    for m in matches:
        mid=m['match_id']; d=date.fromisoformat(m['date']); h=m['home_id']; a=m['away_id']
        if not all(map(valid_id, (mid, h, a))) or mid in seen or h==a: raise ValueError('invalid match identity')
        seen.add(mid)
        if m.get('identity_verified') is not True or m.get('baseline_frozen') is not True or m.get('final_verified') is not True:
            skipped+=1; reasons["unverified_match"]+=1; continue
        # A target match must not masquerade as an earlier history match.
        for row in history_by_match.get(mid, ()):
            if row['date'] != d or (row['team_id'], row['venue']) not in ((h, 'home'), (a, 'away')):
                raise ValueError('target/history identity conflict')
        goals=m['total_goals']; base=m['baseline_mean']
        if type(goals) is not int or goals<0: raise ValueError('invalid goals')
        over(base,2.5)
        hf=index.features(h,d,window,minimum,'home',max_age_days); af=index.features(a,d,window,minimum,'away',max_age_days)
        if hf['xg'] is None or af['xg'] is None:
            skipped+=1; reasons['insufficient_history']+=1; continue
        xmean=(hf['xg']+af['xga']+af['xg']+hf['xga'])/2
        shadow=(1-weight)*base+weight*xmean
        results.append((goals,base,shadow))
        paired_ids.append(mid)
    metrics={}
    for line in LINES:
        pairs = [(over(base,line), over(s,line), g>line) for g,base,s in results]
        n=len(pairs)
        b=fsum((base-y)**2 for base,_,y in pairs)/n if n else None
        x=fsum((shadow-y)**2 for _,shadow,y in pairs)/n if n else None
        positives=sum(y for _,_,y in pairs)
        observed = positives/n if n else None
        baseline_average = fsum(base for base,_,_ in pairs)/n if n else None
        shadow_average = fsum(shadow for _,shadow,_ in pairs)/n if n else None
        def loss(p, outcome):
            p=min(1-1e-12,max(1e-12,p))
            return -log(p) if outcome else -log1p(-p)
        bl=fsum(loss(base,y) for base,_,y in pairs)/n if n else None
        xl=fsum(loss(shadow,y) for _,shadow,y in pairs)/n if n else None
        metrics[str(line)]={'baseline_brier':b,'shadow_brier':x,'delta':x-b if n else None,
                            'baseline_log_loss':bl,'shadow_log_loss':xl,
                            'log_loss_delta':xl-bl if n else None,
                            'observed_rate':observed,
                            'baseline_mean_probability':baseline_average,
                            'shadow_mean_probability':shadow_average,
                            'baseline_calibration_bias':baseline_average-observed if n else None,
                            'shadow_calibration_bias':shadow_average-observed if n else None,
                            'paired_brier_detail':paired_brier_detail(pairs),
                            'baseline_reliability':reliability((base,y) for base,_,y in pairs),
                            'shadow_reliability':reliability((shadow,y) for _,shadow,y in pairs),
                            'positive_outcomes':positives,'negative_outcomes':n-positives,
                            'both_outcomes_observed':0<positives<n}
    return {'research_only':True,'paired_matches':len(results),'paired_match_ids':paired_ids,'skipped':skipped,'skip_reasons':dict(reasons),'candidate_matches':len(seen),'paired_coverage':len(results)/len(seen) if seen else None,'max_age_days':max_age_days,'window':window,'minimum':minimum,'weight':weight,'lines':metrics,'promotion_allowed':False}


def compare_age_windows(rows, matches, *, weight=.25, window=10, minimum=5):
    """Compare fixed windows on the same eligible matches; never promote a model.

    Coverage reports use all candidates. Common-cohort reports use the
    intersection, avoiding selection bias from comparing different cohorts.
    This is exploratory, not an independent holdout or a promotion decision.
    """
    rows, matches = list(rows), list(matches)
    days = (90, 150, 180)
    params = dict(weight=weight, window=window, minimum=minimum)
    coverage = {d: compare(rows, matches, max_age_days=d, **params) for d in days}
    common = set.intersection(*(set(coverage[d]['paired_match_ids']) for d in days))
    cohort = [m for m in matches if m['match_id'] in common]
    paired = {str(d): compare(rows, cohort, max_age_days=d, **params) for d in days}
    return {'research_only': True, 'promotion_allowed': False,
            'candidate_matches': len(matches), 'common_matches': len(cohort),
            'common_coverage': len(cohort)/len(matches) if matches else None,
            'coverage_by_window': {str(d): coverage[d]['paired_coverage'] for d in days},
            'common_cohort': paired}


def chronological_holdout(rows, matches, *, cutoff, weight=.25, window=10, minimum=5, min_training_matches=30, min_holdout_matches=30):
    """Choose an age window on earlier targets, evaluate it on later targets.

    Cutoff and weight must be fixed before inspecting holdout results. History
    remains walk-forward: only records strictly earlier than each target date
    are used. This does not establish source provenance or permit promotion.
    """
    if any(type(n) is not int or n < 1 for n in (min_training_matches, min_holdout_matches)):
        raise ValueError("invalid minimum sample size")
    if type(cutoff) is not str:
        raise ValueError('invalid holdout cutoff')
    split = date.fromisoformat(cutoff)
    if split.isoformat() != cutoff:
        raise ValueError('noncanonical holdout cutoff')
    rows = list(rows)
    earlier, later, seen = [], [], set()
    for m in matches:
        mid = m['match_id']
        if not valid_id(mid) or mid in seen:
            raise ValueError('invalid or duplicate holdout target')
        seen.add(mid)
        d = date.fromisoformat(m['date'])
        (earlier if d < split else later).append(m)
    params = dict(weight=weight, window=window, minimum=minimum)
    training = compare_age_windows(rows, earlier, **params)
    # Use only the earlier common cohort and an equally weighted Brier score
    # across the six nested goal lines; ties prefer the longer history.
    scores = {}
    for days, report in training['common_cohort'].items():
        values = [report['lines'][str(line)]['shadow_brier'] for line in LINES]
        if all(v is not None for v in values):
            scores[int(days)] = fsum(values)/len(values)
    selected = min(scores, key=lambda d: (scores[d], -d)) if scores and training["common_matches"] >= min_training_matches else None
    holdout = compare(rows, later, max_age_days=selected, **params) if selected is not None else None
    return {'research_only': True, 'promotion_allowed': False, 'cutoff': cutoff,
            'training_candidates': len(earlier), 'holdout_candidates': len(later),
            'training_common_matches': training['common_matches'],
            'training_scores': {str(k): v for k,v in scores.items()},
            'selected_age_days': selected, 'holdout': holdout,
            'min_training_matches': min_training_matches, 'min_holdout_matches': min_holdout_matches,
            'sample_status': ('insufficient_training' if selected is None else
                              'insufficient_holdout' if holdout['paired_matches'] < min_holdout_matches else
                              'minimum_sample_met'),
            'selection_rule': 'mean_six_line_brier_on_training_common_cohort'}
