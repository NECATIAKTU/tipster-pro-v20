"""Read-only audit of reported choice bias and unique archived TOP selections."""
from collections import Counter, defaultdict
from datetime import datetime
from math import isfinite

def audit_choices(decisions, history):
    methods = {}
    for method in decisions['experimental_methods']:
        counts = Counter()
        for engine in decisions['engines'].values():
            counts.update(engine['method_comparisons'][method]['categories'])
        methods[method] = dict(counts)
    groups = defaultdict(set)
    raw = Counter()
    invalid = 0
    for batch in history.values():
        results = defaultdict(list)
        for row in batch['results']:
            results[(row['match_id'], row['line'])].append(row)
        for pick in batch['predictions']:
            try:
                created = datetime.fromisoformat(batch['created_at'])
                kickoff = datetime.fromisoformat(pick['kickoff'])
                line = pick['line']
                if created.utcoffset() is None or kickoff.utcoffset() is None or created >= kickoff or pick['engine'] != batch['engine'] or type(line) not in (float,int) or line not in (1.5,2.5,3.5,4.5,5.5,6.5):
                    raise ValueError('invalid pick')
                matches = results[(pick['match_id'], line)]
                if len(matches) != 1: raise ValueError('ambiguous result')
                result = matches[0]; status = result['result']; score = result['actual_score']
                if status == 'BEKLIYOR':
                    if score is not None: raise ValueError('pending with score')
                elif status in ('DOGRU','YANLIS'):
                    if not isinstance(score,list) or len(score)!=2 or any(type(x) is not int or x<0 for x in score) or (sum(score)>line) != (status=='DOGRU'): raise ValueError('inconsistent result')
                else: raise ValueError('unknown status')
                raw[status]+=1
                groups[(batch['engine'],pick['match_id'],line)].add((status,tuple(score) if score is not None else None))
            except (KeyError,ValueError,TypeError,AttributeError):
                invalid+=1
    unique=Counter()
    for states in groups.values():
        settled={s for s in states if s[0]!='BEKLIYOR'}
        unique['CONFLICT' if len(settled)>1 else next(iter(settled))[0] if settled else 'BEKLIYOR']+=1
    return {'research_only':True,'production_gate':False,'experimental_method_counts':methods,'raw_list_entries':dict(raw),'unique_engine_match_line':dict(unique),'invalid_entries':invalid}
