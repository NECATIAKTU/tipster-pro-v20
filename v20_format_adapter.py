"""Opt-in research format adapter. No writes, no inferred dates or scores."""
import csv, io, json, re
from datetime import date
FIELDS={'home':('home','HomeTeam','home_team','team1'),'away':('away','AwayTeam','away_team','team2'),'home_goals':('home_goals','FTHG','home_score'),'away_goals':('away_goals','FTAG','away_score'),'match_date':('match_date','Date','date'),'league':('league','league_code')}
def goal(v):
    if type(v) is int and v>=0: return v
    if isinstance(v,str) and re.fullmatch(r'[0-9]{1,3}',v.strip()): return int(v)
    raise ValueError('invalid_score')
def normalize(rows, league, cutoff):
    end=date.fromisoformat(cutoff); accepted=[]; rejected=[]
    for i,r in enumerate(rows,1):
        try:
            if not isinstance(r,dict): raise ValueError('invalid_row')
            out={}
            for field,aliases in FIELDS.items():
                vals=[r[k] for k in aliases if k in r and r[k] is not None and r[k]!='']
                if field=='league': vals=vals or [league]
                if not vals: raise ValueError('missing_'+field)
                vals=[goal(v) if field.endswith('_goals') else v.strip() if isinstance(v,str) else None for v in vals]
                if None in vals or any(v!=vals[0] for v in vals): raise ValueError('conflicting_'+field)
                out[field]=vals[0]
            if out['league']!=league: raise ValueError('wrong_league')
            if not out['home'] or not out['away'] or out['home'].casefold()==out['away'].casefold(): raise ValueError('invalid_teams')
            d=date.fromisoformat(out['match_date'])
            if d.isoformat()!=out['match_date'] or d>=end: raise ValueError('invalid_or_future_date')
            accepted.append(out)
        except (ValueError,TypeError) as e: rejected.append({'row':i,'reason':str(e)})
    return accepted,rejected

def parse(body, fmt, league, cutoff):
    s=body.decode('utf-8-sig')
    if fmt=='csv':
        reader=csv.DictReader(io.StringIO(s)); rows=list(reader)
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames): raise ValueError('invalid_header')
        rows=[None if None in r else r for r in rows]
    elif fmt=='json':
        rows=json.loads(s)
        if isinstance(rows,dict): rows=rows.get('records')
        if not isinstance(rows,list): raise ValueError('invalid_schema')
    else: raise ValueError('unknown_format')
    return normalize(rows,league,cutoff)
