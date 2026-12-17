"""Discover explicitly mapped league files in the public JSON catalogue; research only."""
from v20_gap_fetch import parse, download
from motor_ulke_filtresi import sahip
from datetime import date
BASE='https://api.github.com/repos/openfootball/football.json/contents/'
RAW='https://raw.githubusercontent.com/openfootball/football.json/master/'
COUNTRIES={'eng':'en','ger':'de','esp':'es','ita':'it','fra':'fr'}
def discover(report, cutoff, fetch=download):
    year=date.fromisoformat(cutoff).year
    seasons=[f'{year-1}-{str(year)[-2:]}',f'{year}-{str(year+1)[-2:]}']
    targets={COUNTRIES[r['league'].split('.')[0]]+'.'+r['league'].split('.')[1]+'.json':r['league'] for rows in report['motors'].values() for r in rows if r['status']!='present' and r['league'].split('.')[0] in COUNTRIES and len(r['league'].split('.'))==2}
    results=[]; errors=[]
    for season in seasons:
        try:
            entries=fetch(BASE+season)
            for item in entries:
                name=item.get('name')
                if name not in targets or item.get('type')!='file': continue
                league=targets[name]; url=RAW+season+'/'+name
                try:
                    rows=parse(fetch(url),league,cutoff)
                    results.append(dict(league=league,motor=sahip(league),season=season,url=url,records=rows))
                except Exception as e: errors.append(dict(league=league,season=season,error=str(e)))
        except Exception as e: errors.append(dict(season=season,error=str(e)))
    return dict(results=results,errors=errors,research_only=True,production=False)
