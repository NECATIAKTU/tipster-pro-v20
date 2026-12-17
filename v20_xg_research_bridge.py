"""Offline, research-only bridge for independently verified canonical xG inputs.
Never downloads, modifies production, or infers source identities from names.
Input attestations must be supplied by an independent source audit.
"""
import argparse
import hashlib
import json
from pathlib import Path
from v20_xg_features import team_history
from v20_xg_shadow import compare


def run_bundle(bundle):
    if not isinstance(bundle, dict) or bundle.get('schema_version') != 1:
        raise ValueError('unsupported canonical bundle')
    if bundle.get('research_only') is not True:
        raise ValueError('research-only bundle required')
    for key in ('matches', 'shots', 'targets'):
        if not isinstance(bundle.get(key), list):
            raise ValueError('missing canonical list: '+key)
    for row in bundle['matches']:
        if row.get('identity_verified') is not True or row.get('final_verified') is not True:
            raise ValueError('unverified historical identity or result')
    rows = team_history(bundle['matches'], bundle['shots'])
    result = compare(rows, bundle['targets'])
    return {'research_only': True, 'promotion_allowed': False,
            'historical_matches_supplied': len(bundle['matches']),
            'historical_matches_usable': len(rows)//2,
            'comparison': result,
            'warning': 'Input attestations require independent audit; this report does not verify external source truth.'}


def _unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate JSON key')
        out[key] = value
    return out


def _bad_constant(value):
    raise ValueError('nonfinite JSON constant: '+value)


def read_bundle(path):
    raw = Path(path).read_bytes()
    bundle = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_bad_constant)
    result = run_bundle(bundle)
    result['input_sha256'] = hashlib.sha256(raw).hexdigest()
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    args = parser.parse_args()
    print(json.dumps(read_bundle(args.bundle), ensure_ascii=False, allow_nan=False, indent=2))
