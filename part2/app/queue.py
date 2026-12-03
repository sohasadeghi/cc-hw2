"""Queue stored as one name per line.

The HTTP server must call these functions. Tests call them directly,
with a temporary directory, and do not start Docker.
"""

from __future__ import annotations

import fcntl
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


LOCK_NAME = "queue.lock"


def _validate_name(name: str) -> str:
    """Return stripped name or raise ValueError without touching the file."""
    if "\n" in name or "\r" in name:
        raise ValueError("name must not contain a newline")
    stripped = name.strip()
    if not stripped or len(stripped) > 40:
        raise ValueError("name must be non-empty and at most 40 characters")
    return stripped


@contextmanager
def _locked(data_dir: Path):
    """Hold an exclusive flock on a stable lock file under data_dir."""
    data_dir.mkdir(parents=True, exist_ok=True)
    lock_path = data_dir / LOCK_NAME
    with lock_path.open("a+", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def join(path: str | Path, name: str) -> int:
    """Append one person and return the ticket number.

    The ticket number is how many names are in the file after this join.
    Strip spaces around the name before storing it.
    Raise ValueError, and do not create or change the file, when the
    stripped name is empty, longer than 40 characters, or the original
    name contains a newline.
    """
    cleaned = _validate_name(name)
    queue_path = Path(path)
    with _locked(queue_path.parent):
        names: list[str] = []
        if queue_path.exists():
            names = queue_path.read_text(encoding="utf-8").splitlines()
        names.append(cleaned)
        queue_path.write_text("\n".join(names) + "\n", encoding="utf-8")
        return len(names)


def take(path: str | Path) -> str:
    """Remove and return the first name.

    Raise LookupError when the file is missing or has no names.
    """
    queue_path = Path(path)
    with _locked(queue_path.parent):
        if not queue_path.exists():
            raise LookupError("queue file is missing")
        names = queue_path.read_text(encoding="utf-8").splitlines()
        if not names:
            raise LookupError("queue is empty")
        first, rest = names[0], names[1:]
        # Write via a temp file in the same directory, then replace atomically.
        fd, tmp_name = tempfile.mkstemp(
            dir=str(queue_path.parent),
            prefix=".queue-",
            suffix=".tmp",
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                if rest:
                    tmp_file.write("\n".join(rest) + "\n")
                else:
                    tmp_file.write("")
            os.replace(tmp_name, queue_path)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
        return first
