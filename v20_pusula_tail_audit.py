"""Retrospective selection audit; no production calibration or threshold changes."""
from collections import defaultdict, Counter
from v20_pusula_v3 import features, LINES
from v20_pusula_selection import select
from v20_kabul import utc, read, write, OUT

def summarize(cases):
    reasons=Counter(); lines={str(l):{'n':0,'hits':0,'eligible':0,'eligible_hits':0,'selected':0,'selected_hits':0,'brier_sum':0.,'prob_sum':0.} for l in LINES}
    for p,s,g in cases:
        choice=select({'probabilities':p,'experimental_score':s}); reasons[choice['reason']]+=1
        for l,x in zip(LINES,p):
            a=lines[str(l)]; y=int(g>l); a['n']+=1; a['hits']+=y; a['brier_sum']+=(x-y)**2; a['prob_sum']+=x
            if x>=.65: a['eligible']+=1; a['eligible_hits']+=y
            if choice['choice']==f'{l} UST': a['selected']+=1; a['selected_hits']+=y
    for a in lines.values():
        a['brier']=a.pop('brier_sum')/a['n'] if a['n'] else None
        a['mean_probability']=a.pop('prob_sum')/a['n'] if a['n'] else None
        a['selected_hit_rate']=a['selected_hits']/a['selected'] if a['selected'] else None
    return {'n':len(cases),'reasons':dict(reasons),'lines':lines,'production':False,'calibration_approved':False}

def audit(history,days):
    groups=defaultdict(list); cases=[]
    for r in history: groups[r['lig']].append(r)
    for rows in groups.values():
        rows.sort(key=lambda r:utc(r['tarih']))
        for i,r in enumerate(rows):
            f=features(r,rows[:i],days)
            if f is not None:
                b,p,s,_=f; cases.append((utc(r['tarih']),[.8*x+.2*y for x,y in zip(b,p)],s[.2],r['ev_gol']+r['dep_gol']))
    cases.sort(key=lambda x:x[0]); cutoff=cases[int(len(cases)*.7)][0]
    result=summarize([(p,s,g) for t,p,s,g in cases if t>=cutoff]); result['cutoff']=cutoff.isoformat(); result['reused_archive']=True
    return result

if __name__=='__main__':
    h=read('v20_data/history.json'); write(OUT/'stage7_pusula_tail_audit.json',{'windows':{str(d):audit(h,d) for d in (90,150,180)},'production':False})
