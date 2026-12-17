"""League-scoped research reconciliation. No live writes or prediction changes."""
from collections import defaultdict
from pathlib import Path
import json
from v20_global_identity_audit import main as audit
from v20_premier_identity_support import reconcile as premier

def reconcile(history, candidates):
    # Require independent match dates; single-date candidates remain review-only.
    options=defaultdict(set); reverse=defaultdict(set)
    for c in candidates:
        l,a,b=c['league'],c['alternative'].casefold(),c['existing']
        options[l,a].add(b); reverse[l,b].add(a)
    roster={(r['lig'],r[k].casefold()) for r in history for k in ('ev','dep')}
    mapping={}
    for c in candidates:
        l,a,b=c['league'],c['alternative'].casefold(),c['existing']
        if len(set(c['dates']))>=2 and len(options[l,a])==len(reverse[l,b])==1 and (l,b.casefold()) in roster and a!=b.casefold():
            mapping[l,a]=b
    groups=defaultdict(list); changed=0
    for original in history:
        r=dict(original); l=r['lig']
        for k in ('ev','dep'): r[k]=mapping.get((l,r[k].casefold()),r[k])
        changed+=r!=original
        groups[l,r['tarih'][:10],r['ev'],r['dep']].append((original,r))
    out=[]; conflicts=[]; merged=0
    for key, pairs in groups.items():
        rows=[r for _,r in pairs]
        if rows[0]['ev']==rows[0]['dep'] or len({(r['tarih'],r['ev_gol'],r['dep_gol']) for r in rows})>1:
            conflicts.append(list(key)); out.extend(dict(o) for o,_ in pairs); continue
        r=dict(rows[0]); r['kaynaklar']=sorted({s for x in rows for s in x['kaynaklar']}); out.append(r); merged+=len(rows)-1
    return out,dict(research_only=True,production=False,approved=[dict(league=l,alternative=a,existing=b) for (l,a),b in sorted(mapping.items())],pending=len(candidates)-len(mapping),changed_rows=changed,merged=merged,conflicts=conflicts)

def main():
    root=Path(__file__).parent; h=json.loads((root/'v20_data/history.json').read_text()); rows,p=premier(h); rows,r=reconcile(rows,audit()['candidates']); return dict(input_rows=len(h),output_rows=len(rows),premier=p,**r)
if __name__=='__main__': print(json.dumps(main(),ensure_ascii=False,indent=2))
