"""Atomic local lock ledger. Does not authorize production or publish picks."""
import json
from pathlib import Path
from v20_kabul import lock, pick, utc, write
from v20_run_lock import workspace_lock


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key in ledger')
        result[key] = value
    return result


def load_ledger(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError('missing or unsafe ledger')
    return validate_ledger(json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object))


def validate_ledger(data):
    if not isinstance(data, dict):
        raise ValueError('invalid ledger')
    for key, row in data.items():
        if not isinstance(row, dict):
            raise ValueError('invalid lock row')
        expected = {}
        lock(expected, row['engine'], row['id'], row['kickoff'], row['probabilities'], utc(row['locked_at']))
        if key not in expected or expected[key] != row:
            raise ValueError('invalid stored lock')
    return data


def commit_local_locks(directory, candidates, now):
    """All-or-nothing batch; callers must independently authorize real inputs."""
    directory = Path(directory)
    if directory.is_symlink():
        raise ValueError('unsafe directory')
    with workspace_lock(directory):
        path = directory / 'locks.json'
        if path.is_symlink() or not path.is_file():
            raise ValueError('missing or unsafe ledger; explicit initialization required')
        data = load_ledger(path)
        before = len(data)
        for row in candidates:
            lock(data, row['engine'], row['id'], row['kickoff'], row['probabilities'], now)
        if len(data) != before:
            write(path, data)
            if load_ledger(path) != data:
                raise ValueError("post-write ledger verification failed")
        return len(data) - before
