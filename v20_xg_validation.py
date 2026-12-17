"""Fixed chronological holdout comparison, research only; no fitted calibration."""
from datetime import date
from v20_xg_walkforward import evaluate
from v20_xg_consensus import LINES
from v20_xg_features import valid_id


def validate(rows, fixtures, split, minimum=30):
    if type(split) is not date or type(minimum) is not int or minimum < 1:
        raise ValueError('invalid validation settings')
    rows, fixtures = list(rows), list(fixtures)
    seen = set()
    for f in fixtures:
        if not valid_id(f.get('league_id')) or type(f.get('date')) is not date or f['match_id'] in seen:
            raise ValueError('invalid league, date or duplicate fixture')
        seen.add(f['match_id'])
    groups = {'global': fixtures}
    groups.update({('league', league): [f for f in fixtures if f['league_id']==league] for league in sorted({f['league_id'] for f in fixtures})})
    def compare(group):
        result = {}
        for days in (90,150,180):
            periods = {}
            for name, subset in [('development',[f for f in group if f['date']<split]),('holdout',[f for f in group if f['date']>=split])]:
                r = evaluate(rows,subset,max_age_days=days)
                r['sample_sufficient'] = r['evaluated'] >= minimum
                for lines in r['metrics'].values():
                    for k in LINES:
                        m=lines[k]
                        m['calibration_gap'] = m['mean_probability']-m['observed_rate'] if m['n'] else None
                periods[name]=r
            result[str(days)]=periods
        return result
    return dict(research_only=True,promotion_allowed=False,split=split.isoformat(),minimum=minimum,global_results=compare(groups['global']),leagues={k[1]:compare(v) for k,v in groups.items() if isinstance(k,tuple)},warning='Coverage may differ by window; no winner selected. Holdout is not used to fit parameters.')
