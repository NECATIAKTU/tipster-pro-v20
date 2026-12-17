"""Explicitly approved research imports; existing records are never overwritten."""
from v20_global_data_hub import merge
from v20_europe_source_scope import plan
from v20_owner_bank_feed import OwnerFeed

def key(r):
    return (r['league'],r['match_date'],r['home'].strip().casefold(),r['away'].strip().casefold())

def integrate(base, results, gaps, approvals, cutoff):
    allowed={(r['league'],r['url']) for r in plan(gaps)}
    original, checks=merge(base,[],cutoff)
    index={key(r):r for r in original}; pending=[]; rejected=0
    for item in results:
        pair=(item.get('league'),item.get('url'))
        if pair not in allowed or item.get('status')!='downloaded' or pair not in approvals:
            rejected+=len(item.get('records',[])); continue
        aliases=approvals[pair]
        for r in item.get('records',[]):
            if r.get('league')!=pair[0] or r.get('home') not in aliases or r.get('away') not in aliases:
                rejected+=1; continue
            pending.append(dict(r,home=aliases[r['home']],away=aliases[r['away']]))
    candidates, audit=merge([],pending,cutoff)
    added=conflicts=0
    for r in candidates:
        k=key(r)
        if k in index:
            if any(index[k][g]!=r[g] for g in ('home_goals','away_goals')): conflicts+=1
            continue
        index[k]=r; added+=1
    rows=list(index.values())
    return rows, OwnerFeed(rows), dict(added=added, quarantined=rejected, conflicts=conflicts+audit['conflicts'], invalid=audit['rejected'],production=False,research_only=True)
