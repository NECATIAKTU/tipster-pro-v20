"""Read-only coverage inventory for explicitly supplied OpenPlay export folders."""
import argparse
import json
from pathlib import Path
from collections import Counter
from v20_openplay_coverage import coverage


def inventory(folders):
    sources = []
    seen = set()
    for folder in folders:
        path = Path(folder).resolve()
        if path in seen:
            continue
        seen.add(path)
        try:
            result = coverage(path)
            sources.append({'folder': str(path), 'status': 'AUDITED_EXPORT',
                            'summary': result['summary'],
                            'coverage_states': dict(Counter(r['status'] for r in result['matches']))})
        except (OSError, ValueError, TypeError, KeyError, ArithmeticError) as exc:
            sources.append({'folder': str(path), 'status': 'UNUSABLE_EXPORT',
                            'error': type(exc).__name__})
    return {'research_only': True, 'promotion_allowed': False,
            'sources': sources, 'source_truth_verified': False,
            'warning': 'Observed rows only; no full match, team xGA or live source verification. No cross-source totals.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs='*')
    print(json.dumps(inventory(parser.parse_args().folders), allow_nan=False, indent=2))
