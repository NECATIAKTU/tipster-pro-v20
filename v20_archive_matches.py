"""Read-only JSON research intake; explicit league mapping, no kickoff inference."""
import json
from datetime import date

def parse_json(raw, league, source, min_date, max_date):
    rows={}; conflicts=set(); rejected=0; unscored=0
    for m in json.loads(raw)['matches']:
        try:
            d=date.fromisoformat(m['date']); h=m['team1'].strip(); a=m['team2'].strip()
            if not min_date<=d<=max_date or not h or not a or h.casefold()==a.casefold(): raise ValueError()
            ft=m.get('score',{}).get('ft')
            if ft is None: unscored+=1; continue
            if len(ft)!=2 or any(type(x)!=int or not 0<=x<=30 for x in ft): raise ValueError()
            ht=m.get('score',{}).get('ht')
            if ht is not None and (len(ht)!=2 or any(type(x)!=int or not 0<=x<=y for x,y in zip(ht,ft))): raise ValueError()
            k=(league,d.isoformat(),h.casefold(),a.casefold())
            r=dict(league=league,match_date=d.isoformat(),home=h,away=a,home_goals=ft[0],away_goals=ft[1],half_time=ht,second_half=None if ht is None else [ft[0]-ht[0],ft[1]-ht[1]],source=source,precision='date',production=False)
            if k in rows and rows[k]!=r: conflicts.add(k)
            else: rows[k]=r
        except (ValueError,TypeError,KeyError,AttributeError): rejected+=1
    return dict(records=[v for k,v in rows.items() if k not in conflicts],conflicts=len(conflicts),rejected=rejected,unscored=unscored,production=False)
