"""Manual migration of downloaded matching legacy artifacts; offline only."""
import argparse
from pathlib import Path
from v20_durable_state import migrate_legacy
from v20_security import guard

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('review',type=Path)
    p.add_argument('receipt',type=Path)
    p.add_argument('destination',type=Path)
    a=p.parse_args(); guard()
    state=migrate_legacy(a.review,a.receipt,a.destination)
    print('Migrated review records:',len(state['review']['records']))

if __name__=='__main__': main()
