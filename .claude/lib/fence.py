"""fence.py — the mark a Claude program started by one of my own tools carries, so the memory guard never takes it for a stray."""
# marked() puts the starting program's own pid in the mark. A Claude program whose parent is not that pid
# carries no mark of its own, even when it inherited one, so a copy of a copy is a stray.
# Runs on macOS's /usr/bin/python3, 3.9, too.

import os

MARK = "FENCED_BY"


def marked(env=None) -> dict:
    """An environment for a claude this program starts: env, or this program's own, with the mark."""
    out = dict(os.environ if env is None else env)
    out[MARK] = str(os.getpid())
    return out


def owned(env: dict, parent: int) -> bool:
    """Whether a Claude program's environment carries the mark of the parent that started it."""
    return env.get(MARK) == str(parent)
