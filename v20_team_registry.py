"""Offline league-scoped fixture identity audit; no live activation."""
from collections import defaultdict, Counter
from datetime import datetime, timezone
from guvenli_eslestirme import match_fixture, norm
from v20_kabul import snapshot_now, read, write, OUT, utc
from v20_team_identity import canonical
import hashlib, json


def team_id(league, name):
    return hashlib.sha256(json.dumps([league,name],ensure_ascii=False).encode()).hexdigest()

def audit(history, fixtures, aliases, now):
    rosters = defaultdict(set)
    for r in history:
        if utc(r['tarih']) < now:
            rosters[r['lig']].update(canonical(r['lig'],name,aliases) for name in (r['ev'],r['dep']))
    rows=[]; counts=Counter(); leagues=defaultdict(Counter)
    for ident,r in sorted(fixtures.items()):
        if r.get('durum') != 'SCHEDULED': continue
        try: kickoff=utc(r['tarih'])
        except (ValueError, TypeError, KeyError, AttributeError):
            counts['invalid_kickoff']+=1; continue
        if kickoff<=now: counts['expired']+=1; continue
        league=r['lig_kodu']; roster=sorted(rosters.get(league,()))
        match=match_fixture(r['ev_sahibi'],r['deplasman'],roster,league,aliases)
        status='no_history' if not roster else match['status']
        counts[status]+=1; leagues[league][status]+=1
        ids = {side:team_id(league,match[side]['team']) for side in ('home','away')} if status=='matched' else None
        rows.append(dict(id=ident,league=league,kickoff=r['tarih'],home=r['ev_sahibi'],away=r['deplasman'],status=status,match=match,team_ids=ids,production_eligible=False))
    return dict(as_of=now.isoformat(),live_verified=False,counts=dict(counts),leagues={k:dict(v) for k,v in leagues.items()},roster_teams=sum(map(len,rosters.values())),rows=rows)


def main():
    bank=read('dunya_veri_merkezi/veri_bankasi.json')
    from v20_dvm_gate import eligible_fixtures
    now=snapshot_now()
    result=audit(read('v20_data/history.json'),eligible_fixtures(bank,now),read('dogrulanmis_aliaslar.json'),now)
    write(OUT/'team_stage5.json',result); print(result['counts'])
if __name__=='__main__': main()
