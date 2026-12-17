"""Read-only expanded fixture discovery; never transfers or publishes records."""
import json
from datetime import datetime, timezone
from v18_lig_kapsam_denetimi import read_league_registry
from v20_fixture_staging import LEAGUES, report
from v20_recovery_scope import RECOVERY_LEAGUES
from v20_owner_review187 import CANDIDATES
from v20_kabul import ROOT, OUT, write
from v20_security import guard
from v20_run_lock import workspace_lock

def scope(*, recovery=False):
    base = (*LEAGUES, *read_league_registry(ROOT/'fikstur_yeni.py'))
    return tuple(dict.fromkeys((*base, *RECOVERY_LEAGUES, *CANDIDATES) if recovery else base))

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--recovery", action="store_true", help="Probe unverified recovery candidates as well")
    args = parser.parse_args()
    guard()
    with workspace_lock(OUT):
        result=report(scope(recovery=args.recovery),datetime.now(timezone.utc), expanded=True)
        write(OUT/'fixture_coverage_stage81.json',result)
        guard()
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__': main()
