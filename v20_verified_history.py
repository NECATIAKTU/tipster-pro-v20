"""Independently recheck review results; create an isolated candidate history, never publish."""
from datetime import datetime, timezone
from v20_kabul import OUT, read, write, utc, normalize, key, norm
from v20_ingest_restore import validate
from v20_ingest_commit import NAME, payload_hash
from v20_event_probe import verify
from v20_dvm_gate import blocked_keys, is_blocked
from v20_run_lock import workspace_lock
from v20_security import guard
from v20_provider_probe import fetch


def build(review, history, bank, now, get=fetch):
    validate(review)
    if utc(review['checked_at']) > now:
        raise ValueError('Future review bank')
    blocked=blocked_keys(bank)
    rows={key(r):r for r in history}
    if len(rows)!=len(history): raise ValueError('Duplicate history')
    def day(r):
        k=key(r); return k[0],utc(k[1]).date(),k[2],k[3]
    days={day(r) for r in history}
    added=[]; rejected=[]
    for r in review['records']:
        if r['kind']!='matches': continue
        ident=r['event_id']
        def reject(reason): rejected.append({'league':r['lig'],'event_id':ident,'reason':reason})
        if utc(r['tarih'])>=now or is_blocked(ident,r,blocked):
            reject('Future or quarantined'); continue
        n=normalize(r,'ESPN'); k=key(n)
        if k in rows and (rows[k]['ev_gol'],rows[k]['dep_gol'])==(n['ev_gol'],n['dep_gol']):
            continue
        if k in rows or day(n) in days:
            reject('Existing or conflicting match'); continue
        check=verify(dict(league=r['lig'],event_id=ident,home=r['ev'],away=r['dep'],score=[r['ev_gol'],r['dep_gol']],status='PROVIDER_REVIEW_REQUIRED',evidence=[{'kickoff':r['tarih']}],**{k:r[k] for k in ('home_team_id','away_team_id') if k in r}),get,now)
        if check['status']!='MATCH_CONFIRMED_REVIEW_ONLY' or not check.get('matches_archived_time'):
            reject('Independent provider verification failed'); continue
        rows[k]=n; days.add(day(n)); added.append({'league':r['lig'],'event_id':ident,'kickoff':n['tarih']})
    records=sorted(rows.values(),key=key)
    return dict(checked_at=now.isoformat(),production=False,publication_blocked=True,live_verified=False,base_sha256=payload_hash(history),review_sha256=review['sha256'],records=records,sha256=payload_hash(records),verified_additions=added,rejected=rejected)


def main():
    guard()
    with workspace_lock(OUT):
        result=build(read('v20_data/'+NAME),read('v20_data/history.json'),read('dunya_veri_merkezi/veri_bankasi.json'),datetime.now(timezone.utc))
        guard(); write(OUT/'verified_history_candidate.json',result)
    print('Independently verified additions:',len(result['verified_additions']))
    if result['rejected']: raise SystemExit(1)
if __name__=='__main__': main()
