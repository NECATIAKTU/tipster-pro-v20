"""Evidence-scoped provider label equivalence; never changes global team aliases."""
from v20_kabul import norm
from v20_team_identity import canonical

# ESPN scoreboard and summary event 401841338: identical team ID 3458, roles,
# kickoff and score; labels Athletico-PR / Athletico Paranaense.
RULES={('bra.1','3458'):frozenset(('Athletico-PR','Athletico Paranaense'))}

def summary_team_matches(league,expected,actual,expected_id=None,actual_id=None):
    if expected_id is not None and str(actual_id)!=expected_id:return False
    if norm(canonical(league,expected))==norm(canonical(league,actual)):return True
    # No approximate matching, no alias without independently matching provider IDs.
    return bool(expected_id and str(actual_id)==expected_id and frozenset((expected,actual))==RULES.get((league,expected_id)))
