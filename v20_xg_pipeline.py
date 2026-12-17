"""Independent per-fixture research orchestration; never writes production state."""
from v20_xg_consensus import consensus_research
from v20_xg_stability import stability_profile
from v20_xg_burst import burst_profile
from v20_xg_opponent import opponent_adjusted
from v20_xg_efficiency import efficiency
from v20_xg_coherence import LINES
from collections.abc import Mapping


def research_pipeline(rows, fixtures, scores=None):
    rows, fixtures = list(rows), list(fixtures)
    scores = None if scores is None else list(scores)
    results = []
    for f in fixtures:
        if not isinstance(f, Mapping):
            results.append(dict(match_id=None, diagnostics={},
                                errors={'fixture': 'TypeError'}, probabilities=None))
            continue
        report = dict(match_id=f.get('match_id'), diagnostics={}, errors={}, probabilities=None)
        def run(name, fn):
            try:
                report['diagnostics'][name] = fn()
            except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
                report['errors'][name] = type(exc).__name__
        def core():
            return consensus_research(rows, f['home_id'], f['away_id'], f['date'])
        run('consensus', core)
        c = (report['diagnostics'].get('consensus') or {}).get('consensus')
        if c is not None:
            report['probabilities'] = {k:c['lines'][k]['median'] for k in LINES}
            report['research_candidate'] = c['research_candidate']
        for side, venue in [('home','home'),('away','away')]:
            def args(): return rows, f[side+'_id'], f['date']
            run(side+'_stability', lambda: stability_profile(*args(), venue=venue))
            run(side+'_burst', lambda: burst_profile(*args(), venue=venue))
            run(side+'_opponent', lambda: opponent_adjusted(*args()))
            if scores is not None:
                run(side+'_efficiency', lambda: efficiency(rows,scores,f[side+'_id'],f['date'],venue=venue))
        results.append(report)
    return dict(research_only=True,promotion_allowed=False,results=results)
