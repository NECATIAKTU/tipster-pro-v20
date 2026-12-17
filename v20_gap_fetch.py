"""Optional research download; no production writes or automatic execution."""
from datetime import date
from urllib.request import urlopen
import json
from v20_owner_gap_plan import CATALOGUE
from motor_ulke_filtresi import sahip

def parse(payload, league, cutoff):
    end=date.fromisoformat(cutoff); rows={}; conflicts=set()
    for m in payload['matches']:
        try:
            d=date.fromisoformat(m['date']); h=m['team1'].strip(); a=m['team2'].strip(); x,y=m['score']['ft']
            if d>=end or not h or not a or h.casefold()==a.casefold() or any(type(g) is not int or g<0 for g in (x,y)): continue
        except (KeyError,TypeError,ValueError,AttributeError): continue
        k=(str(d),h.casefold(),a.casefold())
        if k in rows and (rows[k]['home_goals'],rows[k]['away_goals'])!=(x,y): conflicts.add(k)
        rows[k]=dict(league=league,match_date=str(d),home=h,away=a,home_goals=x,away_goals=y,source='openfootball',research_only=True)
    return [v for k,v in sorted(rows.items()) if k not in conflicts]

def download(url):
    with urlopen(url,timeout=20) as r:
        return json.loads(r.read(8_000_001))

def collect(cutoff, fetch=download):
    report=[]; records=[]
    for league,(country,stem) in CATALOGUE.items():
        url=f'https://openfootball.github.io/europe/{country}/{stem}.json'
        try:
            rows=parse(fetch(url),league,cutoff); records.extend(rows)
            report.append(dict(league=league,motor=sahip(league),url=url,records=len(rows),status='downloaded' if rows else 'empty'))
        except Exception as e:
            report.append(dict(league=league,motor=sahip(league),url=url,records=0,status='failed',error=str(e)))
    return dict(records=records,report=report,research_only=True,production=False)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--cutoff',required=True); args=p.parse_args()
    print(json.dumps(collect(args.cutoff),ensure_ascii=False,indent=2))
