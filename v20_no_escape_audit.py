"""Read-only decision policy audit; never modifies engine outputs or locks."""
from collections import Counter
from v20_kabul import LINES, read, write, ROOT
from v20_goal_choice import choose


def audit(report):
    result = {}
    for engine, section in report['engines'].items():
        counts = Counter()
        for row in section['matches']:
            counts['rows'] += 1
            if row.get('experimental_line') == 1.5:
                counts['old_1.5'] += 1
            try:
                p = {}
                for candidate in row['candidates']:
                    line = str(candidate['line'])
                    value = candidate['probability']
                    if line in p or type(value) not in (int, float) or not 0 <= value <= 1:
                        raise ValueError('invalid candidate')
                    p[line] = value
                if set(p) != set(LINES):
                    raise ValueError('incomplete vector')
                choice = choose(p, unit=True)
            except (KeyError, TypeError, ValueError):
                counts['invalid'] += 1
                continue
            counts[choice] += 1
        result[engine] = dict(counts)
    return dict(production=False, archive_modified=False, threshold=65, engines=result)

if __name__ == '__main__':
    report = audit(read('olympus_lab/reports/decision_engine.json'))
    write(ROOT/'V20_PLAN_23_NO_ESCAPE_REPORT.json', report)
    print(report)
