"""Date-only Championship research adapter. No production/lock writes."""
from datetime import date, timedelta
from pathlib import Path
import json
from collections import Counter
from v20_open_europe_offline import load, history_before
from mersin_lab.motorlar import pusula
ROOT=Path(__file__).resolve().parent/'v20_data'

def research_view(history, bank, fixture_day, as_of, days):
    if type(fixture_day) is not date or type(as_of) is not date or not 2<=days<=1095:
        raise ValueError('invalid research window')
    # Conservative common cutoff for date-only and timestamped records.
    cutoff=min(fixture_day-timedelta(days=2),as_of-timedelta(days=2))
    start=fixture_day-timedelta(days=days)
    old=[r for r in history if r['lig']=='eng.2' and start<=date.fromisoformat(r['tarih'][:10])<=cutoff]
    extra=[r for r in history_before(bank,'eng.2',fixture_day,days) if date.fromisoformat(r['match_date'])<=cutoff]
    # A date overlap is rejected rather than guessing aliases across sources.
    if {r['tarih'][:10] for r in old}&{r['match_date'] for r in extra}:
        raise ValueError('overlapping sources require identity reconciliation')
    return old,extra

def audit(root=ROOT):
    def read(name):return json.loads((root/name).read_text(encoding='utf-8'))
    bank=load(root/'open_championship_extended_stage7.json'); history=read('history.json')
    fixtures=read('team_stage5.json'); prior=read('stage7_pusula_empirical.json')['fixtures']['rows']
    as_of=date.fromisoformat(fixtures['as_of'][:10]); rows=[]; counts={str(d):Counter() for d in (365,730,1095)}
    for f in fixtures['rows']:
        if f['league']!='eng.2' or prior.get(f['id'],{}).get('status')!='low':continue
        day=date.fromisoformat(f['kickoff'][:10]); windows={}
        for d in (365,730,1095):
            old,extra=research_view(history,bank,day,as_of,d); a=pusula(old); b=pusula(old+extra)
            status='candidate' if b and any(p>=.65 for p in b[1:]) else 'near_review' if b and b[1]>=.60 else 'low' if b else 'missing'
            counts[str(d)][status]+=1
            windows[str(d)]=dict(old_count=len(old),extra_count=len(extra),old_probabilities=a,expanded_probabilities=b,status=status)
        rows.append(dict(id=f['id'],windows=windows,publish=False,locked=False))
    return dict(production=False,as_of=as_of.isoformat(),fixture_count=len(rows),counts={k:dict(v) for k,v in counts.items()},rows=rows)

if __name__=='__main__':
    report=audit(); (ROOT/'stage7_championship_extended_research.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(report['fixture_count'],report['counts'])
