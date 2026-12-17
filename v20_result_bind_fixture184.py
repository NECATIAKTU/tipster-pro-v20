"""Explicit pre-lock registration entry point; no guesses, no ledger writes."""
import argparse,json
from datetime import datetime,timezone
from pathlib import Path
from v20_results184 import register_fixture
from v20_security import guard

def main():
    p=argparse.ArgumentParser()
    for name in ('match-id','league','event-id','home','away','kickoff'):p.add_argument('--'+name,required=True)
    p.add_argument('--commit',action='store_true')
    a=p.parse_args();guard()
    b,saved=register_fixture(Path(__file__).resolve().parent/'v20_data',a.match_id,a.league,a.event_id,a.home,a.away,a.kickoff,datetime.now(timezone.utc),commit=a.commit)
    print(json.dumps({'production':False,'publication_blocked':True,'committed':saved,'binding':b},ensure_ascii=False))
if __name__=='__main__':main()
