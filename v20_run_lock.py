"""Non-blocking process lock for the shared offline acceptance workspace (Linux)."""
from contextlib import contextmanager
import fcntl
import os
import stat

@contextmanager
def workspace_lock(directory):
    if directory.is_symlink():
        raise ValueError("unsafe workspace directory")
    directory.mkdir(parents=True, exist_ok=True)
    fd = os.open(directory / '.v20-run.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("unsafe workspace lock file")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError('V20 workspace already in use') from exc
        yield
    finally:
        os.close(fd)
