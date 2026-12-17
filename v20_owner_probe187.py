"""Optional real, read-only source probe; reports counts only, never promotes data."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from v20_fixture_staging import report as fixtures
from v20_history_staging import report as history
from v20_owner_review187 import OPTIONS, review_scope
from v20_kabul import OUT, write
from v20_security import guard
from v20_run_lock import workspace_lock

def probe(leagues,now):
    def summarize(x,k):
        return {'status':x['status'],'request_mode':x.get('request_mode','range_or_failed'),'count':len(x[k]),'rejected_count':len(x.get('rejected',[])),**({'error':x.get('error','schema validation failed')} if x['status']=='FAILED' else {})}
    def one(code):
        f=fixtures([code],now)['leagues'][0]
        h=history([code],now,[],days=7)['leagues'][0]
        return {'league':code,'fixture':summarize(f,'fixtures'),'history':summarize(h,'matches')}
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(one,leagues))
    return {'stage':187,'checked_at':now.isoformat(),'mode':'real_read_only_provider_probe','production':False,'publication_blocked':True,'live_verified':False,'routes':rows,'note':'No match records stored or promoted. REVIEW_REQUIRED indicates parsed source response only; independent verification not performed.'}

def main():
    import json
    p=argparse.ArgumentParser();p.add_argument('--owner-review',choices=OPTIONS);a=p.parse_args()
    guard()
    with workspace_lock(OUT):
        result=probe(review_scope(a.owner_review) if a.owner_review else ('ita.1','fra.1','bra.1'),datetime.now(timezone.utc))
        guard();write(OUT/'owner_review187_source_probe.json',result)
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
