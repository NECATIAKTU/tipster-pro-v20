"""Validate date-only records without inventing kickoff or publishing them."""
from datetime import date
from collections import defaultdict, Counter
from v20_kabul import norm, utc, read, write, OUT, snapshot_now
from v20_team_identity import canonical

def inspect(rows, history, now):
    groups=defaultdict(list); invalid=[]; counts=Counter()
    for r in rows:
        try:
            d=date.fromisoformat(r['tarih'])
            if d.isoformat()!=r['tarih'] or d>=now.date(): raise ValueError('date')
            l=r['lig_kodu']; h=canonical(l,r['ev_sahibi']); a=canonical(l,r['deplasman'])
            if not all(isinstance(x,str) and x.strip() for x in (l,h,a)) or norm(h)==norm(a): raise ValueError('teams')
            s=(r['ev_gol'],r['dep_gol'])
            if any(type(x) is not int or not 0<=x<=30 for x in s) or r['durum']!='FINISHED': raise ValueError('score/status')
            groups[(l,d.isoformat(),norm(h),norm(a))].append((s,r))
        except (ValueError,TypeError,KeyError,AttributeError) as e: invalid.append({'row':r,'reason':str(e)})
    exact=defaultdict(list)
    for r in history: exact[(r['lig'],utc(r['tarih']).date().isoformat(),norm(r['ev']),norm(r['dep']))].append(r)
    details=[]
    for k, values in sorted(groups.items()):
        scores={s for s,_ in values}; timed=exact[k]
        if len(scores)!=1: status='REFERENCE_CONFLICT'
        elif len(timed)>1: status='AMBIGUOUS_TIMED_MATCH'
        elif timed: status='TIMED_SCORE_AGREES' if (timed[0]['ev_gol'],timed[0]['dep_gol']) in scores else 'TIMED_SCORE_CONFLICT'
        else: status='REFERENCE_ONLY'
        counts[status]+=len(values)
        details.append({'identity':list(k),'status':status,'rows':len(values),'scores':[list(s) for s in sorted(scores)]})
    return {'production':False,'as_of':now.isoformat(),'raw_count':len(rows),'counts':dict(counts),'invalid_count':len(invalid),'invalid':invalid,'groups':details,'promoted':0,'note':'Date-only references never enter timed history; same UTC date and score are not proof of kickoff.'}

if __name__=='__main__':
    report=inspect(read('v20_data/date_only_reference.json'),read('v20_data/history.json'),snapshot_now())
    write(OUT/'date_reference_stage6.json',report)
    print('Date reference:',report['raw_count'],report['counts'],'invalid',report['invalid_count'])
