"""Shadow-only selection contract; does not change model probabilities or scores."""
from v20_goal_choice import choose
from v20_pusula_v3 import predict, LINES

def select(result):
    if result is None:
        return {'choice':'RISKLI','reason':'insufficient_data','production':False}
    p=result.get('probabilities')
    if not isinstance(p, (list, tuple)) or len(p)!=6:
        raise ValueError('invalid probabilities')
    vector=dict(zip(map(str,LINES),p))
    choice=choose(vector,unit=True)
    reason='no_eligible_line' if choice=='RISKLI' else 'eligible'
    return {'choice':choice,'reason':reason,'probabilities':{k:x*100 for k,x in vector.items()},'score':None,'production':False}

def candidate(fixture,history,days):
    return select(predict(fixture,history,days,.2))
