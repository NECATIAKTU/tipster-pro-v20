"""Read-only goal probability reliability, not a locked-pick success report."""
from collections import defaultdict
from math import isfinite, sqrt
from olympus_lab.config import GOAL_LINES
from v20_robust_goal_challenger import evaluate

class Audit:
    def __init__(self):
        self.bins = defaultdict(lambda: [0,0.,0])
    def observe(self, day, league, model, probabilities, goals):
        if len(probabilities)!=len(GOAL_LINES) or any(not isfinite(p) or not 0<=p<=1 for p in probabilities) or any(a<b for a,b in zip(probabilities,probabilities[1:])):
            raise ValueError('invalid cumulative goal probabilities')
        for line,p in zip(GOAL_LINES,probabilities):
            for scope in ('ALL',league):
                for band in (str(min(9,int(p*10))), 'qualified' if p >= (.75 if line==1.5 else .65) else 'below'):
                    s=self.bins[(day.strftime('%Y-%m'),scope,model,str(line),band)]
                    s[0]+=1; s[1]+=p; s[2]+=int(goals>line)
    def report(self):
        result=[]
        for key,(n,expected,wins) in sorted(self.bins.items()):
            month,league,model,line,band=key
            p=wins/n; z=1.96; d=1+z*z/n; c=(p+z*z/(2*n))/d; r=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/d
            result.append(dict(month=month,league=league,model=model,line=line,band=band,n=n,mean_probability=expected/n,observed=p,correct=wins,wilson95=[max(0,c-r),min(1,c+r)],small_sample=n<30))
        return result

def run(history,split):
    audit=Audit(); summary=evaluate(history,split,observer=audit.observe)
    return {'research_only':True,'reused_data':True,'summary':summary,'reliability':audit.report()}
