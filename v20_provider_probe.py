"""Manual read-only endpoint smoke test; never activates leagues or imports data."""
import argparse, importlib.util, json, socket
from urllib.error import HTTPError, URLError
from datetime import datetime, timezone
from urllib.request import Request, build_opener, HTTPRedirectHandler
from v20_security import guard
from v20_kabul import OUT, write

ENDPOINTS={
 'OpenFootball': ('https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json','matches'),
 'OpenLigaDB': ('https://api.openligadb.de/getavailableleagues',None),
 'ESPN': ('https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard','events'),
}
LIMIT=8*1024*1024
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError('Redirect refused')

def fetch(url):
    with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'TipsterProV20-source-check/1.0','Accept':'application/json'}),timeout=12) as response:
        return response.read(LIMIT+1)

def failure_kind(exc):
    cause=exc.reason if isinstance(exc, URLError) else exc
    if isinstance(exc, HTTPError): return 'HTTP_'+str(exc.code)
    if isinstance(cause, socket.gaierror): return 'DNS_ERROR'
    if isinstance(cause, TimeoutError): return 'TIMEOUT'
    if isinstance(exc, (ValueError, KeyError, TypeError)): return 'INVALID_RESPONSE'
    return 'CONNECTION_ERROR'

def probe(get=fetch):
    rows={'Football-Data':{'status':'DISABLED_POLICY'}}
    for name,(url,field) in ENDPOINTS.items():
        try:
            raw=get(url)
            if len(raw)>LIMIT: raise ValueError('Response too large')
            data=json.loads(raw)
            records=data[field] if field else data
            if not isinstance(records,list) or any(not isinstance(r,dict) for r in records): raise ValueError('Unexpected schema')
            rows[name]={'status':'ENDPOINT_REACHABLE' if records else 'EMPTY_RESPONSE','count':len(records)}
        except Exception as exc:
            rows[name]={'status':'FAILED','error_kind':failure_kind(exc),'error':str(exc)[:300]}
    rows['OpenPlay']={'status':'RESEARCH_DOWNLOAD_NOT_TESTED' if importlib.util.find_spec('openplay') else 'PACKAGE_MISSING', 'live_verified':False}
    return {'production':False,'live_verified':False,'checked_at':datetime.now(timezone.utc).isoformat(),'providers':rows,'note':'Endpoint smoke test only; no match validation, imports, or activation.'}

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--report-only',action='store_true'); args=parser.parse_args()
    guard(); report=probe(); write(OUT/'provider_probe_stage6.json',report); guard()
    print(json.dumps(report,ensure_ascii=False))
    if not args.report_only and any(report['providers'][name]['status']!='ENDPOINT_REACHABLE' for name in ENDPOINTS): raise SystemExit(1)
