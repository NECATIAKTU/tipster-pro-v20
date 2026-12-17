"""Exercise the durable ledger in an isolated temporary workspace, never production."""
from tempfile import TemporaryDirectory
from pathlib import Path
from v20_lock_preview import collect_candidates
from v20_lock_store import commit_local_locks, load_ledger


def rehearse(receipt, now):
    expected, report = collect_candidates(receipt, now)
    candidates = list(expected.values())
    with TemporaryDirectory(prefix='v20-rehearsal-') as tmp:
        directory = Path(tmp)
        path = directory / 'locks.json'
        path.write_text('{}', encoding='utf-8')
        count = commit_local_locks(directory, candidates, now)
        before = path.read_bytes()
        retry = commit_local_locks(directory, candidates, now)
        if load_ledger(path) != expected:
            raise ValueError('persisted lock content mismatch')
        if count != report['candidate_count'] or retry or before != path.read_bytes():
            raise ValueError('durable rehearsal mismatch')
    return dict(report, durable_rehearsal=True, persisted_in_temporary_workspace=count, retry_added=retry)
