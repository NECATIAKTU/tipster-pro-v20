"""Research-only matched-cohort comparison of fixed form and age windows."""
from v20_xg_shadow import compare


def compare_form_grid(rows, targets):
    rows, targets = list(rows), list(targets)
    configs = [(w, d) for w in (5, 10, 15) for d in (90, 150, 180)]
    reports = {(w,d): compare(rows, targets, window=w, minimum=w, max_age_days=d) for w,d in configs}
    common = set.intersection(*(set(r['paired_match_ids']) for r in reports.values()))
    cohort = [m for m in targets if m['match_id'] in common]
    return {'research_only': True, 'promotion_allowed': False,
            'candidate_matches': len(targets), 'common_matches': len(cohort),
            'coverage': {f'{w}/{d}': reports[w,d]['paired_coverage'] for w,d in configs},
            'common_cohort': {f'{w}/{d}': compare(rows, cohort, window=w, minimum=w, max_age_days=d) for w,d in configs}}
