"""Conservative Football.TXT research adapter; no UTC or production inference."""
import re
from datetime import date
MONTHS={m:i for i,m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),1)}
DAY=re.compile(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?$')
MATCH=re.compile(r'^(?:(\d{2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)-(\d+)(?:\s+\((\d+)-(\d+)\))?$')
def parse(text, league, season_years, source):
    rows={}; conflicts=set(); rejected=[]; unscored=0; current=None
    for i, raw in enumerate(text.splitlines(),1):
        line=raw.strip()
        if not line or line.startswith(('#','=','▪')): continue
        d=DAY.fullmatch(line)
        if d:
            weekday,month,day,year=d.groups(); current=None
            try:
                years=[int(year)] if year else season_years
                options=[date(y,MONTHS[month],int(day)) for y in years]
                options=[x for x in options if x.year in season_years and x.strftime('%a')==weekday]
                if len(options)==1: current=options[0]
            except (ValueError,KeyError): pass
            if current is None: rejected.append(i)
            continue
        m=MATCH.fullmatch(line)
        if not m:
            if ' v ' in line and not re.search(r'\d+-\d+',line): unscored+=1
            else: rejected.append(i)
            continue
        time,h,a,x,y,hx,hy=m.groups(); x,y=int(x),int(y)
        ht=None if hx is None else [int(hx),int(hy)]
        if current is None or h.casefold()==a.casefold() or max(x,y)>30 or (ht and (ht[0]>x or ht[1]>y)):
            rejected.append(i); continue
        key=(league,current.isoformat(),h.casefold(),a.casefold())
        r=dict(league=league,match_date=current.isoformat(),home=h,away=a,home_goals=x,away_goals=y,half_time=ht,source=source,precision='date',production=False)
        if key in rows and rows[key]!=r: conflicts.add(key)
        else: rows[key]=r
    return dict(records=[v for k,v in rows.items() if k not in conflicts],rejected_lines=rejected,unscored=unscored,conflicts=len(conflicts),production=False)
