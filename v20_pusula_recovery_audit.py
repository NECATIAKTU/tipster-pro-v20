from collections import Counter, defaultdict
from v20_kabul import read, write, OUT, utc
from v20_motor_inputs import MotorInputs
from v20_pusula_review import review

def main():
    gate=MotorInputs(*(read('v20_data/'+n) for n in ('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))
    rows=[]; counts=Counter()
    for ident in sorted(gate.fixtures):
        x=gate.get(ident,180); r=review(x['fixture'],x['history'],180); counts[r['recovery']['status']]+=1
        rows.append(dict(id=ident,fixture=x['fixture'],review=r))
    # Compare score veto with threshold-only policy on the same previously examined archive.
    a=read('v20_data/stage7_pusula_opportunities.json'); stats=defaultdict(lambda:dict(n=0,hits=0))
    for row in a['archive']:
        d=row['decision']; lines=[x for x in d['review_lines'] if x['threshold_met']]
        if not lines: continue
        l=max(lines,key=lambda x:x['line']); key='score_agrees' if l['score_agrees'] else 'score_veto'; stats[key]['n']+=1; stats[key]['hits']+=row['observed_goals']>l['line']
    report=dict(counts=dict(counts),n=len(rows),historical_threshold_audit=dict(stats),reused_archive=True,production=False,rows=rows)
    write(OUT/'stage7_pusula_recovery.json',report); print(counts,dict(stats))
if __name__=='__main__': main()
