"""Exact ESPN summary league identity; support observed singular and legacy list schemas."""
def summary_league_matches(header,expected):
    if not isinstance(header,dict) or not isinstance(expected,str) or not expected:
        return False
    found=False
    # Never prefer one format over a contradictory second format.
    if 'league' in header:
        single=header['league']
        if not isinstance(single,dict) or single.get('slug')!=expected:
            return False
        found=True
    if 'leagues' in header:
        many=header['leagues']
        if (not isinstance(many,list) or not many or
                any(not isinstance(x,dict) or x.get('slug')!=expected for x in many)):
            return False
        found=True
    return found
