"""146–155: owner-only, read-only motor diagnostics; no probability modification."""
from collections import Counter
from motor_ulke_filtresi import sahip, DAGILIM
from v20_goal_choice import choose, LINES

MOTORS=tuple(DAGILIM)[:-1]  # HADES is next stage

def audit(rows):
    reports={m:Counter() for m in MOTORS}; seen=set(); issues=Counter()
    for row in rows:
        try:
            ident=row['id']; owner=sahip(row['fixture']['lig'])
            if not isinstance(ident,str) or not ident or ident in seen: raise ValueError()
            seen.add(ident)
            if owner not in reports: issues['outside_scope']+=1; continue
            c=reports[owner]; c['fixtures']+=1
            p=row.get('predictions',{}).get(owner)
            if p is None: c['missing']+=1; continue
            try:
                if p.get('publish') is not False: raise ValueError()
                choice=choose(p['probabilities'])
                c['valid']+=1; c[choice]+=1
                if p['probabilities']['1.5']>=65 and choice=='RISKLI': c['no_1_5_fallback']+=1
            except (ValueError,TypeError,KeyError,AttributeError): c['invalid']+=1
        except (ValueError,TypeError,KeyError,AttributeError): issues['invalid_fixture']+=1
    return dict(research_only=True,promotion_allowed=False,motors={m:dict(c) for m,c in reports.items()},issues=dict(issues))
