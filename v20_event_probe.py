"""Read-only verification of quarantined ESPN event IDs; never promotes history."""
import json,re
from datetime import datetime,timezone
from v20_provider_probe import fetch,LIMIT
from v20_kabul import read,write,OUT,utc,norm
from v20_security import guard
from v20_team_identity import canonical
from v20_summary_identity188 import summary_league_matches
from v20_regulation_status188 import regulation_final
from v20_summary_team189 import summary_team_matches


def verify(row, get=fetch, now=None):
    result={k:row.get(k) for k in ('league','event_id','home','away','score')}
    result.update(status='FAILED',promoted=False)
    try:
        league, ident=row['league'],row['event_id']
        if row['status']!='PROVIDER_REVIEW_REQUIRED' or not isinstance(ident,str) or not re.fullmatch(r'[0-9]{1,20}',ident) or not re.fullmatch(r'[a-z0-9]+(?:\.[a-z0-9]+)+',league):
            raise ValueError('Unresolved or invalid event identity')
        raw=get(f'https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/summary?event={ident}')
        if len(raw)>LIMIT: raise ValueError('Response too large')
        header=json.loads(raw)['header']
        if str(header['id'])!=ident: raise ValueError('Event ID mismatch')
        if not summary_league_matches(header,league): raise ValueError('League not independently confirmed')
        comps=header['competitions']
        if len(comps)!=1 or str(comps[0]['id'])!=ident: raise ValueError('Competition ID mismatch')
        comp=comps[0]
        if not regulation_final(comp['status']): raise ValueError('Not a confirmed final match')
        teams=comp['competitors']
        if len(teams)!=2 or {t['homeAway'] for t in teams}!={'home','away'}: raise ValueError('Invalid team roles')
        by_role={t['homeAway']:t for t in teams}
        ids_present='home_team_id' in row or 'away_team_id' in row
        if ids_present and (any(not isinstance(row.get(k),str) or not re.fullmatch(r'[0-9]{1,20}',row[k]) for k in ('home_team_id','away_team_id')) or row['home_team_id']==row['away_team_id']):raise ValueError('Invalid expected team IDs')
        for role,key in [('home','home'),('away','away')]:
            team=by_role[role]['team'];expected_id=row.get(role+'_team_id')
            if not summary_team_matches(league,row[key],team['displayName'],expected_id,team.get('id')):raise ValueError('Team mismatch')
        scores=[by_role[r]['score'] for r in ('home','away')]
        if any(not re.fullmatch(r'[0-9]{1,2}',str(s)) for s in scores) or [int(s) for s in scores]!=row['score']: raise ValueError('Score mismatch')
        kickoff=utc(comp['date'])
        if kickoff >= (now or datetime.now(timezone.utc)): raise ValueError('Future kickoff')
        result.update(status='MATCH_CONFIRMED_REVIEW_ONLY',verified_kickoff=kickoff.isoformat(),matches_archived_time=any(utc(e['kickoff'])==kickoff for e in row['evidence']))
    except Exception as exc:
        result.update(status='FAILED',error=str(exc)[:300])
    return result


def report(groups,get=fetch):
    rows=[verify(r,get) for r in groups]
    return {'production':False,'live_verified':False,'checked_at':datetime.now(timezone.utc).isoformat(),'groups':rows,'confirmed':sum(r['status']=='MATCH_CONFIRMED_REVIEW_ONLY' for r in rows),'promoted':0}

if __name__=='__main__':
    guard(); result=report(read('v20_data/event_review_stage6.json')['groups']); write(OUT/'event_probe_stage6.json',result); guard()
    print('ESPN event review:',result['confirmed'],'/',len(result['groups']))
    if not result['groups'] or result['confirmed']!=len(result['groups']): raise SystemExit(1)
