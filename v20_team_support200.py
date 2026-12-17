"""Read-only, league-scoped historical support audit. Never authorizes publication."""
import unicodedata
from collections import defaultdict
from datetime import datetime

def norm(s):
    return ' '.join(unicodedata.normalize('NFKC', s).casefold().split())

def audit(gaps, history):
    index=defaultdict(list)
    for r in history:
        for key in ('ev','dep'):
            index[r['lig'],norm(r[key])].append(r)
    out=[]
    for g in gaps:
        cutoff=datetime.fromisoformat(g['kickoff'])
        teams=[]
        for side in ('home','away'):
            rows=index[g['league'],norm(g[side])]
            prior={(r['tarih'],norm(r['ev']),norm(r['dep'])) for r in rows if datetime.fromisoformat(r['tarih']) < cutoff}
            teams.append(dict(team=g[side],team_id=g[side+'_team_id'],prior_matches=len(prior),historical_names=sorted({r[k] for r in rows for k in ('ev','dep') if norm(r[k])==norm(g[side])})))
        out.append(dict(league=g['league'],event_id=g['event_id'],status=g['status'],teams=teams,publish=False))
    return dict(production=False,publication_blocked=True,rows=out)
