import socket, urllib.request, urllib.error, json, time
SOURCES={'github_raw':'https://raw.githubusercontent.com/openfootball/football.json/master/README.md','github_api':'https://api.github.com/repos/openfootball/football.json','espn':'https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard','football_data':'https://www.football-data.co.uk/mmz4281/2526/E0.csv'}
def probe(url):
 from urllib.parse import urlsplit
 start=time.monotonic()
 try: socket.getaddrinfo(urlsplit(url).hostname,443)
 except OSError as e: return {'status':'dns_error','detail':str(e)}
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'V20-source-diagnostic/1.0'}),timeout=15) as r:
   data=r.read(65536); return {'status':'reachable' if data.strip() else 'empty_body','http':r.status,'sample_bytes':len(data),'seconds':round(time.monotonic()-start,2)}
 except urllib.error.HTTPError as e: return {'status':'http_error','http':e.code}
 except (TimeoutError,socket.timeout): return {'status':'timeout'}
 except (urllib.error.URLError,OSError) as e: return {'status':'connection_error','detail':str(e)}
if __name__=='__main__': print(json.dumps({k:probe(v) for k,v in SOURCES.items()},indent=2))
